"""Cloud integration tests (skipped unless RUN_CLOUD_TESTS=1 is explicitly set).

Never runs paid queries or creates buckets automatically.
"""

from __future__ import annotations

import os

import pytest

from src.warehouse.bigquery_loader import BigQueryLoader

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_CLOUD_TESTS") != "1",
    reason="Set RUN_CLOUD_TESTS=1 to run live read-only GCP ADC tests.",
)


def test_bigquery_adc_live_connection():
    loader = BigQueryLoader()
    result = loader.test_connection()
    assert result["connected"] is True
