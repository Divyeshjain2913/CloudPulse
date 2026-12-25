"""Data extraction module for reading and checking raw e-commerce CSV files."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from config.settings import get_settings
from src.utils.logger import get_logger
from src.utils.storage import StorageAdapter, get_storage_adapter

logger = get_logger(__name__)

EXPECTED_SCHEMAS: Dict[str, List[str]] = {
    "customers": [
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "city",
        "country",
        "signup_date",
    ],
    "products": [
        "product_id",
        "product_name",
        "category",
        "price",
        "stock_quantity",
    ],
    "orders": [
        "order_id",
        "customer_id",
        "order_date",
        "order_status",
        "payment_method",
        "total_amount",
    ],
    "order_items": [
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_price",
    ],
}


def validate_csv_schema(df: pd.DataFrame, dataset_name: str) -> None:
    """Verify that a loaded DataFrame contains all required columns."""
    expected = EXPECTED_SCHEMAS.get(dataset_name)
    if expected is None:
        raise ValueError(f"Unknown dataset name: {dataset_name}")
    missing = [col for col in expected if col not in df.columns]
    if missing:
        raise ValueError(
            f"Dataset '{dataset_name}' is missing required columns: {missing}"
        )


def read_csv_file(file_path: Path | str, dataset_name: str) -> pd.DataFrame:
    """Read a CSV file from disk and validate its required columns."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Raw CSV file not found for '{dataset_name}': {path}")
    if path.suffix.lower() != ".csv":
        raise ValueError(f"Expected a .csv file for '{dataset_name}', got: {path.name}")

    df = pd.read_csv(path, dtype=str, keep_default_na=True)
    validate_csv_schema(df, dataset_name)
    logger.info("Extracted %d rows from %s (%s)", len(df), dataset_name, path.name)
    return df


def extract_all_datasets(
    raw_dir: Path | None = None,
    storage_adapter: StorageAdapter | None = None,
) -> Dict[str, pd.DataFrame]:
    """Extract all four raw CSV datasets.

    When using a GCS storage adapter, downloads the raw files into ``raw_dir``
    before parsing them with Pandas.
    """
    settings = get_settings()
    target_dir = Path(raw_dir) if raw_dir else settings.raw_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    adapter = storage_adapter or get_storage_adapter()

    extracted: Dict[str, pd.DataFrame] = {}
    for dataset_name in EXPECTED_SCHEMAS:
        filename = f"{dataset_name}.csv"
        local_path = target_dir / filename
        remote_path = f"raw/{dataset_name}/{filename}"

        # If local raw file is missing but exists in storage backend, download it
        if not local_path.exists() and adapter.exists(remote_path):
            adapter.download_file(remote_path, local_path)

        extracted[dataset_name] = read_csv_file(local_path, dataset_name)

    return extracted
