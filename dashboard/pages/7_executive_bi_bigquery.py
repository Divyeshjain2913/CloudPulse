"""Page 7: Executive BI (Live BigQuery) — enterprise dark navy executive dashboard.

Reads directly from the three verified BigQuery views in
`project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics` using ADC.
Zero KPI values are hardcoded.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.charts import (
    PRIMARY,
    SECONDARY,
    SLATE,
    _apply_theme,
    bar_chart,
    revenue_trend_chart,
    status_donut_chart,
)
from dashboard.components.ui import (
    format_currency,
    format_int,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from dashboard.utils.bigquery_bi import (
    clear_live_bi_cache,
    fetch_live_bi_views,
    get_bq_target_label,
)

# Header bar
hdr_left, hdr_right = st.columns([4.2, 1], vertical_alignment="bottom")
with hdr_left:
    render_page_header(
        title="Executive BI (live BigQuery)",
        subtitle=(
            f"Live read-only analytics from `{get_bq_target_label()}` "
            "(Sandbox safe · 5-min cache · ADC authentication)."
        ),
        badge_text="Live BigQuery · Sandbox",
        badge_color="green",
    )
with hdr_right:
    if st.button("Refresh BigQuery", icon=":material/refresh:", width="stretch"):
        clear_live_bi_cache()
        st.rerun()

# Load live data from BigQuery
try:
    with st.spinner("Querying live BigQuery BI views..."):
        orders_df, items_df, customers_df = fetch_live_bi_views()
except Exception as exc:
    st.error(
        f"Could not read live data from BigQuery `{get_bq_target_label()}`: {exc}",
        title="BigQuery connection error",
    )
    st.stop()

# Interactive filter toolbar
min_date = orders_df["order_date"].min().date()
max_date = orders_df["order_date"].max().date()
all_statuses = sorted(orders_df["order_status"].dropna().unique().tolist())
all_countries = sorted(orders_df["country"].dropna().unique().tolist())
all_categories = sorted(items_df["category"].dropna().unique().tolist())

with st.container(border=True):
    f1, f2, f3, f4 = st.columns([1.2, 1.0, 1.0, 1.0])
    with f1:
        date_range = st.date_input(
            "Order date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="bq_bi_dates",
        )
    with f2:
        sel_countries = st.multiselect(
            "Country",
            all_countries,
            default=all_countries,
            key="bq_bi_country",
        )
    with f3:
        sel_statuses = st.multiselect(
            "Order status",
            all_statuses,
            default=all_statuses,
            key="bq_bi_status",
        )
    with f4:
        sel_categories = st.multiselect(
            "Category (item charts)",
            all_categories,
            default=all_categories,
            key="bq_bi_cat",
        )

if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date)

f_orders = orders_df[
    (orders_df["order_date"] >= start_dt)
    & (orders_df["order_date"] <= end_dt)
    & (orders_df["order_status"].isin(sel_statuses))
    & (orders_df["country"].isin(sel_countries))
]
f_items = items_df[
    (items_df["order_date"] >= start_dt)
    & (items_df["order_date"] <= end_dt)
    & (items_df["order_status"].isin(sel_statuses))
    & (items_df["country"].isin(sel_countries))
    & (items_df["category"].isin(sel_categories))
]
f_customers = customers_df[customers_df["country"].isin(sel_countries)]

# KPI Scorecards (Row 1 — 100% live from BigQuery)
total_revenue = float(f_orders["net_revenue"].sum())
total_orders = int(f_orders["order_id"].nunique())
rev_orders = int(f_orders.loc[f_orders["is_revenue_order"] == 1, "order_id"].nunique())
aov = (total_revenue / rev_orders) if rev_orders > 0 else 0.0
total_customers = int(f_customers["customer_id"].nunique())

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Total net revenue", format_currency(total_revenue), "Excludes Cancelled & Returned orders")
with k2:
    render_kpi_card("Total orders", format_int(total_orders), f"{rev_orders:,} revenue-generating orders")
with k3:
    render_kpi_card("Average order value", format_currency(aov), "Net revenue ÷ revenue-generating orders")
with k4:
    render_kpi_card("Total customers", format_int(total_customers), "From vw_looker_customer_summary_bi")

st.space("small")

# Row 2: Monthly Revenue Trend & Orders by Status
r2c1, r2c2 = st.columns([1.45, 1.0])
with r2c1:
    with st.container(border=True):
        monthly = (
            f_orders.groupby("year_month", as_index=False)
            .agg(monthly_revenue=("net_revenue", "sum"))
            .sort_values("year_month")
        )
        if monthly.empty:
            st.info("No order data matches the selected filters.")
        else:
            st.plotly_chart(
                revenue_trend_chart(monthly, title="Monthly net revenue trend"),
                width="stretch",
                alt="Line chart of live BigQuery monthly net revenue trend",
            )
with r2c2:
    with st.container(border=True):
        status_grp = (
            f_orders.groupby("order_status", as_index=False)
            .agg(order_count=("order_id", "nunique"))
        )
        if status_grp.empty:
            st.info("No order statuses match the selected filters.")
        else:
            st.plotly_chart(
                status_donut_chart(status_grp, title="Orders by status"),
                width="stretch",
                alt="Donut chart of order status distribution from BigQuery",
            )

# Row 3: Top 10 Products & Revenue by Product Category
r3c1, r3c2 = st.columns(2)
with r3c1:
    with st.container(border=True):
        top_prods = (
            f_items.groupby("product_name", as_index=False)
            .agg(revenue=("net_item_revenue", "sum"))
            .sort_values("revenue", ascending=False)
            .head(10)
            .sort_values("revenue", ascending=True)
        )
        if top_prods.empty:
            st.info("No product records match the selected filters.")
        else:
            st.plotly_chart(
                bar_chart(
                    top_prods,
                    x="revenue",
                    y="product_name",
                    title="Top 10 products by net item revenue",
                    orientation="h",
                    color=PRIMARY,
                    currency=True,
                    height=370,
                ),
                width="stretch",
                alt="Horizontal bar chart of top 10 products from BigQuery",
            )
with r3c2:
    with st.container(border=True):
        cat_grp = (
            f_items.groupby("category", as_index=False)
            .agg(revenue=("net_item_revenue", "sum"))
            .sort_values("revenue", ascending=False)
        )
        if cat_grp.empty:
            st.info("No category records match the selected filters.")
        else:
            st.plotly_chart(
                bar_chart(
                    cat_grp,
                    x="category",
                    y="revenue",
                    title="Revenue by product category",
                    color=SECONDARY,
                    currency=True,
                    height=370,
                ),
                width="stretch",
                alt="Bar chart of revenue by product category from BigQuery",
            )

# Row 4: Revenue by Country & Customer Segments
r4c1, r4c2 = st.columns([1.35, 1.0])
with r4c1:
    with st.container(border=True):
        country_grp = (
            f_orders.groupby("country", as_index=False)
            .agg(net_revenue=("net_revenue", "sum"))
            .sort_values("net_revenue", ascending=True)
        )
        if country_grp.empty:
            st.info("No country data matches the selected filters.")
        else:
            st.plotly_chart(
                bar_chart(
                    country_grp,
                    x="net_revenue",
                    y="country",
                    title="Revenue by country",
                    orientation="h",
                    color="#8B5CF6",
                    currency=True,
                    height=350,
                ),
                width="stretch",
                alt="Horizontal bar chart of net revenue by country from BigQuery",
            )
with r4c2:
    with st.container(border=True):
        seg_grp = (
            f_customers.groupby("customer_segment", as_index=False)
            .agg(customers=("customer_id", "nunique"))
        )
        if seg_grp.empty:
            st.info("No customer segment data available.")
        else:
            fig_seg = px.pie(
                seg_grp,
                names="customer_segment",
                values="customers",
                hole=0.58,
                color="customer_segment",
                color_discrete_map={
                    "Repeat": SECONDARY,
                    "One-Time": PRIMARY,
                    "No Revenue Orders": SLATE,
                },
            )
            fig_seg.update_traces(
                textposition="inside",
                textinfo="percent",
                hovertemplate="%{label}<br>Customers: %{value:,} (%{percent})<extra></extra>",
            )
            st.plotly_chart(
                _apply_theme(fig_seg, "Customer segments", height=350),
                width="stretch",
                alt="Donut chart showing repeat vs one-time customer segments",
            )

# Row 5: Top 10 Customers Table
render_section_header(
    "Top 10 customers by lifetime revenue",
    "Customer-grain summary sourced directly from `vw_looker_customer_summary_bi`.",
)
with st.container(border=True):
    top_cust = (
        f_customers[
            [
                "customer_name",
                "country",
                "city",
                "customer_segment",
                "total_orders",
                "revenue_orders",
                "lifetime_revenue",
                "avg_order_value",
            ]
        ]
        .sort_values("lifetime_revenue", ascending=False)
        .head(10)
    )
    st.dataframe(
        top_cust,
        width="stretch",
        hide_index=True,
        alt="Table of top 10 customers by lifetime revenue from BigQuery",
        column_config={
            "lifetime_revenue": st.column_config.NumberColumn("Lifetime revenue", format="$%.2f"),
            "avg_order_value": st.column_config.NumberColumn("AOV", format="$%.2f"),
        },
    )
