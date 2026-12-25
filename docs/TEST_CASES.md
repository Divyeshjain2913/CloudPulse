# QA Test Cases Log

| ID | Description | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| TC-01 | Verify `.gitignore` excludes secrets, `.env`, `venv/`, credentials, `profiles.yml`, and logs | All sensitive patterns present | All 11 patterns verified present | PASS |
| TC-02 | Compile all Python modules (`src/`, `dashboard/`, `config/`, `tests/`) | 0 syntax errors | 30 Python files compiled cleanly | PASS |
| TC-03 | Run `pytest` unit test suite (schema, nulls, dupes, prices, FKs, transforms, UPSERT, storage, mocked BQ) | All unit tests pass | 9/9 unit tests passed | PASS |
| TC-04 | Run `pytest` end-to-end local integration & idempotency test | Run 1 inserts > 0; Run 2 inserts 0 & updates 0; live files untouched | Passed in isolation after `src/pipeline.py` fix | PASS |
| TC-05 | Run live ETL pipeline idempotency check | Run 4 inserted=0, updated=0, status=SUCCESS | `run_20261225_115131_966` completed in 2.70s, 0 ins / 0 upd | PASS |
| TC-06 | Verify live DQ report isolation after `pytest` | `latest_dq_report.json` keeps `total_input: 7908` | Verified `total_input: 7908`, `valid: 7702`, `rejected: 206` | PASS |
| TC-07 | Check PK uniqueness & non-null across all 9 SQLite tables | 0 duplicates, 0 nulls | 0 duplicates, 0 nulls on all 9 tables | PASS |
| TC-08 | Check FK integrity across star schema | 0 orphan rows | 0 orphans on all 4 FK checks | PASS |
| TC-09 | Check business rules (negative totals, qty <= 0, `line_total` formula) | 0 violations | 0 violations across all checks | PASS |
| TC-10 | Execute all 11 SQL queries in `sql/analytics/` | All 11 execute without error | 11/11 executed successfully | PASS |
| TC-11 | Cross-check Overview KPIs against direct SQL | Exact match | Revenue `$860,617.18`, Orders `2,484`, AOV `$388.89` matched | PASS |
| TC-12 | Test Streamlit `1_overview.py` via `AppTest` | 0 exceptions, 6 metrics, 1 dataframe | Passed (0 exceptions) | PASS |
| TC-13 | Test Streamlit `2_data_quality.py` via `AppTest` | 0 exceptions, 6 metrics, 2 dataframes | Passed (0 exceptions) | PASS |
| TC-14 | Test Streamlit `3_etl_monitoring.py` via `AppTest` | 0 exceptions, history table, trigger button | Passed (0 exceptions) | PASS |
| TC-15 | Test Streamlit `4_data_explorer.py` & search widget via `AppTest` | 0 exceptions, search filters table | Passed (0 exceptions) | PASS |
| TC-16 | Test Streamlit `5_business_analytics.py` via `AppTest` | 0 exceptions, charts & 2 tables render | Passed (0 exceptions) | PASS |
| TC-17 | Test Streamlit `6_pipeline_controls.py` & dry-run validator via `AppTest` | 0 exceptions, validator runs cleanly | Passed (0 exceptions) | PASS |
| TC-18 | Visual Chrome browser test at `http://localhost:8501` | Inspect rendered UI in Chrome | Chrome remote debugging (`DevToolsActivePort`) not enabled | SKIPPED |
| TC-19 | Read-only BigQuery ADC connectivity check | Connect and list datasets without error | Connected; 0 datasets found | PASS |
| TC-20 | Read-only GCS ADC connectivity check (no bucket creation) | `list_buckets()` succeeds without error | Succeeded; 0 buckets found | PASS |
| TC-21 | `dbt parse` validation using `profiles.yml.example` | Exit code 0 | Exit code 0; fixed 7 deprecation warnings in `schema.yml` | PASS |
| TC-22 | Live `dbt run` / `dbt test` and `tests/cloud/test_gcp_connection.py` | Execute against cloud BigQuery | Skipped (no `~/.dbt/profiles.yml`, `RUN_CLOUD_TESTS!=1`, billing off) | SKIPPED |
