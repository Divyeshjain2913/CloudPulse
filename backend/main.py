"""FastAPI REST API for the CloudDW React SaaS Platform.

Reuses all existing Python modules (`config/settings.py`, `src/`, local SQLite
warehouse, and live BigQuery Sandbox views) without modifying any backend logic
or exposing credentials/tokens to the browser.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config.settings import get_settings
from src.ingestion.extractor import extract_all_datasets
from src.pipeline import run_etl_pipeline
from src.utils.data_generator import generate_all_datasets
from src.utils.monitoring import load_latest_quality_report, load_pipeline_history
from src.validation.validator import validate_all_datasets
from src.warehouse.bigquery_loader import BigQueryLoader

ANALYTICS_DATASET = "ecommerce_dw_analytics"
BQ_CACHE_TTL_SECONDS = 300

_bq_cache: Dict[str, Any] = {
    "fetched_at": 0.0,
    "orders": None,
    "items": None,
    "customers": None,
}

app = FastAPI(
    title="CloudDW Analytics API",
    version="1.0.0",
    description="Read/write REST API powering the Cloud Data Warehouse React SaaS frontend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _read_sqlite(sql: str) -> pd.DataFrame:
    settings = get_settings()
    if not settings.local_warehouse_path.exists():
        return pd.DataFrame()
    with sqlite3.connect(settings.local_warehouse_path) as conn:
        return pd.read_sql_query(sql, conn)


def _fetch_bq_views(force_refresh: bool = False) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    now = time.time()
    if (
        not force_refresh
        and _bq_cache["orders"] is not None
        and (now - _bq_cache["fetched_at"]) < BQ_CACHE_TTL_SECONDS
    ):
        return _bq_cache["orders"], _bq_cache["items"], _bq_cache["customers"]

    from google.cloud import bigquery

    settings = get_settings()
    client = bigquery.Client(project=settings.gcp_project_id, location=settings.gcp_location)
    prefix = f"`{settings.gcp_project_id}.{ANALYTICS_DATASET}`"

    orders_df = client.query(f"SELECT * FROM {prefix}.vw_looker_orders_bi").to_dataframe()
    items_df = client.query(f"SELECT * FROM {prefix}.vw_looker_sales_items_bi").to_dataframe()
    customers_df = client.query(f"SELECT * FROM {prefix}.vw_looker_customer_summary_bi").to_dataframe()

    for col in ("net_revenue", "total_amount"):
        if col in orders_df.columns:
            orders_df[col] = pd.to_numeric(orders_df[col], errors="coerce").fillna(0.0)
    orders_df["order_date"] = pd.to_datetime(orders_df["order_date"]).dt.strftime("%Y-%m-%d")

    for col in ("net_item_revenue", "line_total", "unit_price"):
        if col in items_df.columns:
            items_df[col] = pd.to_numeric(items_df[col], errors="coerce").fillna(0.0)
    items_df["order_date"] = pd.to_datetime(items_df["order_date"]).dt.strftime("%Y-%m-%d")

    for col in ("lifetime_revenue", "avg_order_value"):
        if col in customers_df.columns:
            customers_df[col] = pd.to_numeric(customers_df[col], errors="coerce").fillna(0.0)

    _bq_cache["fetched_at"] = now
    _bq_cache["orders"] = orders_df
    _bq_cache["items"] = items_df
    _bq_cache["customers"] = customers_df
    return orders_df, items_df, customers_df


@app.get("/api/health")
def health() -> Dict[str, Any]:
    settings = get_settings()
    return {
        "status": "ok",
        "project_id": settings.gcp_project_id,
        "location": settings.gcp_location,
        "bigquery_dataset": settings.bigquery_dataset,
        "analytics_dataset": ANALYTICS_DATASET,
        "data_mode": settings.data_mode,
        "storage_mode": settings.storage_mode,
        "sandbox_mode": settings.bigquery_sandbox_mode,
        "warehouse_exists": settings.local_warehouse_path.exists(),
    }


@app.get("/api/overview")
def get_overview() -> Dict[str, Any]:
    settings = get_settings()
    if not settings.local_warehouse_path.exists():
        return {"has_data": False, "kpis": None, "monthly": [], "categories": [], "recent_runs": []}

    ord_kpi = _read_sqlite(
        """
        SELECT
            ROUND(COALESCE(SUM(net_revenue), 0), 2) AS total_revenue,
            COUNT(order_id) AS total_orders,
            SUM(is_revenue_order) AS revenue_orders,
            ROUND(COALESCE(AVG(CASE WHEN is_revenue_order = 1 THEN total_amount END), 0), 2) AS avg_order_value
        FROM fact_orders
        """
    )
    total_customers = int(_read_sqlite("SELECT COUNT(customer_id) AS c FROM dim_customers").iloc[0]["c"])
    total_products = int(_read_sqlite("SELECT COUNT(product_id) AS c FROM dim_products").iloc[0]["c"])
    history = load_pipeline_history(limit=5)
    latest_status = str(history[0]["status"]) if history else "NO RUNS"

    monthly_df = _read_sqlite(
        """
        SELECT
            d.year_month,
            COUNT(DISTINCT fo.order_id) AS orders,
            ROUND(SUM(fo.net_revenue), 2) AS revenue
        FROM fact_orders fo
        JOIN dim_date d ON fo.order_date_key = d.date_key
        GROUP BY d.year_month
        ORDER BY d.year_month
        """
    )
    categories_df = _read_sqlite(
        """
        SELECT
            p.category,
            SUM(fi.quantity) AS units_sold,
            ROUND(SUM(fi.line_total), 2) AS revenue
        FROM fact_order_items fi
        JOIN dim_products p ON fi.product_id = p.product_id
        WHERE fi.is_revenue_item = 1
        GROUP BY p.category
        ORDER BY revenue DESC
        """
    )

    return {
        "has_data": True,
        "source": "local_sqlite",
        "kpis": {
            "total_revenue": float(ord_kpi.iloc[0]["total_revenue"]),
            "total_orders": int(ord_kpi.iloc[0]["total_orders"]),
            "revenue_orders": int(ord_kpi.iloc[0]["revenue_orders"] or 0),
            "avg_order_value": float(ord_kpi.iloc[0]["avg_order_value"]),
            "total_customers": total_customers,
            "total_products": total_products,
            "latest_pipeline_status": latest_status,
        },
        "monthly": monthly_df.to_dict(orient="records"),
        "categories": categories_df.to_dict(orient="records"),
        "recent_runs": history,
    }


@app.get("/api/executive-bi")
def get_executive_bi(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    countries: Optional[List[str]] = Query(default=None),
    statuses: Optional[List[str]] = Query(default=None),
    categories: Optional[List[str]] = Query(default=None),
    refresh: bool = Query(default=False),
) -> Dict[str, Any]:
    try:
        orders_df, items_df, customers_df = _fetch_bq_views(force_refresh=refresh)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"BigQuery error: {exc}") from exc

    all_countries = sorted(orders_df["country"].dropna().unique().tolist())
    all_statuses = sorted(orders_df["order_status"].dropna().unique().tolist())
    all_categories = sorted(items_df["category"].dropna().unique().tolist())
    min_date = str(orders_df["order_date"].min())
    max_date = str(orders_df["order_date"].max())

    f_orders = orders_df.copy()
    f_items = items_df.copy()
    f_customers = customers_df.copy()

    if start_date:
        f_orders = f_orders[f_orders["order_date"] >= start_date]
        f_items = f_items[f_items["order_date"] >= start_date]
    if end_date:
        f_orders = f_orders[f_orders["order_date"] <= end_date]
        f_items = f_items[f_items["order_date"] <= end_date]
    if countries:
        f_orders = f_orders[f_orders["country"].isin(countries)]
        f_items = f_items[f_items["country"].isin(countries)]
        f_customers = f_customers[f_customers["country"].isin(countries)]
    if statuses:
        f_orders = f_orders[f_orders["order_status"].isin(statuses)]
        f_items = f_items[f_items["order_status"].isin(statuses)]
    if categories:
        f_items = f_items[f_items["category"].isin(categories)]

    total_revenue = round(float(f_orders["net_revenue"].sum()), 2)
    total_orders = int(f_orders["order_id"].nunique())
    revenue_orders = int(f_orders.loc[f_orders["is_revenue_order"] == 1, "order_id"].nunique())
    avg_order_value = round(total_revenue / revenue_orders, 2) if revenue_orders > 0 else 0.0
    total_customers = int(f_customers["customer_id"].nunique())

    monthly = (
        f_orders.groupby("year_month", as_index=False)
        .agg(revenue=("net_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("year_month")
    )
    monthly["revenue"] = monthly["revenue"].round(2)

    by_status = (
        f_orders.groupby("order_status", as_index=False)
        .agg(orders=("order_id", "nunique"))
        .sort_values("orders", ascending=False)
    )

    by_category = (
        f_items.groupby("category", as_index=False)
        .agg(revenue=("net_item_revenue", "sum"), units=("quantity", "sum"))
        .sort_values("revenue", ascending=False)
    )
    by_category["revenue"] = by_category["revenue"].round(2)

    top_products = (
        f_items.groupby("product_name", as_index=False)
        .agg(revenue=("net_item_revenue", "sum"), units=("quantity", "sum"))
        .sort_values("revenue", ascending=False)
        .head(10)
    )
    top_products["revenue"] = top_products["revenue"].round(2)

    by_country = (
        f_orders.groupby("country", as_index=False)
        .agg(revenue=("net_revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    by_country["revenue"] = by_country["revenue"].round(2)

    segments = (
        f_customers.groupby("customer_segment", as_index=False)
        .agg(customers=("customer_id", "nunique"))
    )

    top_customers = (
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

    settings = get_settings()
    return {
        "source": f"{settings.gcp_project_id}.{ANALYTICS_DATASET}",
        "location": settings.gcp_location,
        "sandbox_mode": settings.bigquery_sandbox_mode,
        "cached_at": _bq_cache["fetched_at"],
        "filters": {
            "min_date": min_date,
            "max_date": max_date,
            "countries": all_countries,
            "statuses": all_statuses,
            "categories": all_categories,
        },
        "kpis": {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "revenue_orders": revenue_orders,
            "avg_order_value": avg_order_value,
            "total_customers": total_customers,
        },
        "monthly": monthly.to_dict(orient="records"),
        "by_status": by_status.to_dict(orient="records"),
        "by_category": by_category.to_dict(orient="records"),
        "top_products": top_products.to_dict(orient="records"),
        "by_country": by_country.to_dict(orient="records"),
        "segments": segments.to_dict(orient="records"),
        "top_customers": top_customers.to_dict(orient="records"),
    }


@app.get("/api/business-analytics")
def get_business_analytics() -> Dict[str, Any]:
    monthly = _read_sqlite(
        """
        SELECT d.year_month, COUNT(DISTINCT fo.order_id) AS orders, ROUND(SUM(fo.net_revenue), 2) AS revenue
        FROM fact_orders fo JOIN dim_date d ON fo.order_date_key = d.date_key
        GROUP BY d.year_month ORDER BY d.year_month
        """
    )
    status_dist = _read_sqlite(
        """
        SELECT order_status, COUNT(order_id) AS orders, ROUND(SUM(total_amount), 2) AS order_value
        FROM fact_orders GROUP BY order_status ORDER BY orders DESC
        """
    )
    top_products = _read_sqlite(
        """
        SELECT p.product_name, p.category, SUM(fi.quantity) AS units, ROUND(SUM(fi.line_total), 2) AS revenue
        FROM fact_order_items fi JOIN dim_products p ON fi.product_id = p.product_id
        WHERE fi.is_revenue_item = 1
        GROUP BY p.product_name, p.category ORDER BY revenue DESC LIMIT 10
        """
    )
    categories = _read_sqlite(
        """
        SELECT p.category, SUM(fi.quantity) AS units, ROUND(SUM(fi.line_total), 2) AS revenue
        FROM fact_order_items fi JOIN dim_products p ON fi.product_id = p.product_id
        WHERE fi.is_revenue_item = 1
        GROUP BY p.category ORDER BY revenue DESC
        """
    )
    geography = _read_sqlite(
        """
        SELECT c.country, c.city, COUNT(DISTINCT fo.customer_id) AS customers,
               COUNT(fo.order_id) AS orders, ROUND(SUM(fo.net_revenue), 2) AS revenue
        FROM fact_orders fo JOIN dim_customers c ON fo.customer_id = c.customer_id
        WHERE fo.is_revenue_order = 1
        GROUP BY c.country, c.city ORDER BY revenue DESC
        """
    )
    payments = _read_sqlite(
        """
        SELECT payment_method, COUNT(order_id) AS orders, ROUND(SUM(net_revenue), 2) AS revenue
        FROM fact_orders GROUP BY payment_method ORDER BY revenue DESC
        """
    )
    retention = _read_sqlite(
        """
        WITH first_order AS (
            SELECT customer_id, MIN(order_date) AS first_order_date FROM fact_orders GROUP BY customer_id
        ),
        monthly_activity AS (
            SELECT d.year_month, fo.customer_id, SUBSTR(f.first_order_date, 1, 7) AS first_order_month
            FROM fact_orders fo
            JOIN dim_date d ON fo.order_date_key = d.date_key
            JOIN first_order f ON fo.customer_id = f.customer_id
            GROUP BY d.year_month, fo.customer_id, SUBSTR(f.first_order_date, 1, 7)
        )
        SELECT
            year_month,
            COUNT(DISTINCT CASE WHEN year_month = first_order_month THEN customer_id END) AS new_customers,
            COUNT(DISTINCT CASE WHEN year_month > first_order_month THEN customer_id END) AS repeat_customers
        FROM monthly_activity GROUP BY year_month ORDER BY year_month
        """
    )
    top_customers = _read_sqlite(
        """
        SELECT c.customer_id, c.full_name, c.country, c.city,
               COUNT(fo.order_id) AS orders, ROUND(SUM(fo.net_revenue), 2) AS total_spent,
               ROUND(AVG(fo.net_revenue), 2) AS avg_order_spend
        FROM fact_orders fo JOIN dim_customers c ON fo.customer_id = c.customer_id
        WHERE fo.is_revenue_order = 1
        GROUP BY c.customer_id, c.full_name, c.country, c.city
        ORDER BY total_spent DESC LIMIT 15
        """
    )
    return {
        "source": "local_sqlite",
        "monthly": monthly.to_dict(orient="records"),
        "status_dist": status_dist.to_dict(orient="records"),
        "top_products": top_products.to_dict(orient="records"),
        "categories": categories.to_dict(orient="records"),
        "geography": geography.to_dict(orient="records"),
        "payments": payments.to_dict(orient="records"),
        "retention": retention.to_dict(orient="records"),
        "top_customers": top_customers.to_dict(orient="records"),
    }


@app.get("/api/data-quality")
def get_data_quality() -> Dict[str, Any]:
    report = load_latest_quality_report()
    if not report:
        return {"has_report": False}
    settings = get_settings()
    rejected: Dict[str, List[Dict[str, Any]]] = {}
    for ds in ("customers", "products", "orders", "order_items"):
        p = settings.rejected_dir / f"{ds}_rejected.csv"
        if p.exists():
            rejected[ds] = pd.read_csv(p).fillna("").to_dict(orient="records")
        else:
            rejected[ds] = []
    return {"has_report": True, "report": report, "rejected": rejected}


@app.get("/api/etl-history")
def get_etl_history(limit: int = Query(default=50, ge=1, le=200)) -> Dict[str, Any]:
    records = load_pipeline_history(limit=limit)
    success = sum(1 for r in records if r.get("status") == "SUCCESS")
    return {"total_runs": len(records), "successful_runs": success, "runs": records}


@app.get("/api/explorer/{dataset}")
def explore_dataset(
    dataset: str,
    search: str = Query(default=""),
    filter_value: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=10, le=250),
) -> Dict[str, Any]:
    allowed = {
        "customers": ("dim_customers", "country"),
        "products": ("dim_products", "category"),
        "orders": ("fact_orders", "order_status"),
        "order_items": ("fact_order_items", None),
    }
    if dataset not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid dataset: {dataset}")

    table_name, filter_col = allowed[dataset]
    df = _read_sqlite(f"SELECT * FROM {table_name}")
    if df.empty:
        return {"columns": [], "rows": [], "total": 0, "filter_col": filter_col, "filter_options": []}

    if dataset == "customers" and "email" in df.columns:
        df["email"] = df["email"].apply(
            lambda x: f"***@{x.split('@')[1]}" if isinstance(x, str) and "@" in x else "***"
        )

    filter_options = (
        sorted(df[filter_col].dropna().astype(str).unique().tolist()) if filter_col else []
    )
    if filter_col and filter_value and filter_value != "All":
        df = df[df[filter_col].astype(str) == filter_value]
    if search:
        mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
        df = df[mask]

    total = len(df)
    start = (page - 1) * page_size
    page_df = df.iloc[start : start + page_size].fillna("")
    return {
        "columns": list(page_df.columns),
        "rows": page_df.to_dict(orient="records"),
        "total": total,
        "page": page,
        "page_size": page_size,
        "filter_col": filter_col,
        "filter_options": filter_options,
    }


class GenerateDataRequest(BaseModel):
    customers: int = Field(default=500, ge=50, le=5000)
    products: int = Field(default=120, ge=20, le=500)
    orders: int = Field(default=2500, ge=100, le=20000)
    seed: int = Field(default=42, ge=1, le=99999)
    error_rate: float = Field(default=0.03, ge=0.0, le=0.10)


@app.post("/api/controls/generate")
def api_generate_data(req: GenerateDataRequest) -> Dict[str, Any]:
    summary = generate_all_datasets(
        n_customers=req.customers,
        n_products=req.products,
        n_orders=req.orders,
        seed=req.seed,
        error_rate=req.error_rate,
    )
    return {
        "status": "ok",
        "customers": summary.customers,
        "products": summary.products,
        "orders": summary.orders,
        "order_items": summary.order_items,
        "injected_issues": summary.injected_issues,
    }


@app.post("/api/controls/validate")
def api_validate_only() -> Dict[str, Any]:
    try:
        raw = extract_all_datasets()
        res = validate_all_datasets(raw)
        return {
            "status": "ok",
            "datasets": [
                {
                    "dataset": name,
                    "total_input": m.total_input,
                    "valid_records": m.valid_records,
                    "rejected_records": m.rejected_records,
                    "duplicate_records": m.duplicate_records,
                    "missing_values": m.missing_values,
                    "invalid_foreign_keys": m.invalid_foreign_keys,
                }
                for name, m in res.metrics.items()
            ],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/controls/run-etl")
def api_run_local_etl() -> Dict[str, Any]:
    try:
        rec = run_etl_pipeline(storage_mode="local", data_mode="local")
        return {"status": rec.status, "run": rec.to_dict()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/controls/test-bigquery")
def api_test_bigquery() -> Dict[str, Any]:
    return BigQueryLoader().test_connection()


@app.post("/api/controls/refresh-cache")
def api_refresh_cache() -> Dict[str, Any]:
    _bq_cache["fetched_at"] = 0.0
    _bq_cache["orders"] = None
    _bq_cache["items"] = None
    _bq_cache["customers"] = None
    return {"status": "ok", "message": "Backend BigQuery cache cleared."}
