"""Page 6: Pipeline Controls — generate data, validate, run ETL, check GCP, refresh."""

from __future__ import annotations

import streamlit as st

from dashboard.components.ui import render_page_header
from dashboard.utils.data_access import check_bigquery_status, clear_all_caches, get_app_status
from src.ingestion.extractor import extract_all_datasets
from src.pipeline import run_etl_pipeline
from src.utils.data_generator import generate_all_datasets
from src.validation.validator import validate_all_datasets

render_page_header(
    title="Pipeline controls",
    subtitle="Execute real local operations safely. Cloud write operations remain safeguarded.",
    badge_text="Operations",
    badge_color="blue",
)

status = get_app_status()

with st.container(border=True):
    st.subheader("1. Generate synthetic e-commerce datasets")
    with st.form("generate_data_form"):
        c1, c2, c3, c4 = st.columns(4)
        n_customers = c1.number_input("Customers", min_value=50, max_value=5000, value=500, step=50)
        n_products = c2.number_input("Products", min_value=20, max_value=500, value=120, step=10)
        n_orders = c3.number_input("Orders", min_value=100, max_value=20000, value=2500, step=100)
        seed = c4.number_input("Random seed", min_value=1, max_value=99999, value=42, step=1)
        error_rate = st.slider("Injected anomaly rate", min_value=0.0, max_value=0.10, value=0.03, step=0.01)
        gen_submitted = st.form_submit_button("Generate CSV datasets", icon=":material/dataset:", type="primary")

    if gen_submitted:
        with st.spinner("Generating synthetic CSV files..."):
            summary = generate_all_datasets(
                n_customers=int(n_customers),
                n_products=int(n_products),
                n_orders=int(n_orders),
                seed=int(seed),
                error_rate=float(error_rate),
            )
        st.success(
            f"Generated customers={summary.customers}, products={summary.products}, "
            f"orders={summary.orders}, order_items={summary.order_items} "
            f"(injected issues: {summary.injected_issues})."
        )

col_a, col_b = st.columns(2)
with col_a:
    with st.container(border=True):
        st.subheader("2. Run data validation only")
        st.caption("Validates raw CSV files without modifying the warehouse.")
        if st.button("Validate raw CSVs", icon=":material/rule:", width="stretch"):
            try:
                raw = extract_all_datasets()
                res = validate_all_datasets(raw)
                rows = [
                    {
                        "Dataset": k,
                        "Input": m.total_input,
                        "Valid": m.valid_records,
                        "Rejected": m.rejected_records,
                        "Duplicates": m.duplicate_records,
                        "Invalid FKs": m.invalid_foreign_keys,
                    }
                    for k, m in res.metrics.items()
                ]
                st.dataframe(rows, width="stretch", hide_index=True, alt="Validation dry-run summary")
            except Exception as exc:
                st.error(f"Validation failed: {exc}", title="Validation error")

with col_b:
    with st.container(border=True):
        st.subheader("3. Run ETL pipeline (local)")
        st.caption("Extracts, validates, transforms, and incrementally upserts the local warehouse.")
        if st.button("Run local ETL", icon=":material/play_arrow:", type="primary", width="stretch"):
            try:
                with st.spinner("Running ETL pipeline..."):
                    rec = run_etl_pipeline(storage_mode="local", data_mode="local")
                    clear_all_caches()
                st.success(
                    f"Completed `{rec.run_id}` in {rec.duration_seconds:.2f}s — "
                    f"inserted {rec.records_inserted:,}, updated {rec.records_updated:,}."
                )
            except Exception as exc:
                st.error(f"ETL failed: {exc}", title="ETL error")

col_c, col_d = st.columns(2)
with col_c:
    with st.container(border=True):
        st.subheader("4. Check BigQuery ADC connectivity")
        st.caption(f"Read-only check against `{status['project_id']}` (zero query cost).")
        if st.button("Test BigQuery connection", icon=":material/cloud_done:", width="stretch"):
            with st.spinner("Checking ADC credentials and BigQuery API..."):
                bq_res = check_bigquery_status()
            if bq_res["connected"]:
                st.success(
                    f"Connected to `{bq_res['project_id']}` — "
                    f"{bq_res['dataset_count']} dataset(s) found. Sandbox mode: `{bq_res['sandbox_mode']}`."
                )
            else:
                st.error(f"Connection failed: {bq_res.get('error')}", title="BigQuery connection error")

with col_d:
    with st.container(border=True):
        st.subheader("5. Refresh dashboard cache")
        st.caption("Clears cached query results so charts immediately reflect new runs.")
        if st.button("Refresh dashboard data", icon=":material/refresh:", width="stretch"):
            clear_all_caches()
            st.success("Dashboard cache cleared.")

st.info(
    "Cloud billing safeguard: GCS bucket creation and paid BigQuery writes are disabled in this UI by default. "
    "Use `dbt_project/` commands via PowerShell after verifying your BigQuery Sandbox or billed project settings.",
    title="Cost & safety notice",
)
