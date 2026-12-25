"""Transformation module that builds analytics-ready staging and star-schema tables."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def transform_to_staging(valid_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Standardize column formats and attach ingestion metadata to staging tables."""
    ingested_at = _utc_now_iso()

    customers = valid_data["customers"].copy()
    customers["first_name"] = customers["first_name"].str.strip().str.title()
    customers["last_name"] = customers["last_name"].str.strip().str.title()
    customers["email"] = customers["email"].str.strip().str.lower()
    customers["city"] = customers["city"].str.strip()
    customers["country"] = customers["country"].str.strip()
    customers["ingested_at"] = ingested_at

    products = valid_data["products"].copy()
    products["product_name"] = products["product_name"].str.strip()
    products["category"] = products["category"].str.strip()
    products["price"] = pd.to_numeric(products["price"]).round(2)
    products["stock_quantity"] = pd.to_numeric(products["stock_quantity"]).astype(int)
    products["ingested_at"] = ingested_at

    orders = valid_data["orders"].copy()
    orders["order_status"] = orders["order_status"].str.strip().str.title()
    orders["payment_method"] = orders["payment_method"].str.strip()
    orders["total_amount"] = pd.to_numeric(orders["total_amount"]).round(2)
    orders["ingested_at"] = ingested_at

    order_items = valid_data["order_items"].copy()
    order_items["quantity"] = pd.to_numeric(order_items["quantity"]).astype(int)
    order_items["unit_price"] = pd.to_numeric(order_items["unit_price"]).round(2)
    order_items["line_total"] = (order_items["quantity"] * order_items["unit_price"]).round(2)
    order_items["ingested_at"] = ingested_at

    return {
        "stg_customers": customers,
        "stg_products": products,
        "stg_orders": orders,
        "stg_order_items": order_items,
    }


def build_dim_date(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Create a date dimension spanning the full range of order dates."""
    dates = pd.to_datetime(orders_df["order_date"])
    min_date = dates.min().replace(day=1)
    max_date = dates.max()
    date_range = pd.date_range(start=min_date, end=max_date, freq="D")

    dim_date = pd.DataFrame(
        {
            "date_key": date_range.strftime("%Y%m%d").astype(int),
            "full_date": date_range.strftime("%Y-%m-%d"),
            "year": date_range.year,
            "quarter": date_range.quarter,
            "month": date_range.month,
            "month_name": date_range.strftime("%B"),
            "year_month": date_range.strftime("%Y-%m"),
            "week_of_year": date_range.isocalendar().week.astype(int).values,
            "day_of_month": date_range.day,
            "day_name": date_range.strftime("%A"),
            "is_weekend": (date_range.day_of_week >= 5).astype(int),
        }
    )
    return dim_date


def transform_to_star_schema(
    staging: Dict[str, pd.DataFrame]
) -> Dict[str, pd.DataFrame]:
    """Transform staging tables into star-schema dimensions and facts."""
    stg_customers = staging["stg_customers"]
    stg_products = staging["stg_products"]
    stg_orders = staging["stg_orders"]
    stg_order_items = staging["stg_order_items"]

    # dim_customers
    dim_customers = stg_customers[
        ["customer_id", "first_name", "last_name", "email", "city", "country", "signup_date"]
    ].copy()
    dim_customers["full_name"] = dim_customers["first_name"] + " " + dim_customers["last_name"]
    dim_customers["updated_at"] = _utc_now_iso()

    # dim_products
    dim_products = stg_products[
        ["product_id", "product_name", "category", "price", "stock_quantity"]
    ].copy()
    dim_products["price_tier"] = pd.cut(
        dim_products["price"],
        bins=[0, 50, 150, 300, float("inf")],
        labels=["Budget", "Mid-Range", "Premium", "Luxury"],
    ).astype(str)
    dim_products["updated_at"] = _utc_now_iso()

    # dim_date
    dim_date = build_dim_date(stg_orders)

    # Recompute item totals per order for reconciliation check
    order_agg = (
        stg_order_items.groupby("order_id", as_index=False)
        .agg(
            item_count=("order_item_id", "count"),
            total_quantity=("quantity", "sum"),
            items_calculated_total=("line_total", "sum"),
        )
    )
    order_agg["items_calculated_total"] = order_agg["items_calculated_total"].round(2)

    # fact_orders
    fact_orders = stg_orders.merge(order_agg, on="order_id", how="left")
    fact_orders["item_count"] = fact_orders["item_count"].fillna(0).astype(int)
    fact_orders["total_quantity"] = fact_orders["total_quantity"].fillna(0).astype(int)
    fact_orders["items_calculated_total"] = fact_orders["items_calculated_total"].fillna(
        fact_orders["total_amount"]
    ).round(2)
    fact_orders["order_date_key"] = (
        pd.to_datetime(fact_orders["order_date"]).dt.strftime("%Y%m%d").astype(int)
    )
    fact_orders["is_revenue_order"] = (
        fact_orders["order_status"].isin(["Completed", "Shipped", "Processing"])
    ).astype(int)
    fact_orders["net_revenue"] = (
        fact_orders["total_amount"] * fact_orders["is_revenue_order"]
    ).round(2)
    fact_orders = fact_orders[
        [
            "order_id",
            "customer_id",
            "order_date",
            "order_date_key",
            "order_status",
            "payment_method",
            "item_count",
            "total_quantity",
            "total_amount",
            "items_calculated_total",
            "is_revenue_order",
            "net_revenue",
            "ingested_at",
        ]
    ]

    # fact_order_items
    order_lookup = stg_orders[["order_id", "customer_id", "order_date", "order_status"]]
    fact_order_items = stg_order_items.merge(order_lookup, on="order_id", how="inner")
    fact_order_items["order_date_key"] = (
        pd.to_datetime(fact_order_items["order_date"]).dt.strftime("%Y%m%d").astype(int)
    )
    fact_order_items["is_revenue_item"] = (
        fact_order_items["order_status"].isin(["Completed", "Shipped", "Processing"])
    ).astype(int)
    fact_order_items = fact_order_items[
        [
            "order_item_id",
            "order_id",
            "customer_id",
            "product_id",
            "order_date",
            "order_date_key",
            "order_status",
            "quantity",
            "unit_price",
            "line_total",
            "is_revenue_item",
            "ingested_at",
        ]
    ]

    logger.info(
        "Built star schema | dim_customers=%d | dim_products=%d | dim_date=%d | fact_orders=%d | fact_order_items=%d",
        len(dim_customers), len(dim_products), len(dim_date), len(fact_orders), len(fact_order_items),
    )

    return {
        "dim_customers": dim_customers,
        "dim_products": dim_products,
        "dim_date": dim_date,
        "fact_orders": fact_orders,
        "fact_order_items": fact_order_items,
    }
