"""Unit tests for extraction, validation, transformation, and warehouse logic."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from src.ingestion.extractor import read_csv_file, validate_csv_schema
from src.transformation.transformer import transform_to_staging, transform_to_star_schema
from src.utils.data_generator import generate_all_datasets
from src.utils.storage import LocalStorageAdapter
from src.validation.validator import (
    validate_all_datasets,
    validate_customers,
    validate_order_items,
    validate_orders,
    validate_products,
)
from src.warehouse.bigquery_loader import BigQueryLoader
from src.warehouse.local_warehouse import LocalWarehouseLoader


def test_validate_csv_schema_missing_column():
    df = pd.DataFrame({"customer_id": ["CUST-1"]})
    with pytest.raises(ValueError, match="missing required columns"):
        validate_csv_schema(df, "customers")


def test_read_csv_file_missing_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        read_csv_file(tmp_path / "does_not_exist.csv", "customers")


def test_customer_validation_handles_duplicates_and_missing_email():
    df = pd.DataFrame(
        [
            {
                "customer_id": "CUST-1",
                "first_name": "Aarav",
                "last_name": "Sharma",
                "email": "aarav@example.test",
                "city": "Mumbai",
                "country": "India",
                "signup_date": "2025-01-10",
            },
            {
                "customer_id": "CUST-1",  # duplicate PK
                "first_name": "Aarav",
                "last_name": "Sharma",
                "email": "aarav@example.test",
                "city": "Mumbai",
                "country": "India",
                "signup_date": "2025-01-10",
            },
            {
                "customer_id": "CUST-2",
                "first_name": "Maya",
                "last_name": "Patel",
                "email": None,  # missing email
                "city": "Delhi",
                "country": "India",
                "signup_date": "2025-02-01",
            },
        ]
    )
    valid, rejected, metrics = validate_customers(df)
    assert len(valid) == 1
    assert len(rejected) == 2
    assert metrics.duplicate_records == 1
    assert metrics.missing_values >= 1


def test_product_validation_rejects_negative_price():
    df = pd.DataFrame(
        [
            {"product_id": "P1", "product_name": "Valid", "category": "Tech", "price": "50.0", "stock_quantity": "10"},
            {"product_id": "P2", "product_name": "Bad", "category": "Tech", "price": "-5.0", "stock_quantity": "10"},
        ]
    )
    valid, rejected, _ = validate_products(df)
    assert len(valid) == 1
    assert len(rejected) == 1
    assert "invalid_price" in rejected.iloc[0]["rejection_reason"]


def test_order_and_item_foreign_key_validation():
    orders = pd.DataFrame(
        [
            {"order_id": "O1", "customer_id": "CUST-1", "order_date": "2025-05-01", "order_status": "Completed", "payment_method": "UPI", "total_amount": "100.0"},
            {"order_id": "O2", "customer_id": "CUST-999", "order_date": "2025-05-02", "order_status": "Completed", "payment_method": "UPI", "total_amount": "50.0"},
        ]
    )
    ord_valid, ord_rej, ord_metrics = validate_orders(orders, {"CUST-1"})
    assert len(ord_valid) == 1
    assert len(ord_rej) == 1
    assert ord_metrics.invalid_foreign_keys == 1

    items = pd.DataFrame(
        [
            {"order_item_id": "I1", "order_id": "O1", "product_id": "P1", "quantity": "2", "unit_price": "50.0"},
            {"order_item_id": "I2", "order_id": "O2", "product_id": "P1", "quantity": "1", "unit_price": "50.0"},
            {"order_item_id": "I3", "order_id": "O1", "product_id": "P1", "quantity": "0", "unit_price": "50.0"},
        ]
    )
    item_valid, item_rej, _ = validate_order_items(items, {"O1"}, {"P1"})
    assert len(item_valid) == 1
    assert len(item_rej) == 2


def test_transformation_and_business_calculations(tmp_path: Path):
    generate_all_datasets(output_dir=tmp_path, n_customers=25, n_products=12, n_orders=40, seed=7, error_rate=0.0)
    raw = {
        name: read_csv_file(tmp_path / f"{name}.csv", name)
        for name in ["customers", "products", "orders", "order_items"]
    }
    res = validate_all_datasets(raw)
    staging = transform_to_staging(res.valid_data)
    star = transform_to_star_schema(staging)

    assert len(star["dim_customers"]) == 25
    assert len(star["dim_products"]) == 12
    assert len(star["fact_orders"]) == 40
    # Verify net_revenue is 0 for Cancelled/Returned orders
    non_rev = star["fact_orders"][star["fact_orders"]["order_status"].isin(["Cancelled", "Returned"])]
    assert (non_rev["net_revenue"] == 0).all()


def test_local_warehouse_incremental_upsert_is_idempotent(tmp_path: Path):
    db_path = tmp_path / "test_wh.db"
    loader = LocalWarehouseLoader(db_path=db_path)
    df1 = pd.DataFrame(
        [
            {"product_id": "P1", "product_name": "Item A", "category": "Tech", "price": 10.0, "stock_quantity": 5, "ingested_at": "2026-01-01"},
            {"product_id": "P2", "product_name": "Item B", "category": "Tech", "price": 20.0, "stock_quantity": 8, "ingested_at": "2026-01-01"},
        ]
    )
    ins1, upd1 = loader.upsert_table("stg_products", df1)
    assert (ins1, upd1) == (2, 0)

    # Re-run with identical data -> 0 inserted, 0 updated
    ins2, upd2 = loader.upsert_table("stg_products", df1)
    assert (ins2, upd2) == (0, 0)

    # Update one record and add one new record -> 1 inserted, 1 updated
    df2 = pd.DataFrame(
        [
            {"product_id": "P1", "product_name": "Item A", "category": "Tech", "price": 12.5, "stock_quantity": 5, "ingested_at": "2026-01-02"},
            {"product_id": "P3", "product_name": "Item C", "category": "Home", "price": 30.0, "stock_quantity": 3, "ingested_at": "2026-01-02"},
        ]
    )
    ins3, upd3 = loader.upsert_table("stg_products", df2)
    assert (ins3, upd3) == (1, 1)


def test_local_storage_adapter_roundtrip(tmp_path: Path):
    src = tmp_path / "sample.csv"
    src.write_text("a,b\n1,2\n", encoding="utf-8")
    adapter = LocalStorageAdapter(base_dir=tmp_path / "bucket")
    adapter.upload_file(src, "raw/customers/sample.csv")
    assert adapter.exists("raw/customers/sample.csv")
    assert "raw/customers/sample.csv" in adapter.list_files("raw")
    dst = tmp_path / "downloaded.csv"
    adapter.download_file("raw/customers/sample.csv", dst)
    assert dst.read_text(encoding="utf-8") == "a,b\n1,2\n"


def test_bigquery_loader_mocked_connection():
    loader = BigQueryLoader(project_id="mock-project", dataset_id="mock_ds", sandbox_mode=True)
    mock_client = MagicMock()
    mock_ds = MagicMock()
    mock_ds.dataset_id = "mock_ds"
    mock_client.list_datasets.return_value = [mock_ds]
    loader._client = mock_client

    status = loader.test_connection()
    assert status["connected"] is True
    assert status["dataset_count"] == 1
