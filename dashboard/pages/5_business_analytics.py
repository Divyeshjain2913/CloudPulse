"""Page 5: Business Analytics — interactive Plotly deep-dives (local SQLite mirror)."""

from __future__ import annotations

import streamlit as st

from dashboard.components.charts import (
    ACCENT,
    PRIMARY,
    PURPLE,
    SECONDARY,
    bar_chart,
    revenue_trend_chart,
    stacked_retention_chart,
    status_donut_chart,
)
from dashboard.components.ui import render_page_header, render_section_header
from dashboard.utils.data_access import (
    load_category_revenue,
    load_customer_retention,
    load_geography_revenue,
    load_monthly_revenue,
    load_order_status_distribution,
    load_payment_methods,
    load_top_customers,
    load_top_products,
)

render_page_header(
    title="Business analytics",
    subtitle="Interactive analytics powered by the local SQLite star-schema fact and dimension tables.",
    badge_text="Local SQLite Mirror",
    badge_color="blue",
)

monthly_df = load_monthly_revenue()
if monthly_df.empty:
    st.warning("No analytics data available. Run the ETL pipeline first.")
    st.stop()

months = monthly_df["year_month"].tolist()
selected_range = st.select_slider(
    "Filter month range",
    options=months,
    value=(months[0], months[-1]),
    key="ba_month_range",
)
filtered_monthly = monthly_df[
    (monthly_df["year_month"] >= selected_range[0])
    & (monthly_df["year_month"] <= selected_range[1])
]

r1c1, r1c2 = st.columns([1.4, 1.0])
with r1c1:
    with st.container(border=True):
        st.plotly_chart(
            revenue_trend_chart(filtered_monthly, title="Monthly revenue trend (filtered)"),
            width="stretch",
            alt="Filtered monthly revenue trend chart",
        )
with r1c2:
    with st.container(border=True):
        status_df = load_order_status_distribution()
        st.plotly_chart(
            status_donut_chart(status_df),
            width="stretch",
            alt="Donut chart showing order status distribution",
        )

r2c1, r2c2 = st.columns(2)
with r2c1:
    with st.container(border=True):
        top_prod_df = load_top_products(limit=10).sort_values("revenue", ascending=True)
        st.plotly_chart(
            bar_chart(
                top_prod_df,
                x="revenue",
                y="product_name",
                title="Top 10 products by net revenue",
                orientation="h",
                color=PRIMARY,
                currency=True,
                height=380,
            ),
            width="stretch",
            alt="Horizontal bar chart of top 10 products by revenue",
        )
with r2c2:
    with st.container(border=True):
        cat_df = load_category_revenue().sort_values("revenue", ascending=False)
        st.plotly_chart(
            bar_chart(
                cat_df,
                x="category",
                y="revenue",
                title="Category revenue performance",
                color=SECONDARY,
                currency=True,
                height=380,
            ),
            width="stretch",
            alt="Bar chart of revenue by product category",
        )

r3c1, r3c2 = st.columns(2)
with r3c1:
    with st.container(border=True):
        geo_df = load_geography_revenue()
        country_df = (
            geo_df.groupby("country", as_index=False)["total_revenue"]
            .sum()
            .sort_values("total_revenue", ascending=True)
        )
        st.plotly_chart(
            bar_chart(
                country_df,
                x="total_revenue",
                y="country",
                title="Net revenue by country",
                orientation="h",
                color=PURPLE,
                currency=True,
                height=360,
            ),
            width="stretch",
            alt="Horizontal bar chart of net revenue by country",
        )
with r3c2:
    with st.container(border=True):
        pay_df = load_payment_methods().sort_values("net_revenue", ascending=False)
        st.plotly_chart(
            bar_chart(
                pay_df,
                x="payment_method",
                y="net_revenue",
                title="Revenue by payment method",
                color=ACCENT,
                currency=True,
                height=360,
            ),
            width="stretch",
            alt="Bar chart of revenue by payment method",
        )

with st.container(border=True):
    retention_df = load_customer_retention()
    filtered_ret = retention_df[
        (retention_df["year_month"] >= selected_range[0])
        & (retention_df["year_month"] <= selected_range[1])
    ]
    st.plotly_chart(
        stacked_retention_chart(filtered_ret),
        width="stretch",
        alt="Stacked bar chart of monthly new versus repeat customers",
    )

t1, t2 = st.columns(2)
with t1:
    render_section_header("Top customers by spending")
    st.dataframe(load_top_customers(limit=15), width="stretch", hide_index=True, alt="Top 15 customers table")
with t2:
    render_section_header("Revenue by country and city")
    st.dataframe(geo_df, width="stretch", hide_index=True, alt="Revenue by country and city table")
