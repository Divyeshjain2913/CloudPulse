"""Google BigQuery loader using Application Default Credentials (ADC).

Supports two safe modes:
1. Sandbox mode (``BIGQUERY_SANDBOX_MODE=true``, default when billing is disabled):
   Uses deduplicated load jobs (WRITE_TRUNCATE) and CTAS rather than DML MERGE,
   because BigQuery Sandbox does not permit DML statements.
2. Standard billed mode (``BIGQUERY_SANDBOX_MODE=false``):
   Loads into a temporary table and runs an idempotent SQL ``MERGE`` statement.

Never enables billing or creates paid resources without explicit user action.
"""

from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd

from config.settings import get_settings
from src.utils.logger import get_logger
from src.warehouse.local_warehouse import PRIMARY_KEYS

logger = get_logger(__name__)


class BigQueryLoader:
    """Connector and loader for Google BigQuery using ADC."""

    def __init__(
        self,
        project_id: str | None = None,
        dataset_id: str | None = None,
        location: str | None = None,
        sandbox_mode: bool | None = None,
    ) -> None:
        settings = get_settings()
        self.project_id = project_id or settings.gcp_project_id
        self.dataset_id = dataset_id or settings.bigquery_dataset
        self.location = location or settings.gcp_location
        self.sandbox_mode = (
            settings.bigquery_sandbox_mode if sandbox_mode is None else sandbox_mode
        )
        self._client = None

    def _get_client(self):
        if self._client is None:
            from google.cloud import bigquery

            self._client = bigquery.Client(project=self.project_id, location=self.location)
        return self._client

    def test_connection(self) -> Dict[str, object]:
        """Verify ADC connectivity and list dataset count without incurring query cost."""
        try:
            client = self._get_client()
            datasets = [ds.dataset_id for ds in client.list_datasets()]
            return {
                "connected": True,
                "project_id": self.project_id,
                "dataset_count": len(datasets),
                "datasets": datasets,
                "sandbox_mode": self.sandbox_mode,
            }
        except Exception as exc:
            logger.warning("BigQuery connectivity check failed: %s", exc)
            return {
                "connected": False,
                "project_id": self.project_id,
                "error": str(exc),
                "sandbox_mode": self.sandbox_mode,
            }

    def ensure_dataset(self) -> str:
        """Create the target BigQuery dataset if it does not already exist."""
        from google.cloud import bigquery

        client = self._get_client()
        dataset_ref = f"{self.project_id}.{self.dataset_id}"
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = self.location
        dataset.description = "E-commerce Cloud Data Warehouse (star schema)"
        client.create_dataset(dataset, exists_ok=True)
        logger.info("Verified BigQuery dataset: %s (%s)", dataset_ref, self.location)
        return dataset_ref

    def load_table(self, table_name: str, df: pd.DataFrame) -> Tuple[int, int]:
        """Load a DataFrame into BigQuery with duplicate prevention."""
        from google.cloud import bigquery

        if df.empty:
            return 0, 0

        pk = PRIMARY_KEYS.get(table_name)
        deduped = df.drop_duplicates(subset=[pk], keep="last") if pk and pk in df.columns else df.copy()
        client = self._get_client()
        table_id = f"{self.project_id}.{self.dataset_id}.{table_name}"

        if self.sandbox_mode:
            job_config = bigquery.LoadJobConfig(
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
                autodetect=True,
            )
            job = client.load_table_from_dataframe(deduped, table_id, job_config=job_config)
            job.result()
            logger.info("BigQuery (sandbox) loaded %d rows into %s", len(deduped), table_id)
            return len(deduped), 0

        # Standard billed mode: load to temp table then MERGE
        temp_table_id = f"{self.project_id}.{self.dataset_id}._tmp_{table_name}"
        load_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            autodetect=True,
        )
        client.load_table_from_dataframe(deduped, temp_table_id, job_config=load_config).result()

        cols = list(deduped.columns)
        update_cols = [c for c in cols if c != pk]
        update_clause = ", ".join(f"T.{c} = S.{c}" for c in update_cols)
        insert_cols = ", ".join(cols)
        insert_vals = ", ".join(f"S.{c}" for c in cols)

        merge_sql = f"""
        MERGE `{table_id}` T
        USING `{temp_table_id}` S
        ON T.{pk} = S.{pk}
        WHEN MATCHED THEN
          UPDATE SET {update_clause}
        WHEN NOT MATCHED THEN
          INSERT ({insert_cols}) VALUES ({insert_vals})
        """
        try:
            query_job = client.query(merge_sql)
            query_job.result()
            logger.info("BigQuery MERGE completed for %s", table_id)
        finally:
            client.delete_table(temp_table_id, not_found_ok=True)

        return len(deduped), 0

    def load_all(
        self, staging: Dict[str, pd.DataFrame], star_schema: Dict[str, pd.DataFrame]
    ) -> Tuple[int, int]:
        """Ensure dataset exists and load all staging, dimension, and fact tables."""
        self.ensure_dataset()
        total_inserted = 0
        total_updated = 0
        for name, df in {**staging, **star_schema}.items():
            ins, upd = self.load_table(name, df)
            total_inserted += ins
            total_updated += upd
        return total_inserted, total_updated
