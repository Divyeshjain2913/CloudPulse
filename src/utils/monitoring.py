"""Pipeline execution monitoring, history persistence, and DQ report storage."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from config.settings import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DatasetQualityMetrics:
    """Data quality counters for a single dataset."""

    dataset: str
    total_input: int = 0
    valid_records: int = 0
    rejected_records: int = 0
    duplicate_records: int = 0
    missing_values: int = 0
    invalid_foreign_keys: int = 0
    invalid_values: int = 0
    rejection_reasons: Dict[str, int] = field(default_factory=dict)


@dataclass
class PipelineRunRecord:
    """Structured record persisted after every pipeline execution."""

    run_id: str
    started_at: str
    finished_at: str
    duration_seconds: float
    status: str  # SUCCESS | FAILED | PARTIAL
    storage_mode: str
    data_mode: str
    records_extracted: int
    records_valid: int
    records_rejected: int
    records_duplicates: int
    records_missing_values: int
    records_invalid_fks: int
    records_inserted: int
    records_updated: int
    dataset_metrics: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    error_message: str = ""
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def generate_run_id() -> str:
    """Generate a sortable UTC pipeline run identifier."""
    return datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S_%f")[:-3]


def save_pipeline_run(record: PipelineRunRecord, path: Path | None = None) -> Path:
    """Append a pipeline run record to the JSONL execution history file."""
    settings = get_settings()
    target = Path(path) if path else settings.pipeline_history_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record.to_dict()) + "\n")
    logger.info("Recorded pipeline run %s (%s) in %s", record.run_id, record.status, target)
    return target


def load_pipeline_history(path: Path | None = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Read recent pipeline execution records (newest first)."""
    settings = get_settings()
    target = Path(path) if path else settings.pipeline_history_path
    if not target.exists():
        return []
    records: List[Dict[str, Any]] = []
    with target.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                logger.warning("Skipping malformed history line in %s", target)
    records.reverse()
    return records[:limit]


def save_quality_report(report: Dict[str, Any], path: Path | None = None) -> Path:
    """Save the latest data quality report as JSON."""
    settings = get_settings()
    target = Path(path) if path else (settings.reports_dir / "latest_dq_report.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    logger.info("Saved data quality report to %s", target)
    return target


def load_latest_quality_report(path: Path | None = None) -> Dict[str, Any] | None:
    """Load the latest saved data quality report, if present."""
    settings = get_settings()
    target = Path(path) if path else (settings.reports_dir / "latest_dq_report.json")
    if not target.exists():
        return None
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)
