"""Synthetic e-commerce dataset generator.

Generates realistic, reproducible CSV datasets for:
- customers.csv
- products.csv
- orders.csv
- order_items.csv

No real personal data is used. A controlled percentage of invalid records
(duplicates, missing values, negative prices/quantities, orphan foreign keys,
mismatched order totals) can be injected to demonstrate data validation and
rejected-record handling.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from config.settings import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

FIRST_NAMES = [
    "Aarav", "Vivaan", "Diya", "Ananya", "Rohan", "Priya", "Kabir", "Meera",
    "Arjun", "Isha", "Nikhil", "Sneha", "Liam", "Emma", "Noah", "Olivia",
    "Ethan", "Sophia", "Lucas", "Mia", "Mateo", "Camila", "Kenji", "Hana",
    "Zara", "Omar", "Elena", "Max", "Chloe", "Daniel", "Nadia", "Samuel",
]

LAST_NAMES = [
    "Sharma", "Patel", "Verma", "Nair", "Mehta", "Gupta", "Reddy", "Iyer",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Wilson", "Anderson", "Taylor", "Thomas", "Tanaka", "Sato",
    "Kim", "Lee", "Singh", "Kaur", "Das", "Bose", "Martin", "Clark",
]

LOCATIONS = [
    ("India", "Mumbai"), ("India", "Bengaluru"), ("India", "Delhi"), ("India", "Pune"),
    ("India", "Hyderabad"), ("United States", "New York"), ("United States", "San Francisco"),
    ("United States", "Chicago"), ("United States", "Austin"), ("United Kingdom", "London"),
    ("United Kingdom", "Manchester"), ("Germany", "Berlin"), ("Germany", "Munich"),
    ("Canada", "Toronto"), ("Canada", "Vancouver"), ("Australia", "Sydney"),
    ("Australia", "Melbourne"), ("Singapore", "Singapore"), ("Japan", "Tokyo"),
    ("UAE", "Dubai"),
]

CATEGORY_PRODUCTS: Dict[str, list[tuple[str, float, float]]] = {
    "Electronics": [
        ("Wireless Noise-Canceling Headphones", 89.0, 299.0),
        ("USB-C Docking Station", 49.0, 179.0),
        ("Mechanical Keyboard", 59.0, 189.0),
        ("27-inch 4K Monitor", 249.0, 549.0),
        ("Portable SSD 1TB", 79.0, 149.0),
        ("Smart Fitness Watch", 129.0, 349.0),
        ("Bluetooth Speaker", 35.0, 129.0),
        ("Webcam 1080p Pro", 45.0, 119.0),
    ],
    "Home & Kitchen": [
        ("Espresso Coffee Maker", 119.0, 399.0),
        ("Air Fryer 5L", 69.0, 159.0),
        ("Stainless Steel Kettle", 29.0, 79.0),
        ("Cast Iron Skillet", 35.0, 95.0),
        ("LED Desk Lamp", 25.0, 69.0),
        ("Ceramic Dinnerware Set", 55.0, 149.0),
        ("Smart Air Purifier", 129.0, 289.0),
    ],
    "Apparel": [
        ("Cotton Crewneck T-Shirt", 18.0, 39.0),
        ("Slim Fit Chinos", 42.0, 89.0),
        ("Lightweight Windbreaker", 59.0, 129.0),
        ("Merino Wool Sweater", 65.0, 145.0),
        ("Running Sneakers", 69.0, 159.0),
        ("Canvas Everyday Tote", 24.0, 59.0),
    ],
    "Books & Learning": [
        ("Designing Data-Intensive Applications", 32.0, 52.0),
        ("Fundamentals of Data Engineering", 35.0, 58.0),
        ("SQL Performance Explained", 28.0, 48.0),
        ("Python for Data Analysis", 30.0, 54.0),
        ("Cloud Architecture Handbook", 29.0, 59.0),
    ],
    "Sports & Outdoors": [
        ("Yoga Mat Non-Slip", 22.0, 55.0),
        ("Adjustable Dumbbell Set", 89.0, 249.0),
        ("Insulated Water Bottle", 18.0, 42.0),
        ("Camping Daypack 30L", 49.0, 129.0),
        ("Resistance Bands Kit", 15.0, 39.0),
    ],
    "Beauty & Personal Care": [
        ("Hydrating Facial Serum", 22.0, 64.0),
        ("Electric Toothbrush", 39.0, 119.0),
        ("Aromatherapy Diffuser", 24.0, 58.0),
        ("Mineral Sunscreen SPF 50", 16.0, 38.0),
        ("Hair Dryer Ionic Pro", 49.0, 149.0),
    ],
}

ORDER_STATUSES = ["Completed", "Shipped", "Processing", "Cancelled", "Returned"]
ORDER_STATUS_WEIGHTS = [0.68, 0.14, 0.08, 0.06, 0.04]

PAYMENT_METHODS = ["Credit Card", "UPI", "Debit Card", "Net Banking", "PayPal"]
PAYMENT_METHOD_WEIGHTS = [0.36, 0.25, 0.18, 0.11, 0.10]


@dataclass
class GenerationSummary:
    """Counts of generated synthetic records per dataset."""

    customers: int
    products: int
    orders: int
    order_items: int
    injected_issues: int
    output_dir: str
    files: Dict[str, str]


def generate_customers(
    rng: np.random.Generator, n_customers: int, start_date: datetime, end_date: datetime
) -> pd.DataFrame:
    """Generate synthetic customer records."""
    span_days = max((end_date - start_date).days, 1)
    rows = []
    for idx in range(1, n_customers + 1):
        first = str(rng.choice(FIRST_NAMES))
        last = str(rng.choice(LAST_NAMES))
        country, city = LOCATIONS[int(rng.integers(0, len(LOCATIONS)))]
        signup = start_date + timedelta(days=int(rng.integers(0, span_days)))
        email = f"{first.lower()}.{last.lower()}.{idx}@example-shop.test"
        rows.append(
            {
                "customer_id": f"CUST-{idx:05d}",
                "first_name": first,
                "last_name": last,
                "email": email,
                "city": city,
                "country": country,
                "signup_date": signup.strftime("%Y-%m-%d"),
            }
        )
    return pd.DataFrame(rows)


def generate_products(rng: np.random.Generator, n_products: int) -> pd.DataFrame:
    """Generate synthetic product catalog records."""
    templates = [
        (cat, name, low, high)
        for cat, items in CATEGORY_PRODUCTS.items()
        for name, low, high in items
    ]
    rows = []
    for idx in range(1, n_products + 1):
        cat, base_name, low, high = templates[(idx - 1) % len(templates)]
        variant_num = (idx - 1) // len(templates) + 1
        name = base_name if variant_num == 1 else f"{base_name} v{variant_num}"
        price = round(float(rng.uniform(low, high)), 2)
        stock = int(rng.integers(10, 450))
        rows.append(
            {
                "product_id": f"PROD-{idx:04d}",
                "product_name": name,
                "category": cat,
                "price": price,
                "stock_quantity": stock,
            }
        )
    return pd.DataFrame(rows)


def generate_orders_and_items(
    rng: np.random.Generator,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    n_orders: int,
    start_date: datetime,
    end_date: datetime,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate orders and matching order_items with consistent totals."""
    customer_ids = customers_df["customer_id"].tolist()
    signup_map = dict(
        zip(
            customers_df["customer_id"],
            pd.to_datetime(customers_df["signup_date"]).dt.to_pydatetime(),
        )
    )
    product_ids = products_df["product_id"].tolist()
    product_prices = dict(zip(products_df["product_id"], products_df["price"]))

    # Bias orders slightly toward recent months for realistic trend charts
    order_rows = []
    item_rows = []
    item_counter = 1

    # Give ~25% of customers higher repeat propensity
    customer_weights = np.ones(len(customer_ids), dtype=float)
    vip_count = max(1, len(customer_ids) // 4)
    vip_indices = rng.choice(len(customer_ids), size=vip_count, replace=False)
    customer_weights[vip_indices] = 3.0
    customer_weights /= customer_weights.sum()

    for order_idx in range(1, n_orders + 1):
        order_id = f"ORD-{order_idx:06d}"
        customer_id = str(rng.choice(customer_ids, p=customer_weights))
        cust_signup = signup_map[customer_id]
        min_order_date = max(start_date, cust_signup)
        available_days = max((end_date - min_order_date).days, 1)
        # Skew slightly toward later dates via square root of uniform random
        offset_days = int(available_days * (float(rng.random()) ** 0.85))
        order_date = min(min_order_date + timedelta(days=offset_days), end_date)

        n_items = int(rng.choice([1, 2, 3, 4], p=[0.42, 0.32, 0.18, 0.08]))
        chosen_products = rng.choice(
            product_ids, size=min(n_items, len(product_ids)), replace=False
        )

        total_amount = 0.0
        for pid in chosen_products:
            qty = int(rng.choice([1, 2, 3, 4, 5], p=[0.52, 0.24, 0.12, 0.08, 0.04]))
            unit_price = round(float(product_prices[str(pid)]), 2)
            total_amount += qty * unit_price
            item_rows.append(
                {
                    "order_item_id": f"ITEM-{item_counter:07d}",
                    "order_id": order_id,
                    "product_id": str(pid),
                    "quantity": qty,
                    "unit_price": unit_price,
                }
            )
            item_counter += 1

        order_status = str(rng.choice(ORDER_STATUSES, p=ORDER_STATUS_WEIGHTS))
        payment_method = str(rng.choice(PAYMENT_METHODS, p=PAYMENT_METHOD_WEIGHTS))

        order_rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_date": order_date.strftime("%Y-%m-%d"),
                "order_status": order_status,
                "payment_method": payment_method,
                "total_amount": round(total_amount, 2),
            }
        )

    return pd.DataFrame(order_rows), pd.DataFrame(item_rows)


def inject_controlled_anomalies(
    rng: np.random.Generator,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    order_items_df: pd.DataFrame,
    error_rate: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    """Inject a controlled number of invalid/duplicate records for validation demos."""
    if error_rate <= 0:
        return customers_df, products_df, orders_df, order_items_df, 0

    issues = 0

    # 1. Duplicate customers & missing email
    n_cust_dupes = max(1, int(len(customers_df) * error_rate * 0.4))
    cust_dupes = customers_df.sample(n=n_cust_dupes, random_state=int(rng.integers(1, 9999)))
    customers_df = pd.concat([customers_df, cust_dupes], ignore_index=True)
    issues += n_cust_dupes

    n_missing_email = max(1, int(len(customers_df) * error_rate * 0.25))
    miss_idx = rng.choice(len(customers_df) - n_cust_dupes, size=n_missing_email, replace=False)
    customers_df.loc[miss_idx, "email"] = None
    issues += n_missing_email

    # 2. Invalid product prices & duplicates
    n_bad_price = max(1, int(len(products_df) * error_rate))
    bad_price_idx = rng.choice(len(products_df), size=n_bad_price, replace=False)
    products_df.loc[bad_price_idx, "price"] = -15.0
    issues += n_bad_price

    # 3. Duplicate orders, orphan customer_id, invalid date, negative total
    n_order_dupes = max(2, int(len(orders_df) * error_rate * 0.35))
    order_dupes = orders_df.sample(n=n_order_dupes, random_state=int(rng.integers(1, 9999)))
    orders_df = pd.concat([orders_df, order_dupes], ignore_index=True)
    issues += n_order_dupes

    bad_orders = pd.DataFrame(
        [
            {
                "order_id": "ORD-BAD-0001",
                "customer_id": "CUST-99999",  # orphan FK
                "order_date": "2026-06-15",
                "order_status": "Completed",
                "payment_method": "Credit Card",
                "total_amount": 120.00,
            },
            {
                "order_id": "ORD-BAD-0002",
                "customer_id": customers_df.iloc[0]["customer_id"],
                "order_date": "invalid-date",
                "order_status": "Completed",
                "payment_method": "UPI",
                "total_amount": 50.00,
            },
            {
                "order_id": "ORD-BAD-0003",
                "customer_id": customers_df.iloc[1]["customer_id"],
                "order_date": "2026-08-10",
                "order_status": "Completed",
                "payment_method": "PayPal",
                "total_amount": -99.50,
            },
        ]
    )
    orders_df = pd.concat([orders_df, bad_orders], ignore_index=True)
    issues += len(bad_orders)

    # 4. Invalid order items (zero/negative quantity, negative price, orphan FK)
    bad_items = pd.DataFrame(
        [
            {
                "order_item_id": "ITEM-BAD-0001",
                "order_id": orders_df.iloc[0]["order_id"],
                "product_id": products_df.iloc[0]["product_id"],
                "quantity": 0,
                "unit_price": 45.00,
            },
            {
                "order_item_id": "ITEM-BAD-0002",
                "order_id": "ORD-999999",  # orphan order FK
                "product_id": products_df.iloc[0]["product_id"],
                "quantity": 2,
                "unit_price": 30.00,
            },
            {
                "order_item_id": "ITEM-BAD-0003",
                "order_id": orders_df.iloc[1]["order_id"],
                "product_id": "PROD-9999",  # orphan product FK
                "quantity": 1,
                "unit_price": 55.00,
            },
            {
                "order_item_id": "ITEM-BAD-0004",
                "order_id": orders_df.iloc[2]["order_id"],
                "product_id": products_df.iloc[1]["product_id"],
                "quantity": 1,
                "unit_price": -25.00,
            },
        ]
    )
    order_items_df = pd.concat([order_items_df, bad_items], ignore_index=True)
    issues += len(bad_items)

    return customers_df, products_df, orders_df, order_items_df, issues


def generate_all_datasets(
    output_dir: Path | None = None,
    n_customers: int | None = None,
    n_products: int | None = None,
    n_orders: int | None = None,
    seed: int | None = None,
    error_rate: float | None = None,
) -> GenerationSummary:
    """Generate all four synthetic e-commerce CSV files and save them to disk."""
    settings = get_settings()
    target_dir = Path(output_dir) if output_dir else settings.raw_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    n_customers = n_customers if n_customers is not None else settings.synthetic_customers
    n_products = n_products if n_products is not None else settings.synthetic_products
    n_orders = n_orders if n_orders is not None else settings.synthetic_orders
    seed = seed if seed is not None else settings.synthetic_seed
    error_rate = error_rate if error_rate is not None else settings.synthetic_error_rate

    rng = np.random.default_rng(seed)
    end_date = datetime(2026, 11, 30)
    start_date = datetime(2025, 1, 1)

    logger.info(
        "Generating synthetic data (seed=%s, customers=%s, products=%s, orders=%s, error_rate=%s)",
        seed, n_customers, n_products, n_orders, error_rate,
    )

    customers_df = generate_customers(rng, n_customers, start_date, end_date)
    products_df = generate_products(rng, n_products)
    orders_df, order_items_df = generate_orders_and_items(
        rng, customers_df, products_df, n_orders, start_date, end_date
    )

    customers_df, products_df, orders_df, order_items_df, injected_issues = (
        inject_controlled_anomalies(
            rng, customers_df, products_df, orders_df, order_items_df, error_rate
        )
    )

    files = {
        "customers": str(target_dir / "customers.csv"),
        "products": str(target_dir / "products.csv"),
        "orders": str(target_dir / "orders.csv"),
        "order_items": str(target_dir / "order_items.csv"),
    }

    customers_df.to_csv(files["customers"], index=False)
    products_df.to_csv(files["products"], index=False)
    orders_df.to_csv(files["orders"], index=False)
    order_items_df.to_csv(files["order_items"], index=False)

    logger.info(
        "Synthetic CSV files written to %s (customers=%d, products=%d, orders=%d, order_items=%d, injected_issues=%d)",
        target_dir, len(customers_df), len(products_df), len(orders_df), len(order_items_df), injected_issues,
    )

    return GenerationSummary(
        customers=len(customers_df),
        products=len(products_df),
        orders=len(orders_df),
        order_items=len(order_items_df),
        injected_issues=injected_issues,
        output_dir=str(target_dir),
        files=files,
    )


if __name__ == "__main__":
    summary = generate_all_datasets()
    print(f"Generated datasets in {summary.output_dir}: {summary}")
