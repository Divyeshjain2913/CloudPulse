"""Local SQLite-backed star-schema warehouse with incremental UPSERT support.

Provides a fast, zero-cost local equivalent of the BigQuery warehouse so the
entire ETL pipeline, incremental loads, duplicate prevention, SQL analytics,
and Streamlit dashboard run end-to-end without requiring GCP billing.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

from config.settings import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

PRIMARY_KEYS: Dict[str, str] = {
    "stg_customers": "customer_id",
    "stg_products": "product_id",
    "stg_orders": "order_id",
    "stg_order_items": "order_item_id",
    "dim_customers": "customer_id",
    "dim_products": "product_id",
    "dim_date": "date_key",
    "fact_orders": "order_id",
    "fact_order_items": "order_item_id",
}


class LocalWarehouseLoader:
    """Loads staging, dimension, and fact tables into SQLite with idempotent UPSERT."""

    def __init__(self, db_path: Path | None = None) -> None:
        settings = get_settings()
        self.db_path = Path(db_path) if db_path else settings.local_warehouse_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def table_exists(self, table_name: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,),
            )
            return cur.fetchone() is not None

    def upsert_table(self, table_name: str, df: pd.DataFrame, primary_key: str | None = None) -> Tuple[int, int]:
        """Incrementally upsert a DataFrame into a SQLite table.

        Compares existing primary keys and non-audit columns so repeated runs
        with identical data report 0 inserted and 0 updated (true idempotency).

        Returns:
            Tuple of ``(inserted_count, updated_count)``.
        """
        pk = primary_key or PRIMARY_KEYS.get(table_name)
        if not pk or pk not in df.columns:
            raise ValueError(f"Missing primary key '{pk}' for table '{table_name}'")

        if df.empty:
            return 0, 0

        deduped = df.drop_duplicates(subset=[pk], keep="last").copy()
        cols = list(deduped.columns)
        compare_cols = [c for c in cols if c not in {"ingested_at", "updated_at", pk}]

        with self._connect() as conn:
            if not self.table_exists(table_name):
                deduped.to_sql(table_name, conn, if_exists="replace", index=False)
                conn.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table_name}_{pk} ON {table_name} ({pk})")
                conn.commit()
                logger.info("Created %s and inserted %d rows", table_name, len(deduped))
                return len(deduped), 0

            existing_df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
            existing_map = existing_df.set_index(pk)

            inserted = 0
            updated = 0
            rows_to_insert = []
            rows_to_update = []

            for _, row in deduped.iterrows():
                key_val = row[pk]
                if key_val not in existing_map.index:
                    inserted += 1
                    rows_to_insert.append(tuple(row[c] for c in cols))
                else:
                    old_row = existing_map.loc[key_val]
                    changed = any(
                        str(row[c]) != str(old_row[c])
                        for c in compare_cols
                        if c in existing_map.columns
                    )
                    if changed:
                        updated += 1
                        rows_to_update.append(
                            tuple(row[c] for c in cols if c != pk) + (key_val,)
                        )

            if rows_to_insert:
                placeholders = ", ".join(["?"] * len(cols))
                col_list = ", ".join(cols)
                conn.executemany(
                    f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})",
                    rows_to_insert,
                )

            if rows_to_update:
                non_pk_cols = [c for c in cols if c != pk]
                set_clause = ", ".join([f"{c} = ?" for c in non_pk_cols])
                conn.executemany(
                    f"UPDATE {table_name} SET {set_clause} WHERE {pk} = ?",
                    rows_to_update,
                )

            conn.commit()

        logger.info("Upserted %s | inserted=%d | updated=%d", table_name, inserted, updated)
        return inserted, updated

    def load_all(
        self, staging: Dict[str, pd.DataFrame], star_schema: Dict[str, pd.DataFrame]
    ) -> Tuple[int, int]:
        """Upsert all staging, dimension, and fact tables into the local warehouse."""
        total_inserted = 0
        total_updated = 0

        for name, df in {**staging, **star_schema}.items():
            ins, upd = self.upsert_table(name, df)
            total_inserted += ins
            total_updated += upd

        return total_inserted, total_updated

    def read_table(self, table_name: str) -> pd.DataFrame:
        """Read a full table from the local SQLite warehouse."""
        if not self.table_exists(table_name):
            return pd.DataFrame()
        with self._connect() as conn:
            return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)

    def run_query(self, sql: str) -> pd.DataFrame:
        """Execute a read-only SQL query against the local SQLite warehouse."""
        with self._connect() as conn:
            return pd.read_sql_query(sql, conn)
