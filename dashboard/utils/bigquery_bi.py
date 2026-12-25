"""Read-only BigQuery data-access helpers for the Live Executive BI page.

Queries ONLY the three pre-deployed BI views in ``ecommerce_dw_analytics``
using Application Default Credentials (ADC). Results are cached for 5 minutes
to minimize query scans inside BigQuery Sandbox free tier.
"""

from __future__ import annotations

from typing import Tuple

import pandas as pd
import streamlit as st

from config.settings import get_settings

ANALYTICS_DATASET = "ecommerce_dw_analytics"


def _get_bq_client():
    from google.cloud import bigquery

    settings = get_settings()
    return bigquery.Client(project=settings.gcp_project_id, location=settings.gcp_location)


def get_bq_target_label() -> str:
    settings = get_settings()
    return f"{settings.gcp_project_id}.{ANALYTICS_DATASET}"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_live_bi_views() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fetch the three Looker BI views from BigQuery (read-only).

    Returns:
        Tuple of ``(orders_df, items_df, customers_df)``.
    """
    settings = get_settings()
    prefix = f"`{settings.gcp_project_id}.{ANALYTICS_DATASET}`"
    client = _get_bq_client()

    orders_df = client.query(f"SELECT * FROM {prefix}.vw_looker_orders_bi").to_dataframe()
    items_df = client.query(f"SELECT * FROM {prefix}.vw_looker_sales_items_bi").to_dataframe()
    customers_df = client.query(f"SELECT * FROM {prefix}.vw_looker_customer_summary_bi").to_dataframe()

    # Ensure clean Python/Pandas numeric & datetime types for Plotly and filters
    for col in ("net_revenue", "total_amount"):
        if col in orders_df.columns:
            orders_df[col] = pd.to_numeric(orders_df[col], errors="coerce").fillna(0.0)
    if "order_date" in orders_df.columns:
        orders_df["order_date"] = pd.to_datetime(orders_df["order_date"])

    for col in ("net_item_revenue", "line_total", "unit_price"):
        if col in items_df.columns:
            items_df[col] = pd.to_numeric(items_df[col], errors="coerce").fillna(0.0)
    if "order_date" in items_df.columns:
        items_df["order_date"] = pd.to_datetime(items_df["order_date"])

    for col in ("lifetime_revenue", "avg_order_value"):
        if col in customers_df.columns:
            customers_df[col] = pd.to_numeric(customers_df[col], errors="coerce").fillna(0.0)

    return orders_df, items_df, customers_df


def clear_live_bi_cache() -> None:
    """Clear cached BigQuery BI DataFrames."""
    fetch_live_bi_views.clear()
