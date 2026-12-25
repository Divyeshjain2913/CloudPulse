"""Page 4: Data Explorer — search, filter, and paginate warehouse tables."""

from __future__ import annotations

import math

import streamlit as st

from dashboard.components.ui import render_page_header
from dashboard.utils.data_access import load_table_preview

render_page_header(
    title="Data explorer",
    subtitle="Preview curated star-schema tables from the local SQLite warehouse. Customer emails are masked for privacy.",
    badge_text="Local SQLite Mirror",
    badge_color="blue",
)

selected = st.segmented_control(
    "Select dataset",
    options=["customers", "products", "orders", "order_items"],
    default="orders",
    key="explorer_dataset",
)

df = load_table_preview(selected)
if df.empty:
    st.warning("No data available for this table yet. Run the ETL pipeline first.")
    st.stop()

ctrl1, ctrl2, ctrl3 = st.columns([2, 1.2, 0.8])
with ctrl1:
    search = st.text_input("Search across columns", placeholder="Type ID, city, category, or product...", key="explorer_search")
with ctrl2:
    if selected == "orders":
        filter_vals = ["All"] + sorted(df["order_status"].dropna().unique().tolist())
        chosen = st.selectbox("Filter by status", filter_vals, key="explorer_status_filter")
        if chosen != "All":
            df = df[df["order_status"] == chosen]
    elif selected == "products":
        filter_vals = ["All"] + sorted(df["category"].dropna().unique().tolist())
        chosen = st.selectbox("Filter by category", filter_vals, key="explorer_cat_filter")
        if chosen != "All":
            df = df[df["category"] == chosen]
    elif selected == "customers":
        filter_vals = ["All"] + sorted(df["country"].dropna().unique().tolist())
        chosen = st.selectbox("Filter by country", filter_vals, key="explorer_country_filter")
        if chosen != "All":
            df = df[df["country"] == chosen]
    else:
        st.text_input("Filter", value="All order items", disabled=True, key="explorer_items_info")

with ctrl3:
    page_size = st.selectbox("Rows per page", [25, 50, 100, 250], index=0, key="explorer_page_size")

if search:
    mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
    df = df[mask]

total_rows = len(df)
total_pages = max(1, math.ceil(total_rows / page_size))

p1, p2 = st.columns([1, 3], vertical_alignment="bottom")
with p1:
    page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="explorer_page_num")
with p2:
    st.caption(f"Showing page {page_num} of {total_pages} — **{total_rows:,}** matching records.")

start = (page_num - 1) * page_size
end = start + page_size
with st.container(border=True):
    st.dataframe(
        df.iloc[start:end],
        width="stretch",
        hide_index=True,
        alt=f"Paginated preview of the {selected} warehouse table",
    )
