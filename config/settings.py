"""Configuration management for the Cloud Data Warehouse pipeline.

Loads settings from environment variables (and `.env` if present) without
hardcoding secrets or credentials. Uses Google Application Default Credentials
(ADC) for GCP authentication.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Strongly-typed application settings."""

    project_root: Path = PROJECT_ROOT

    # Directories
    data_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data")
    raw_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "raw")
    processed_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "processed")
    rejected_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "rejected")
    reports_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "reports")
    logs_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "logs")
    local_warehouse_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "data" / "processed" / "warehouse.db"
    )
    pipeline_history_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "logs" / "pipeline_history.jsonl"
    )

    # Google Cloud settings (ADC authentication only)
    gcp_project_id: str = field(
        default_factory=lambda: os.getenv("GCP_PROJECT_ID", "project-b20eba83-ab88-4e8b-b8e")
    )
    gcp_location: str = field(default_factory=lambda: os.getenv("GCP_LOCATION", "US"))

    # BigQuery settings
    bigquery_dataset: str = field(
        default_factory=lambda: os.getenv("BIGQUERY_DATASET", "ecommerce_dw")
    )
    bigquery_staging_dataset: str = field(
        default_factory=lambda: os.getenv("BIGQUERY_STAGING_DATASET", "ecommerce_staging")
    )
    bigquery_marts_dataset: str = field(
        default_factory=lambda: os.getenv("BIGQUERY_MARTS_DATASET", "ecommerce_marts")
    )
    bigquery_sandbox_mode: bool = field(
        default_factory=lambda: os.getenv("BIGQUERY_SANDBOX_MODE", "true").lower() == "true"
    )

    # Google Cloud Storage settings
    gcs_bucket_name: str = field(
        default_factory=lambda: os.getenv(
            "GCS_BUCKET_NAME", "ecommerce-dw-raw-project-b20eba83"
        )
    )
    gcs_prefix: str = field(default_factory=lambda: os.getenv("GCS_PREFIX", "ecommerce"))

    # Runtime modes
    storage_mode: str = field(
        default_factory=lambda: os.getenv("STORAGE_MODE", "local").lower()
    )
    data_mode: str = field(
        default_factory=lambda: os.getenv("DATA_MODE", "local").lower()
    )

    # Synthetic data generation defaults
    synthetic_seed: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_SEED", "42"))
    )
    synthetic_customers: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_CUSTOMERS", "500"))
    )
    synthetic_products: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_PRODUCTS", "120"))
    )
    synthetic_orders: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_ORDERS", "2500"))
    )
    synthetic_error_rate: float = field(
        default_factory=lambda: float(os.getenv("SYNTHETIC_ERROR_RATE", "0.03"))
    )

    # Logging
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper())

    def ensure_directories(self) -> None:
        """Create required local directories if they do not exist."""
        for directory in (
            self.raw_dir,
            self.processed_dir,
            self.rejected_dir,
            self.reports_dir,
            self.logs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    """Return a fresh Settings instance populated from the environment."""
    settings = Settings()
    settings.ensure_directories()
    return settings
