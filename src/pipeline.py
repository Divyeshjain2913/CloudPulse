"""End-to-end ETL Pipeline orchestrator.

Executes the full lifecycle:
1. Extract raw CSV files (local or GCS storage adapter)
2. Upload raw files to configured storage layer prefixes
3. Validate schemas, types, ranges, duplicates, and foreign keys
4. Persist rejected records and data quality report
5. Transform valid records into staging and star-schema tables
6. Persist processed outputs (CSV) and incrementally load the warehouse
7. Log structured execution metrics to pipeline_history.jsonl
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from config.settings import get_settings
from src.ingestion.extractor import extract_all_datasets
from src.transformation.transformer import transform_to_star_schema, transform_to_staging
from src.utils.logger import get_logger
from src.utils.monitoring import (
    PipelineRunRecord,
    generate_run_id,
    save_pipeline_run,
    save_quality_report,
)
from src.utils.storage import get_storage_adapter
from src.validation.validator import validate_all_datasets
from src.warehouse.bigquery_loader import BigQueryLoader
from src.warehouse.local_warehouse import LocalWarehouseLoader

logger = get_logger(__name__)


def run_etl_pipeline(
    storage_mode: str | None = None,
    data_mode: str | None = None,
    raw_dir: Path | None = None,
    warehouse_db_path: Path | None = None,
    history_path: Path | None = None,
    processed_dir: Path | None = None,
    rejected_dir: Path | None = None,
    report_path: Path | None = None,
) -> PipelineRunRecord:
    """Execute the complete e-commerce ETL pipeline and persist run metrics."""
    settings = get_settings()
    selected_storage = (storage_mode or settings.storage_mode).lower()
    selected_data = (data_mode or settings.data_mode).lower()
    source_dir = Path(raw_dir) if raw_dir else settings.raw_dir
    out_processed_dir = Path(processed_dir) if processed_dir else settings.processed_dir
    out_rejected_dir = Path(rejected_dir) if rejected_dir else settings.rejected_dir
    out_processed_dir.mkdir(parents=True, exist_ok=True)
    out_rejected_dir.mkdir(parents=True, exist_ok=True)

    run_id = generate_run_id()
    started_dt = datetime.now(timezone.utc)
    start_perf = time.perf_counter()

    logger.info(
        "Starting ETL pipeline %s (storage_mode=%s, data_mode=%s)",
        run_id, selected_storage, selected_data,
    )

    try:
        storage = get_storage_adapter(selected_storage)

        # 1. Extract
        raw_datasets = extract_all_datasets(raw_dir=source_dir, storage_adapter=storage)

        # Store raw files in organized storage prefix structure
        for name in raw_datasets:
            raw_file = source_dir / f"{name}.csv"
            if raw_file.exists() and selected_storage == "gcs":
                storage.upload_file(raw_file, f"{settings.gcs_prefix}/raw/{name}/{name}.csv")

        # 2. Validate
        validation = validate_all_datasets(raw_datasets)

        # Save rejected records separately
        for name, rej_df in validation.rejected_data.items():
            rej_path = out_rejected_dir / f"{name}_rejected.csv"
            rej_df.to_csv(rej_path, index=False)

        # 3. Transform
        staging = transform_to_staging(validation.valid_data)
        star_schema = transform_to_star_schema(staging)

        # Save processed CSVs locally
        for name, df in {**staging, **star_schema}.items():
            proc_path = out_processed_dir / f"{name}.csv"
            df.to_csv(proc_path, index=False)

        # 4. Load warehouse (incremental upsert locally; BigQuery when selected)
        notes = ""
        if selected_data == "bigquery":
            bq_loader = BigQueryLoader()
            inserted, updated = bq_loader.load_all(staging, star_schema)
            notes = (
                "Loaded to BigQuery in sandbox mode (WRITE_TRUNCATE deduplicated)."
                if bq_loader.sandbox_mode
                else "Loaded to BigQuery using MERGE upsert."
            )
        else:
            local_loader = LocalWarehouseLoader(db_path=warehouse_db_path)
            inserted, updated = local_loader.load_all(staging, star_schema)
            notes = "Loaded to local SQLite star-schema warehouse with incremental UPSERT."

        # 5. Aggregate DQ metrics
        total_extracted = sum(m.total_input for m in validation.metrics.values())
        total_valid = sum(m.valid_records for m in validation.metrics.values())
        total_rejected = sum(m.rejected_records for m in validation.metrics.values())
        total_duplicates = sum(m.duplicate_records for m in validation.metrics.values())
        total_missing = sum(m.missing_values for m in validation.metrics.values())
        total_invalid_fks = sum(m.invalid_foreign_keys for m in validation.metrics.values())

        dataset_metrics_dict: Dict[str, dict] = {
            name: {
                "total_input": m.total_input,
                "valid_records": m.valid_records,
                "rejected_records": m.rejected_records,
                "duplicate_records": m.duplicate_records,
                "missing_values": m.missing_values,
                "invalid_foreign_keys": m.invalid_foreign_keys,
                "invalid_values": m.invalid_values,
                "rejection_reasons": m.rejection_reasons,
            }
            for name, m in validation.metrics.items()
        }

        finished_dt = datetime.now(timezone.utc)
        duration = round(time.perf_counter() - start_perf, 3)

        record = PipelineRunRecord(
            run_id=run_id,
            started_at=started_dt.isoformat(timespec="seconds"),
            finished_at=finished_dt.isoformat(timespec="seconds"),
            duration_seconds=duration,
            status="SUCCESS",
            storage_mode=selected_storage,
            data_mode=selected_data,
            records_extracted=total_extracted,
            records_valid=total_valid,
            records_rejected=total_rejected,
            records_duplicates=total_duplicates,
            records_missing_values=total_missing,
            records_invalid_fks=total_invalid_fks,
            records_inserted=inserted,
            records_updated=updated,
            dataset_metrics=dataset_metrics_dict,
            notes=notes,
        )

        save_quality_report(
            {
                "run_id": run_id,
                "generated_at": finished_dt.isoformat(timespec="seconds"),
                "summary": {
                    "total_input": total_extracted,
                    "valid_records": total_valid,
                    "rejected_records": total_rejected,
                    "duplicate_records": total_duplicates,
                    "missing_values": total_missing,
                    "invalid_foreign_keys": total_invalid_fks,
                    "validity_rate_pct": round((total_valid / total_extracted * 100) if total_extracted else 0.0, 2),
                },
                "datasets": dataset_metrics_dict,
            },
            path=report_path,
        )
        save_pipeline_run(record, path=history_path)
        logger.info(
            "Pipeline %s completed in %.2fs | extracted=%d | valid=%d | rejected=%d | inserted=%d | updated=%d",
            run_id, duration, total_extracted, total_valid, total_rejected, inserted, updated,
        )
        return record

    except Exception as exc:
        finished_dt = datetime.now(timezone.utc)
        duration = round(time.perf_counter() - start_perf, 3)
        logger.exception("Pipeline %s failed: %s", run_id, exc)
        record = PipelineRunRecord(
            run_id=run_id,
            started_at=started_dt.isoformat(timespec="seconds"),
            finished_at=finished_dt.isoformat(timespec="seconds"),
            duration_seconds=duration,
            status="FAILED",
            storage_mode=selected_storage,
            data_mode=selected_data,
            records_extracted=0,
            records_valid=0,
            records_rejected=0,
            records_duplicates=0,
            records_missing_values=0,
            records_invalid_fks=0,
            records_inserted=0,
            records_updated=0,
            error_message=str(exc),
        )
        save_pipeline_run(record, path=history_path)
        raise


if __name__ == "__main__":
    result = run_etl_pipeline()
    print(f"Pipeline finished: {result.run_id} | status={result.status} | inserted={result.records_inserted}")
