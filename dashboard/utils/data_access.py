"""Data access layer for the Streamlit dashboard.

Cleanly separates UI code from local SQLite warehouse / BigQuery / monitoring
file reads. Uses Streamlit caching for read queries and handles missing data
gracefully without ever fabricating fake live metrics.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from config.settings import get_settings
from src.utils.monitoring import load_latest_quality_report, load_pipeline_history
from src.warehouse.bigquery_loader import BigQueryLoader


def get_app_status() -> Dict[str, Any]:
    """Return current runtime configuration and local warehouse availability."""
    settings = get_settings()
    return {
        "project_id": settings.gcp_project_id,
        "dataset": settings.bigquery_dataset,
        "storage_mode": settings.storage_mode,
        "data_mode": settings.data_mode,
        "sandbox_mode": settings.bigquery_sandbox_mode,
        "warehouse_exists": settings.local_warehouse_path.exists(),
        "warehouse_path": str(settings.local_warehouse_path),
    }


def _read_local_query(sql: str) -> pd.DataFrame:
    settings = get_settings()
    if not settings.local_warehouse_path.exists():
        return pd.DataFrame()
    with sqlite3.connect(settings.local_warehouse_path) as conn:
        return pd.read_sql_query(sql, conn)


@st.cache_data(ttl=60)
def load_overview_kpis() -> Dict[str, Any]:
    """Load headline KPI metrics from the warehouse."""
    settings = get_settings()
    if not settings.local_warehouse_path.exists():
        return {}
    orders_kpi = _read_local_query(
        """
        SELECT
            ROUND(COALESCE(SUM(net_revenue), 0), 2) AS total_revenue,
            COUNT(order_id) AS total_orders,
            SUM(is_revenue_order) AS revenue_orders,
            ROUND(COALESCE(AVG(CASE WHEN is_revenue_order = 1 THEN total_amount END), 0), 2) AS avg_order_value
        FROM fact_orders
        """
    )
    cust_kpi = _read_local_query("SELECT COUNT(customer_id) AS total_customers FROM dim_customers")
    prod_kpi = _read_local_query("SELECT COUNT(product_id) AS total_products FROM dim_products")
    return {
        "total_revenue": float(orders_kpi.iloc[0]["total_revenue"]),
        "total_orders": int(orders_kpi.iloc[0]["total_orders"]),
        "revenue_orders": int(orders_kpi.iloc[0]["revenue_orders"] or 0),
        "avg_order_value": float(orders_kpi.iloc[0]["avg_order_value"]),
        "total_customers": int(cust_kpi.iloc[0]["total_customers"]),
        "total_products": int(prod_kpi.iloc[0]["total_products"]),
    }


@st.cache_data(ttl=60)
def load_monthly_revenue() -> pd.DataFrame:
    """Load monthly revenue trend from the star schema."""
    return _read_local_query(
        """
        WITH monthly AS (
            SELECT
                d.year_month,
                COUNT(DISTINCT fo.order_id) AS order_count,
                ROUND(SUM(fo.net_revenue), 2) AS monthly_revenue
            FROM fact_orders fo
            JOIN dim_date d ON fo.order_date_key = d.date_key
            GROUP BY d.year_month
        )
        SELECT
            year_month,
            order_count,
            monthly_revenue,
            LAG(monthly_revenue) OVER (ORDER BY year_month) AS prev_month_revenue
        FROM monthly
        ORDER BY year_month
        """
    )


@st.cache_data(ttl=60)
def load_category_revenue() -> pd.DataFrame:
    """Load revenue breakdown by product category."""
    return _read_local_query(
        """
        SELECT
            p.category,
            COUNT(DISTINCT fi.order_id) AS order_count,
            SUM(fi.quantity) AS units_sold,
            ROUND(SUM(fi.line_total), 2) AS revenue
        FROM fact_order_items fi
        JOIN dim_products p ON fi.product_id = p.product_id
        WHERE fi.is_revenue_item = 1
        GROUP BY p.category
        ORDER BY revenue DESC
        """
    )


@st.cache_data(ttl=60)
def load_top_products(limit: int = 10) -> pd.DataFrame:
    """Load top N products by net revenue."""
    return _read_local_query(
        f"""
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            SUM(fi.quantity) AS units_sold,
            ROUND(SUM(fi.line_total), 2) AS revenue
        FROM fact_order_items fi
        JOIN dim_products p ON fi.product_id = p.product_id
        WHERE fi.is_revenue_item = 1
        GROUP BY p.product_id, p.product_name, p.category
        ORDER BY revenue DESC
        LIMIT {int(limit)}
        """
    )


@st.cache_data(ttl=60)
def load_top_customers(limit: int = 15) -> pd.DataFrame:
    """Load top customers by spending."""
    return _read_local_query(
        f"""
        SELECT
            c.customer_id,
            c.full_name,
            c.country,
            c.city,
            COUNT(fo.order_id) AS orders_placed,
            ROUND(SUM(fo.net_revenue), 2) AS total_spent,
            ROUND(AVG(fo.net_revenue), 2) AS avg_order_spend
        FROM fact_orders fo
        JOIN dim_customers c ON fo.customer_id = c.customer_id
        WHERE fo.is_revenue_order = 1
        GROUP BY c.customer_id, c.full_name, c.country, c.city
        ORDER BY total_spent DESC
        LIMIT {int(limit)}
        """
    )


@st.cache_data(ttl=60)
def load_geography_revenue() -> pd.DataFrame:
    """Load revenue grouped by country and city."""
    return _read_local_query(
        """
        SELECT
            c.country,
            c.city,
            COUNT(DISTINCT fo.customer_id) AS unique_customers,
            COUNT(fo.order_id) AS order_count,
            ROUND(SUM(fo.net_revenue), 2) AS total_revenue
        FROM fact_orders fo
        JOIN dim_customers c ON fo.customer_id = c.customer_id
        WHERE fo.is_revenue_order = 1
        GROUP BY c.country, c.city
        ORDER BY total_revenue DESC
        """
    )


@st.cache_data(ttl=60)
def load_order_status_distribution() -> pd.DataFrame:
    """Load order count and value by order status."""
    return _read_local_query(
        """
        SELECT
            order_status,
            COUNT(order_id) AS order_count,
            ROUND(SUM(total_amount), 2) AS order_value
        FROM fact_orders
        GROUP BY order_status
        ORDER BY order_count DESC
        """
    )


@st.cache_data(ttl=60)
def load_payment_methods() -> pd.DataFrame:
    """Load revenue and order count by payment method."""
    return _read_local_query(
        """
        SELECT
            payment_method,
            COUNT(order_id) AS order_count,
            ROUND(SUM(net_revenue), 2) AS net_revenue
        FROM fact_orders
        GROUP BY payment_method
        ORDER BY net_revenue DESC
        """
    )


@st.cache_data(ttl=60)
def load_customer_retention() -> pd.DataFrame:
    """Load monthly new vs repeat customers."""
    return _read_local_query(
        """
        WITH first_order AS (
            SELECT customer_id, MIN(order_date) AS first_order_date
            FROM fact_orders
            GROUP BY customer_id
        ),
        monthly_activity AS (
            SELECT
                d.year_month,
                fo.customer_id,
                SUBSTR(f.first_order_date, 1, 7) AS first_order_month
            FROM fact_orders fo
            JOIN dim_date d ON fo.order_date_key = d.date_key
            JOIN first_order f ON fo.customer_id = f.customer_id
            GROUP BY d.year_month, fo.customer_id, SUBSTR(f.first_order_date, 1, 7)
        )
        SELECT
            year_month,
            COUNT(DISTINCT CASE WHEN year_month = first_order_month THEN customer_id END) AS new_customers,
            COUNT(DISTINCT CASE WHEN year_month > first_order_month THEN customer_id END) AS repeat_customers
        FROM monthly_activity
        GROUP BY year_month
        ORDER BY year_month
        """
    )


@st.cache_data(ttl=30)
def load_table_preview(table_name: str) -> pd.DataFrame:
    """Load a table from the local warehouse for the Data Explorer page."""
    allowed = {
        "customers": "dim_customers",
        "products": "dim_products",
        "orders": "fact_orders",
        "order_items": "fact_order_items",
    }
    target = allowed.get(table_name)
    if not target:
        return pd.DataFrame()
    df = _read_local_query(f"SELECT * FROM {target}")
    # Mask synthetic emails in UI preview as good security hygiene
    if table_name == "customers" and "email" in df.columns:
        df["email"] = df["email"].apply(
            lambda x: f"***@{x.split('@')[1]}" if isinstance(x, str) and "@" in x else "***"
        )
    return df


@st.cache_data(ttl=30)
def load_rejected_preview(dataset_name: str) -> pd.DataFrame:
    """Load rejected CSV records for a dataset, if present."""
    settings = get_settings()
    path = settings.rejected_dir / f"{dataset_name}_rejected.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def get_pipeline_history_df(limit: int = 50) -> pd.DataFrame:
    """Load actual pipeline execution history as a DataFrame."""
    records: List[Dict[str, Any]] = load_pipeline_history(limit=limit)
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records)


def get_dq_report() -> Dict[str, Any] | None:
    """Load the latest persisted data quality JSON report."""
    return load_latest_quality_report()


def clear_all_caches() -> None:
    """Clear Streamlit data caches after pipeline runs or data regeneration."""
    st.cache_data.clear()


def check_bigquery_status() -> Dict[str, Any]:
    """Perform a lightweight ADC connectivity check against BigQuery."""
    return BigQueryLoader().test_connection()
