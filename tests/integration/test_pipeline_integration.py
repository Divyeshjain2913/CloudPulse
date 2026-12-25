"""Integration test for the full local end-to-end ETL pipeline."""

from __future__ import annotations

from pathlib import Path

from src.pipeline import run_etl_pipeline
from src.utils.data_generator import generate_all_datasets
from src.warehouse.local_warehouse import LocalWarehouseLoader


def test_end_to_end_local_pipeline_and_idempotency(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    rejected_dir = tmp_path / "rejected"
    report_path = tmp_path / "latest_dq_report.json"
    db_path = tmp_path / "warehouse.db"
    history_path = tmp_path / "history.jsonl"

    summary = generate_all_datasets(
        output_dir=raw_dir,
        n_customers=40,
        n_products=20,
        n_orders=80,
        seed=123,
        error_rate=0.05,
    )
    assert summary.injected_issues > 0

    run1 = run_etl_pipeline(
        storage_mode="local",
        data_mode="local",
        raw_dir=raw_dir,
        warehouse_db_path=db_path,
        history_path=history_path,
        processed_dir=processed_dir,
        rejected_dir=rejected_dir,
        report_path=report_path,
    )
    assert run1.status == "SUCCESS"
    assert run1.records_rejected > 0
    assert run1.records_inserted > 0

    # Second run with identical raw inputs must insert 0 and update 0 rows
    run2 = run_etl_pipeline(
        storage_mode="local",
        data_mode="local",
        raw_dir=raw_dir,
        warehouse_db_path=db_path,
        history_path=history_path,
        processed_dir=processed_dir,
        rejected_dir=rejected_dir,
        report_path=report_path,
    )
    assert run2.status == "SUCCESS"
    assert run2.records_inserted == 0
    assert run2.records_updated == 0

    loader = LocalWarehouseLoader(db_path=db_path)
    rev_df = loader.run_query("SELECT SUM(net_revenue) AS rev FROM fact_orders")
    assert float(rev_df.iloc[0]["rev"]) > 0
