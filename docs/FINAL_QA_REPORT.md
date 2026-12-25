# Final QA & Testing Report

**Project:** Cloud Data Warehouse & Analytics Pipeline  
**Location:** `C:\Users\divye\OneDrive\Desktop\CloudDataWarehouse`  
**Date:** 2026-12-25  
**Environment:** Windows PowerShell 5.1, Python 3.14.6 (`venv`), Streamlit 1.69.0, dbt Core 1.13.0-b1, dbt-bigquery 1.12.5, Pytest 9.2.0

---

## 1. Project Execution Status
- **Overall Status:** **PASS (Local End-to-End Verified)**
- **Cloud Status:** Read-only ADC connectivity verified for BigQuery and GCS; **no cloud resources created** (billing disabled).

## 2. Features Tested
- `.gitignore` security coverage (`.env`, `venv/`, credentials JSON, `profiles.yml`, `*.log`, `*.pem`, `*.key`)
- Python bytecode compilation across all 30 `.py` files
- Synthetic data generation, CSV extraction, schema/null/duplicate/range/date/FK validation, rejected record isolation
- Star-schema transformation and local SQLite incremental UPSERT warehouse
- Pipeline idempotency across repeated executions
- All 11 Business Analytics SQL queries
- All 6 Streamlit pages via headless `streamlit.testing.v1.AppTest` (including KPI cross-check against direct SQL)
- Read-only Google BigQuery and GCS ADC connectivity
- `dbt parse` validation with temporary profile copied from `dbt_project/profiles.yml.example`
- Full `pytest -v` test suite

## 3. Summary of Test Results
- **Pytest Suite:** `10 passed, 1 skipped, 0 failed` (`3.29s`)
- **Streamlit `AppTest` Pages:** `6 / 6 passed` (0 exceptions)
- **Analytics SQL Queries:** `11 / 11 passed`
- **Database Integrity Checks:** `16 / 16 passed` (0 duplicate PKs, 0 null PKs, 0 orphan FKs, 0 rule violations)
- **Python Compile Check:** `30 / 30 files compiled cleanly`
- **dbt Parse:** `PASS` (exit code 0)
- **Live Chrome Browser Automation:** `SKIPPED` (Chrome remote debugging `DevToolsActivePort` not enabled on host)

## 4. Dataset Record Counts & Validation Results
| Dataset | Total Input | Valid | Rejected | Duplicates | Missing Values | Invalid FKs |
|---|---:|---:|---:|---:|---:|---:|
| `customers` | 506 | 497 | 9 | 6 | 3 | 0 |
| `products` | 120 | 117 | 3 | 0 | 0 | 0 |
| `orders` | 2,529 | 2,484 | 45 | 26 | 0 | 17 |
| `order_items` | 4,753 | 4,604 | 149 | 0 | 0 | 147 |
| **Total** | **7,908** | **7,702** | **206** | **32** | **3** | **164** |

- **Validity Rate:** `97.4%`

## 5. ETL Execution & Idempotency Results
| Run ID | Duration | Status | Extracted | Valid | Rejected | Inserted | Updated |
|---|---:|---|---:|---:|---:|---:|---:|
| `run_20261225_114148_325` | 0.708s | SUCCESS | 7,908 | 7,702 | 206 | 16,102 | 0 |
| `run_20261225_114150_719` | 3.093s | SUCCESS | 7,908 | 7,702 | 206 | 0 | 0 |
| `run_20261225_114747_555` | 2.955s | SUCCESS | 7,908 | 7,702 | 206 | 0 | 0 |
| `run_20261225_115131_966` | 2.700s | SUCCESS | 7,908 | 7,702 | 206 | 0 | 0 |

Repeated runs with unchanged input data consistently reported **0 inserted and 0 updated** (true idempotency).

## 6. Database Validation Results (`data/processed/warehouse.db`)
- **Row Counts:** `stg_customers` (497), `stg_products` (117), `stg_orders` (2,484), `stg_order_items` (4,604), `dim_customers` (497), `dim_products` (117), `dim_date` (698), `fact_orders` (2,484), `fact_order_items` (4,604)
- **PK Duplicates / NULLs:** `0` across all 9 tables
- **FK Orphans:** `0` (`fact_orders -> dim_customers`, `fact_orders -> dim_date`, `fact_order_items -> fact_orders`, `fact_order_items -> dim_products`)
- **Business Rule Checks:**
  - Negative order amounts / net revenue: `0`
  - Invalid item quantity / unit price: `0`
  - `line_total` calculation mismatches: `0`

## 7. Analytics SQL & Dashboard KPI Cross-Check
| Metric | Direct SQL (`sql/analytics/`) | Streamlit Overview (`AppTest`) | Match |
|---|---:|---:|---|
| Total Net Revenue | `$860,617.18` | `$860,617.18` | EXACT |
| Total Orders | `2,484` | `2,484` | EXACT |
| Average Order Value | `$388.89` | `$388.89` | EXACT |
| Total Customers | `497` | `497` | EXACT |
| Total Products | `117` | `117` | EXACT |

Additional SQL values:
- Gross order value: `$963,112.97` | Cancelled/returned value: `$102,495.79`
- Revenue orders: `2,213` | Non-revenue orders: `271`
- All 11 SQL files executed cleanly (`01_total_revenue.sql` through `11_payment_method_performance.sql`).

## 8. Streamlit Page-by-Page Testing Results (via `AppTest`)
| Page | Status | Exceptions | Key Findings |
|---|---|---:|---|
| `1_overview.py` | PASS | 0 | All 6 KPIs exact match vs SQL; 1 dataframe |
| `2_data_quality.py` | PASS | 0 | 6 metrics, 2 dataframes; verified restored to 7,908 / 7,702 / 206 after bug fix |
| `3_etl_monitoring.py` | PASS | 0 | 4 metrics, history table, confirmation safeguard button present |
| `4_data_explorer.py` | PASS | 0 | Data preview loaded; search input (`ORD-000001`) interactive check passed |
| `5_business_analytics.py` | PASS | 0 | All chart/table containers rendered with 0 errors |
| `6_pipeline_controls.py` | PASS | 0 | 5 control buttons rendered; `Validate raw CSVs` dry-run click passed |

*Note: Headless `AppTest` was used because Chrome DevTools remote debugging was unavailable (`ENOENT` on `DevToolsActivePort`).*

## 9. BigQuery, GCS & dbt Status
- **BigQuery Connectivity (ADC):** `PASS` — project `project-b20eba83-ab88-4e8b-b8e`, `0` datasets present.
- **GCS Connectivity (ADC):** `PASS` — read-only `list_buckets()` succeeded, `0` buckets present.
- **Billing Status:** `billingEnabled: false` (BigQuery Sandbox mode).
- **dbt Project Parsing (`dbt parse`):** `PASS` using temporary copy of `profiles.yml.example`.
- **dbt Run / Test:** `SKIPPED` — `%USERPROFILE%\.dbt\profiles.yml` is not configured and BigQuery source tables have not been populated in the cloud.
- **Actual Cloud Resources Created:** **None.**

## 10. Bugs Discovered & Fixed
1. **Integration test overwrote live DQ report & rejected/processed outputs (HIGH):**
   - *Cause:* `run_etl_pipeline()` hardcoded `settings.processed_dir`, `settings.rejected_dir`, and `latest_dq_report.json` even when tests passed temporary `raw_dir`, `warehouse_db_path`, and `history_path`. This caused `pytest` to overwrite the live Data Quality page report with `297` rows from the synthetic test fixture.
   - *Fix:* Added optional `processed_dir`, `rejected_dir`, and `report_path` parameters to `run_etl_pipeline()` in `src/pipeline.py`, updated `tests/integration/test_pipeline_integration.py` to use `tmp_path` for all outputs, re-ran `python -m src.pipeline`, and re-verified `pytest` leaves `latest_dq_report.json` intact at `7,908` rows.
2. **dbt 1.13 generic test deprecation warnings (MEDIUM):**
   - *Cause:* `dbt_project/models/marts/schema.yml` placed `values`, `to`, and `field` at the top level instead of nested under `arguments:` (7 warnings).
   - *Fix:* Updated `dbt_project/models/marts/schema.yml` to nest all generic test arguments under `arguments:`.
3. **Pandas 4 deprecation warning (LOW — fixed prior to QA re-run):**
   - *Fix:* Replaced `date_range.dayofweek` with `date_range.day_of_week` in `src/transformation/transformer.py`.

## 11. Remaining Issues & Limitations
- Chrome remote debugging is disabled on the host, so visual browser clicking could not be automated by the browser agent. (The app IS running live at `http://localhost:8501` for manual visual inspection.)
- `billingEnabled: false` restricts GCS bucket creation and BigQuery DML `MERGE`.
- Looker Studio report is documented (`docs/LOOKER_STUDIO_GUIDE.md`) and not yet published.

## 12. Commands to Run the Project (Windows PowerShell)
```powershell
cd C:\Users\divye\OneDrive\Desktop\CloudDataWarehouse
.\venv\Scripts\Activate.ps1
python -m src.utils.data_generator
python -m src.pipeline
pytest -v
streamlit run dashboard/app.py
```
