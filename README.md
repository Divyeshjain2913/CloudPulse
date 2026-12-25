# CloudDW — E-Commerce Cloud Data Warehouse & Analytics Platform

An end-to-end, portfolio-ready **Cloud Data Engineering & Analytics Platform** featuring a modular Python ETL pipeline, **Google BigQuery Sandbox**, **dbt Core**, **FastAPI**, a modern dark-navy **React + TypeScript + Tailwind CSS** SaaS frontend, **Looker Studio** BI views, and a **Streamlit** operational fallback.

---

## Architecture Diagram

```mermaid
flowchart LR
    A["Synthetic Generator<br/>(Python / NumPy)"] --> B["Raw CSVs<br/>customers, products,<br/>orders, order_items"]
    B --> C["Storage Layer<br/>Local Adapter (default)<br/>or GCS Adapter"]
    C --> D["Python ETL<br/>Extract & Validate"]
    D -->|Invalid rows| E["Rejected CSVs<br/>& DQ Report JSON"]
    D -->|Valid rows| F["Transform & Load<br/>Staging + Star Schema"]
    F --> G["Local SQLite DW<br/>(Incremental UPSERT)"]
    F --> H["BigQuery Sandbox<br/>ecommerce_dw (9 tables)"]
    H --> I["dbt Core<br/>ecommerce_dw_analytics<br/>(5 views, 5 tables, 30 tests)"]
    I --> J["3 BI Views<br/>vw_looker_*"]
    J --> K["FastAPI REST API<br/>(localhost:8000)"]
    G --> K
    K --> L["React + TS SaaS UI<br/>(localhost:5173)"]
    J --> M["Looker Studio<br/>(Optional BI)"]
```

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend (SaaS UI)** | React 19, TypeScript, Vite, Tailwind CSS v4, Recharts, Lucide React |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **ETL & Data Processing** | Python 3.11+, Pandas, NumPy, PyArrow, Python `logging` |
| **Cloud Warehouse** | Google BigQuery (`asia-south1`, Sandbox mode), Application Default Credentials (ADC) |
| **Transformations & DQ** | dbt Core, dbt-bigquery (5 views, 5 tables, 30 passing tests) |
| **Fallback UI & BI** | Streamlit (7 pages), Plotly, Google Looker Studio SQL Views |
| **Testing** | Pytest, pytest-mock |

---

## Key Features

- **Synthetic Data Generator**: Reproducible e-commerce CSVs with controlled bad records (duplicates, nulls, negative prices, orphan foreign keys).
- **Modular ETL & Validation**: Schema, null, duplicate, numeric range, date, and foreign-key checks with full rejected-record isolation (`data/rejected/`).
- **Idempotent Warehouse Loading**:
  - Local SQLite mirror with true incremental UPSERT (`0` inserts / `0` updates on unchanged re-runs).
  - BigQuery Sandbox-safe `WRITE_TRUNCATE` load jobs (zero DML `MERGE` when `BIGQUERY_SANDBOX_MODE=true`).
- **Verified BigQuery + dbt Core Pipeline**:
  - `ecommerce_dw`: 9 source/staging/warehouse tables (**16,102 rows**).
  - `ecommerce_dw_analytics`: 5 dbt staging/intermediate views + 5 mart tables + **30/30 passing dbt tests**.
  - 3 deployed BI views: `vw_looker_orders_bi`, `vw_looker_sales_items_bi`, `vw_looker_customer_summary_bi`.
- **Modern React + FastAPI SaaS App**:
  - Collapsible dark-navy sidebar, sticky top bar, live status badges, smooth transitions, Lucide icons.
  - 7 full pages: **Executive BI (Live BigQuery)**, **Overview**, **Business Analytics**, **Data Explorer** (masked emails), **Data Quality**, **ETL Monitoring**, **Pipeline Controls**.
- **Zero Hardcoded Metrics & Zero Exposed Secrets**: Uses Google ADC on the backend; frontend contains zero credentials.

---

## Project Structure

```text
CloudDataWarehouse/
├── backend/
│   └── main.py                   # FastAPI REST API (BigQuery + SQLite + ETL)
├── frontend/                     # React + TypeScript + Vite + Tailwind CSS SaaS app
│   ├── index.html
│   ├── vite.config.ts
│   └── src/
│       ├── components/           # Layout, KpiCard, ChartCard, StatusBadge
│       ├── pages/                # 7 dashboard & operations pages
│       ├── api.ts                # Typed API client & formatters
│       └── types.ts              # Shared TypeScript interfaces
├── dashboard/                    # Original Streamlit app (kept as fallback)
├── config/settings.py            # Environment-driven configuration (.env + ADC)
├── src/
│   ├── ingestion/extractor.py
│   ├── validation/validator.py
│   ├── transformation/transformer.py
│   ├── warehouse/                # local_warehouse.py & bigquery_loader.py
│   ├── utils/                    # data_generator, storage, monitoring, logger
│   └── pipeline.py               # End-to-end ETL orchestrator
├── dbt_project/                  # dbt-bigquery project (10 models, 30 tests)
├── sql/
│   ├── schema/bigquery_ddl.sql
│   └── analytics/                # 11 business queries + looker_studio_views.sql
├── docs/                         # LOOKER_STUDIO_GUIDE.md, FINAL_QA_REPORT.md, TEST_CASES.md
├── tests/                        # Unit, integration & opt-in cloud tests
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## Screenshots

| Warehouse Overview | Business Analytics |
|---|---|
| ![Warehouse Overview](docs/screenshots/overview.png) | ![Business Analytics](docs/screenshots/business-analytics.png) |

| Data Quality | ETL Monitoring |
|---|---|
| ![Data Quality](docs/screenshots/data-quality.png) | ![ETL Monitoring](docs/screenshots/etl-monitoring.png) |

---

## Local Setup & Installation (Windows PowerShell)

### 1. Clone & Python Environment
```powershell
git clone <YOUR_GITHUB_REPO_URL>
cd CloudDataWarehouse

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install fastapi
```

### 2. Configure Environment Variables
```powershell
Copy-Item .env.example .env
```
Edit `.env` with your GCP Project ID and region (defaults run fully locally):
```env
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=asia-south1
BIGQUERY_DATASET=ecommerce_dw
BIGQUERY_SANDBOX_MODE=true
STORAGE_MODE=local
DATA_MODE=local
```

### 3. Authenticate with Google Cloud (ADC — Optional for Cloud Mode)
```powershell
gcloud auth application-default login
gcloud config set project your-gcp-project-id
```

### 4. Generate Data & Run Local ETL
```powershell
python -m src.utils.data_generator
python -m src.pipeline
pytest -v
```

### 5. Install Frontend Dependencies
```powershell
cd frontend
npm install
cd ..
```

---

## Running the Applications

```powershell
# Terminal 1 — FastAPI Backend (http://localhost:8000)
.\venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — React SaaS Frontend (http://localhost:5173)
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173

# Optional Fallback — Streamlit App (http://localhost:8501)
.\venv\Scripts\streamlit.exe run dashboard/app.py
```

---

## BigQuery & dbt Core Commands

```powershell
# 1. Copy the ADC profile template (no keys/passwords stored)
New-Item -ItemType Directory -Force "$env:USERPROFILE\.dbt" | Out-Null
Copy-Item dbt_project\profiles.yml.example "$env:USERPROFILE\.dbt\profiles.yml"

# 2. Verify, build, and test dbt models in ecommerce_dw_analytics
dbt debug --project-dir dbt_project
dbt run --project-dir dbt_project
dbt test --project-dir dbt_project
```

> **Note for BigQuery Sandbox:** Fact models (`fact_orders`, `fact_order_items`) use `materialized='table'` with `cluster_by` (no `partition_by` and no DML `MERGE`) so all historical rows are retained without Sandbox 60-day partition expiration.

---

## Documentation & Reports

- [Looker Studio Setup Guide](docs/LOOKER_STUDIO_GUIDE.md)
- [Final QA Report](docs/FINAL_QA_REPORT.md)
- [QA Test Cases Log](docs/TEST_CASES.md)

---

## Security & Cost Notes

- Never commit `.env`, `profiles.yml`, service account JSON keys, `venv/`, `node_modules/`, or generated data/log files (all excluded via `.gitignore`).
- Authentication uses Google Application Default Credentials (ADC) exclusively.
- Runs completely free in local mode or within Google BigQuery Sandbox limits (`billingEnabled: false`).
