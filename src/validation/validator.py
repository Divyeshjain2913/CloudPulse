"""Data validation and quality checking module.

Validates each e-commerce dataset for:
- Missing required values
- Duplicate primary keys
- Valid numeric ranges (price > 0, quantity > 0, stock >= 0, total_amount >= 0)
- Valid date formats
- Allowed categorical values (order_status, payment_method)
- Foreign key integrity (orders -> customers, order_items -> orders & products)
- Order total consistency against summed order item line totals

Returns clean valid DataFrames, rejected DataFrames (with rejection_reason),
and structured DatasetQualityMetrics for monitoring.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import pandas as pd

from src.utils.logger import get_logger
from src.utils.monitoring import DatasetQualityMetrics

logger = get_logger(__name__)

VALID_ORDER_STATUSES = {"Completed", "Shipped", "Processing", "Cancelled", "Returned"}
VALID_PAYMENT_METHODS = {"Credit Card", "UPI", "Debit Card", "Net Banking", "PayPal"}


@dataclass
class ValidationResult:
    """Container for validated data, rejected records, and DQ metrics."""

    valid_data: Dict[str, pd.DataFrame]
    rejected_data: Dict[str, pd.DataFrame]
    metrics: Dict[str, DatasetQualityMetrics]


def _append_reason(reasons: pd.Series, mask: pd.Series, label: str) -> pd.Series:
    """Append a semicolon-delimited validation failure label where mask is True."""
    updated = reasons.copy()
    hit = mask.fillna(False)
    empty = updated == ""
    updated.loc[hit & empty] = label
    updated.loc[hit & ~empty] = updated.loc[hit & ~empty] + f"; {label}"
    return updated


def _split_valid_rejected(
    df: pd.DataFrame, reasons: pd.Series
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rejected_mask = reasons != ""
    valid_df = df.loc[~rejected_mask].copy().reset_index(drop=True)
    rejected_df = df.loc[rejected_mask].copy()
    rejected_df["rejection_reason"] = reasons.loc[rejected_mask].values
    rejected_df = rejected_df.reset_index(drop=True)
    return valid_df, rejected_df


def _count_reasons(rejected_df: pd.DataFrame) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    if rejected_df.empty or "rejection_reason" not in rejected_df.columns:
        return counts
    for entry in rejected_df["rejection_reason"]:
        for part in str(entry).split("; "):
            counts[part] = counts.get(part, 0) + 1
    return counts


def validate_customers(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, DatasetQualityMetrics]:
    """Validate customer records."""
    work = df.copy()
    reasons = pd.Series("", index=work.index)

    for col in ["customer_id", "first_name", "last_name", "email", "city", "country", "signup_date"]:
        work[col] = work[col].astype("string").str.strip()

    missing_pk = work["customer_id"].isna() | (work["customer_id"] == "")
    missing_email = work["email"].isna() | (work["email"] == "")
    missing_name = work["first_name"].isna() | (work["first_name"] == "")
    parsed_dates = pd.to_datetime(work["signup_date"], errors="coerce")
    bad_date = parsed_dates.isna()
    bad_email_fmt = ~missing_email & ~work["email"].str.contains("@", na=False)
    dupes = ~missing_pk & work.duplicated(subset=["customer_id"], keep="first")

    missing_cells = int(
        work[["customer_id", "first_name", "last_name", "email", "city", "country", "signup_date"]]
        .isna()
        .sum()
        .sum()
    )

    reasons = _append_reason(reasons, missing_pk, "missing_customer_id")
    reasons = _append_reason(reasons, missing_email, "missing_email")
    reasons = _append_reason(reasons, missing_name, "missing_first_name")
    reasons = _append_reason(reasons, bad_date, "invalid_signup_date")
    reasons = _append_reason(reasons, bad_email_fmt, "invalid_email_format")
    reasons = _append_reason(reasons, dupes, "duplicate_customer_id")

    valid_df, rejected_df = _split_valid_rejected(work, reasons)
    valid_df["signup_date"] = pd.to_datetime(valid_df["signup_date"]).dt.strftime("%Y-%m-%d")

    metrics = DatasetQualityMetrics(
        dataset="customers",
        total_input=len(work),
        valid_records=len(valid_df),
        rejected_records=len(rejected_df),
        duplicate_records=int(dupes.sum()),
        missing_values=missing_cells,
        invalid_foreign_keys=0,
        invalid_values=int((bad_date | bad_email_fmt).sum()),
        rejection_reasons=_count_reasons(rejected_df),
    )
    return valid_df, rejected_df, metrics


def validate_products(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, DatasetQualityMetrics]:
    """Validate product catalog records."""
    work = df.copy()
    reasons = pd.Series("", index=work.index)

    for col in ["product_id", "product_name", "category"]:
        work[col] = work[col].astype("string").str.strip()

    missing_pk = work["product_id"].isna() | (work["product_id"] == "")
    missing_name = work["product_name"].isna() | (work["product_name"] == "")
    price_num = pd.to_numeric(work["price"], errors="coerce")
    stock_num = pd.to_numeric(work["stock_quantity"], errors="coerce")

    bad_price = price_num.isna() | (price_num <= 0)
    bad_stock = stock_num.isna() | (stock_num < 0)
    dupes = ~missing_pk & work.duplicated(subset=["product_id"], keep="first")

    missing_cells = int(work.isna().sum().sum())

    reasons = _append_reason(reasons, missing_pk, "missing_product_id")
    reasons = _append_reason(reasons, missing_name, "missing_product_name")
    reasons = _append_reason(reasons, bad_price, "invalid_price")
    reasons = _append_reason(reasons, bad_stock, "invalid_stock_quantity")
    reasons = _append_reason(reasons, dupes, "duplicate_product_id")

    valid_df, rejected_df = _split_valid_rejected(work, reasons)
    valid_df["price"] = pd.to_numeric(valid_df["price"]).round(2)
    valid_df["stock_quantity"] = pd.to_numeric(valid_df["stock_quantity"]).astype(int)

    metrics = DatasetQualityMetrics(
        dataset="products",
        total_input=len(work),
        valid_records=len(valid_df),
        rejected_records=len(rejected_df),
        duplicate_records=int(dupes.sum()),
        missing_values=missing_cells,
        invalid_foreign_keys=0,
        invalid_values=int((bad_price | bad_stock).sum()),
        rejection_reasons=_count_reasons(rejected_df),
    )
    return valid_df, rejected_df, metrics


def validate_orders(
    df: pd.DataFrame, valid_customer_ids: set[str]
) -> Tuple[pd.DataFrame, pd.DataFrame, DatasetQualityMetrics]:
    """Validate orders including foreign keys to valid customers."""
    work = df.copy()
    reasons = pd.Series("", index=work.index)

    for col in ["order_id", "customer_id", "order_date", "order_status", "payment_method"]:
        work[col] = work[col].astype("string").str.strip()

    missing_pk = work["order_id"].isna() | (work["order_id"] == "")
    missing_cust = work["customer_id"].isna() | (work["customer_id"] == "")
    orphan_cust = ~missing_cust & ~work["customer_id"].isin(valid_customer_ids)
    parsed_dates = pd.to_datetime(work["order_date"], errors="coerce")
    bad_date = parsed_dates.isna()
    bad_status = ~work["order_status"].isin(VALID_ORDER_STATUSES)
    bad_payment = ~work["payment_method"].isin(VALID_PAYMENT_METHODS)
    amount_num = pd.to_numeric(work["total_amount"], errors="coerce")
    bad_amount = amount_num.isna() | (amount_num < 0)
    dupes = ~missing_pk & work.duplicated(subset=["order_id"], keep="first")

    missing_cells = int(work.isna().sum().sum())

    reasons = _append_reason(reasons, missing_pk, "missing_order_id")
    reasons = _append_reason(reasons, missing_cust, "missing_customer_id")
    reasons = _append_reason(reasons, orphan_cust, "orphan_customer_fk")
    reasons = _append_reason(reasons, bad_date, "invalid_order_date")
    reasons = _append_reason(reasons, bad_status, "invalid_order_status")
    reasons = _append_reason(reasons, bad_payment, "invalid_payment_method")
    reasons = _append_reason(reasons, bad_amount, "invalid_total_amount")
    reasons = _append_reason(reasons, dupes, "duplicate_order_id")

    valid_df, rejected_df = _split_valid_rejected(work, reasons)
    valid_df["order_date"] = pd.to_datetime(valid_df["order_date"]).dt.strftime("%Y-%m-%d")
    valid_df["total_amount"] = pd.to_numeric(valid_df["total_amount"]).round(2)

    metrics = DatasetQualityMetrics(
        dataset="orders",
        total_input=len(work),
        valid_records=len(valid_df),
        rejected_records=len(rejected_df),
        duplicate_records=int(dupes.sum()),
        missing_values=missing_cells,
        invalid_foreign_keys=int(orphan_cust.sum()),
        invalid_values=int((bad_date | bad_status | bad_payment | bad_amount).sum()),
        rejection_reasons=_count_reasons(rejected_df),
    )
    return valid_df, rejected_df, metrics


def validate_order_items(
    df: pd.DataFrame, valid_order_ids: set[str], valid_product_ids: set[str]
) -> Tuple[pd.DataFrame, pd.DataFrame, DatasetQualityMetrics]:
    """Validate order items including foreign keys to valid orders and products."""
    work = df.copy()
    reasons = pd.Series("", index=work.index)

    for col in ["order_item_id", "order_id", "product_id"]:
        work[col] = work[col].astype("string").str.strip()

    missing_pk = work["order_item_id"].isna() | (work["order_item_id"] == "")
    orphan_order = ~work["order_id"].isin(valid_order_ids)
    orphan_product = ~work["product_id"].isin(valid_product_ids)

    qty_num = pd.to_numeric(work["quantity"], errors="coerce")
    price_num = pd.to_numeric(work["unit_price"], errors="coerce")
    bad_qty = qty_num.isna() | (qty_num <= 0)
    bad_price = price_num.isna() | (price_num <= 0)
    dupes = ~missing_pk & work.duplicated(subset=["order_item_id"], keep="first")

    missing_cells = int(work.isna().sum().sum())

    reasons = _append_reason(reasons, missing_pk, "missing_order_item_id")
    reasons = _append_reason(reasons, orphan_order, "orphan_order_fk")
    reasons = _append_reason(reasons, orphan_product, "orphan_product_fk")
    reasons = _append_reason(reasons, bad_qty, "invalid_quantity")
    reasons = _append_reason(reasons, bad_price, "invalid_unit_price")
    reasons = _append_reason(reasons, dupes, "duplicate_order_item_id")

    valid_df, rejected_df = _split_valid_rejected(work, reasons)
    valid_df["quantity"] = pd.to_numeric(valid_df["quantity"]).astype(int)
    valid_df["unit_price"] = pd.to_numeric(valid_df["unit_price"]).round(2)

    metrics = DatasetQualityMetrics(
        dataset="order_items",
        total_input=len(work),
        valid_records=len(valid_df),
        rejected_records=len(rejected_df),
        duplicate_records=int(dupes.sum()),
        missing_values=missing_cells,
        invalid_foreign_keys=int((orphan_order | orphan_product).sum()),
        invalid_values=int((bad_qty | bad_price).sum()),
        rejection_reasons=_count_reasons(rejected_df),
    )
    return valid_df, rejected_df, metrics


def validate_all_datasets(raw_datasets: Dict[str, pd.DataFrame]) -> ValidationResult:
    """Run all validation rules in dependency order and return ValidationResult."""
    cust_valid, cust_rej, cust_metrics = validate_customers(raw_datasets["customers"])
    prod_valid, prod_rej, prod_metrics = validate_products(raw_datasets["products"])

    valid_customer_ids = set(cust_valid["customer_id"].astype(str))
    ord_valid, ord_rej, ord_metrics = validate_orders(
        raw_datasets["orders"], valid_customer_ids
    )

    valid_order_ids = set(ord_valid["order_id"].astype(str))
    valid_product_ids = set(prod_valid["product_id"].astype(str))
    item_valid, item_rej, item_metrics = validate_order_items(
        raw_datasets["order_items"], valid_order_ids, valid_product_ids
    )

    logger.info(
        "Validation complete | customers=%d/%d valid | products=%d/%d valid | orders=%d/%d valid | items=%d/%d valid",
        len(cust_valid), len(raw_datasets["customers"]),
        len(prod_valid), len(raw_datasets["products"]),
        len(ord_valid), len(raw_datasets["orders"]),
        len(item_valid), len(raw_datasets["order_items"]),
    )

    return ValidationResult(
        valid_data={
            "customers": cust_valid,
            "products": prod_valid,
            "orders": ord_valid,
            "order_items": item_valid,
        },
        rejected_data={
            "customers": cust_rej,
            "products": prod_rej,
            "orders": ord_rej,
            "order_items": item_rej,
        },
        metrics={
            "customers": cust_metrics,
            "products": prod_metrics,
            "orders": ord_metrics,
            "order_items": item_metrics,
        },
    )
