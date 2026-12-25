"""Main entrypoint for the E-commerce Cloud Data Warehouse Analytics Platform.

Run from the project root on Windows PowerShell:
    venv\\Scripts\\streamlit.exe run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils.data_access import get_app_status

st.set_page_config(
    page_title="Cloud Data Warehouse Platform",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

status = get_app_status()

with st.sidebar:
    st.markdown("### :material/cloud_sync: CloudDW Platform")
    st.caption("E-commerce Data Warehouse & Analytics")
    st.divider()

pages = {
    "Analytics": [
        st.Page("pages/7_executive_bi_bigquery.py", title="Executive BI (BigQuery)", icon=":material/cloud_done:"),
        st.Page("pages/1_overview.py", title="Overview", icon=":material/dashboard:", default=True),
        st.Page("pages/5_business_analytics.py", title="Business analytics", icon=":material/insights:"),
        st.Page("pages/4_data_explorer.py", title="Data explorer", icon=":material/table_view:"),
    ],
    "Operations": [
        st.Page("pages/2_data_quality.py", title="Data quality", icon=":material/verified:"),
        st.Page("pages/3_etl_monitoring.py", title="ETL monitoring", icon=":material/monitoring:"),
        st.Page("pages/6_pipeline_controls.py", title="Pipeline controls", icon=":material/tune:"),
    ],
}

nav = st.navigation(pages)

with st.sidebar:
    st.divider()
    etl_label = "BigQuery (ETL target)" if status["data_mode"] == "bigquery" else "Local SQLite (demo)"
    st.caption(f"ETL target: **{etl_label}**")
    st.caption("Overview source: **Local SQLite**")
    st.caption(f"Storage mode: **{status['storage_mode'].upper()}**")
    st.caption(f"Project: `{status['project_id']}`")
    if status["sandbox_mode"]:
        st.badge("BigQuery Sandbox", color="orange")

nav.run()
