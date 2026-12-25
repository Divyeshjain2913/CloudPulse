"""Page 1: Overview — executive KPIs, monthly trend, category revenue, recent runs."""

from __future__ import annotations

import streamlit as st

from dashboard.components.charts import SECONDARY, bar_chart, revenue_trend_chart
from dashboard.components.ui import (
    format_currency,
    format_int,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from dashboard.utils.data_access import (
    get_app_status,
    get_pipeline_history_df,
    load_category_revenue,
    load_monthly_revenue,
    load_overview_kpis,
)

status = get_app_status()
if status["data_mode"] == "local":
    subtitle = (
        "Dashboard KPIs and charts read synthetic demo data from the local SQLite "
        "star-schema warehouse (`data/processed/warehouse.db`)."
    )
else:
    subtitle = (
        "Dashboard KPIs and charts read from the local SQLite warehouse "
        "(`data/processed/warehouse.db`). "
        f"Configured ETL `DATA_MODE` is `{status['data_mode']}` "
        f"(target dataset: `{status['project_id']}.{status['dataset']}`)."
    )

render_page_header(
    title="Overview",
    subtitle=subtitle,
    badge_text="Local SQLite Mirror",
    badge_color="blue",
)

kpis = load_overview_kpis()
history_df = get_pipeline_history_df(limit=5)

if not kpis:
    st.warning("No warehouse data found yet. Open **Pipeline controls** to generate synthetic data and run the ETL pipeline.")
    st.stop()

latest_status = str(history_df.iloc[0]["status"]) if not history_df.empty else "NO RUNS"

row1 = st.columns(3)
with row1[0]:
    render_kpi_card("Total net revenue", format_currency(kpis["total_revenue"]), "Excludes cancelled and returned orders")
with row1[1]:
    render_kpi_card("Total orders", format_int(kpis["total_orders"]), f"{kpis['revenue_orders']:,} revenue-generating orders")
with row1[2]:
    render_kpi_card("Average order value", format_currency(kpis["avg_order_value"]))

row2 = st.columns(3)
with row2[0]:
    render_kpi_card("Total customers", format_int(kpis["total_customers"]))
with row2[1]:
    render_kpi_card("Total products", format_int(kpis["total_products"]))
with row2[2]:
    render_kpi_card("Latest pipeline status", latest_status)

st.space("small")

chart_col1, chart_col2 = st.columns([1.4, 1.0])
with chart_col1:
    with st.container(border=True):
        monthly_df = load_monthly_revenue()
        if not monthly_df.empty:
            st.plotly_chart(revenue_trend_chart(monthly_df), width="stretch", alt="Monthly net revenue trend chart")
        else:
            st.info("No monthly revenue records available.")

with chart_col2:
    with st.container(border=True):
        cat_df = load_category_revenue()
        if not cat_df.empty:
            st.plotly_chart(
                bar_chart(
                    cat_df.sort_values("revenue"),
                    x="revenue",
                    y="category",
                    title="Revenue by category",
                    orientation="h",
                    color=SECONDARY,
                    currency=True,
                ),
                width="stretch",
                alt="Horizontal bar chart of revenue by product category",
            )
        else:
            st.info("No category revenue records available.")

render_section_header("Recent pipeline executions", "Latest runs recorded in `logs/pipeline_history.jsonl`.")
if history_df.empty:
    st.info("No pipeline execution logs found yet.")
else:
    display_cols = [
        "run_id",
        "started_at",
        "duration_seconds",
        "status",
        "records_extracted",
        "records_valid",
        "records_rejected",
        "records_inserted",
        "records_updated",
    ]
    st.dataframe(
        history_df[[c for c in display_cols if c in history_df.columns]],
        width="stretch",
        hide_index=True,
        alt="Table of recent ETL pipeline execution runs",
    )
