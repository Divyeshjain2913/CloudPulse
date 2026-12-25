-- ============================================================================
-- Google BigQuery Star Schema DDL for E-Commerce Cloud Data Warehouse
-- Project: project-b20eba83-ab88-4e8b-b8e (replace via variable if different)
-- Dataset: ecommerce_dw
-- Note: Free-tier BigQuery Sandbox compatible (no DML required).
-- ============================================================================

-- 1. Staging Tables
CREATE TABLE IF NOT EXISTS `ecommerce_dw.stg_customers` (
    customer_id STRING NOT NULL OPTIONS(description="Unique customer identifier (PK)"),
    first_name STRING OPTIONS(description="Customer first name"),
    last_name STRING OPTIONS(description="Customer last name"),
    email STRING OPTIONS(description="Normalized lowercase customer email"),
    city STRING OPTIONS(description="Customer city"),
    country STRING OPTIONS(description="Customer country"),
    signup_date DATE OPTIONS(description="Account signup date"),
    ingested_at TIMESTAMP OPTIONS(description="UTC timestamp when record was ingested")
)
OPTIONS(description="Validated and standardized customer staging table");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.stg_products` (
    product_id STRING NOT NULL OPTIONS(description="Unique product identifier (PK)"),
    product_name STRING OPTIONS(description="Product display name"),
    category STRING OPTIONS(description="Product category"),
    price NUMERIC OPTIONS(description="Current catalog price (> 0)"),
    stock_quantity INT64 OPTIONS(description="Available inventory count (>= 0)"),
    ingested_at TIMESTAMP OPTIONS(description="UTC timestamp when record was ingested")
)
OPTIONS(description="Validated and standardized product catalog staging table");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.stg_orders` (
    order_id STRING NOT NULL OPTIONS(description="Unique order identifier (PK)"),
    customer_id STRING NOT NULL OPTIONS(description="Foreign key to stg_customers.customer_id"),
    order_date DATE NOT NULL OPTIONS(description="Date order was placed"),
    order_status STRING OPTIONS(description="Completed, Shipped, Processing, Cancelled, Returned"),
    payment_method STRING OPTIONS(description="Payment channel used"),
    total_amount NUMERIC OPTIONS(description="Order total amount (>= 0)"),
    ingested_at TIMESTAMP OPTIONS(description="UTC timestamp when record was ingested")
)
PARTITION BY order_date
CLUSTER BY order_status, payment_method
OPTIONS(description="Validated order header staging table, partitioned by order_date");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.stg_order_items` (
    order_item_id STRING NOT NULL OPTIONS(description="Unique order line identifier (PK)"),
    order_id STRING NOT NULL OPTIONS(description="Foreign key to stg_orders.order_id"),
    product_id STRING NOT NULL OPTIONS(description="Foreign key to stg_products.product_id"),
    quantity INT64 NOT NULL OPTIONS(description="Quantity ordered (> 0)"),
    unit_price NUMERIC NOT NULL OPTIONS(description="Price per unit at time of purchase (> 0)"),
    line_total NUMERIC NOT NULL OPTIONS(description="Calculated quantity * unit_price"),
    ingested_at TIMESTAMP OPTIONS(description="UTC timestamp when record was ingested")
)
CLUSTER BY order_id, product_id
OPTIONS(description="Validated order line-item staging table");

-- 2. Dimension Tables
CREATE TABLE IF NOT EXISTS `ecommerce_dw.dim_customers` (
    customer_id STRING NOT NULL OPTIONS(description="Primary key"),
    first_name STRING,
    last_name STRING,
    full_name STRING,
    email STRING,
    city STRING,
    country STRING,
    signup_date DATE,
    updated_at TIMESTAMP
)
CLUSTER BY country, city
OPTIONS(description="Customer dimension table for geographic and cohort analytics");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.dim_products` (
    product_id STRING NOT NULL OPTIONS(description="Primary key"),
    product_name STRING,
    category STRING,
    price NUMERIC,
    stock_quantity INT64,
    price_tier STRING OPTIONS(description="Budget, Mid-Range, Premium, Luxury"),
    updated_at TIMESTAMP
)
CLUSTER BY category, price_tier
OPTIONS(description="Product dimension table with category and price tier segmentation");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.dim_date` (
    date_key INT64 NOT NULL OPTIONS(description="Surrogate integer key YYYYMMDD"),
    full_date DATE NOT NULL,
    year INT64,
    quarter INT64,
    month INT64,
    month_name STRING,
    year_month STRING,
    week_of_year INT64,
    day_of_month INT64,
    day_name STRING,
    is_weekend INT64
)
OPTIONS(description="Calendar date dimension for time-series and trend analytics");

-- 3. Fact Tables
CREATE TABLE IF NOT EXISTS `ecommerce_dw.fact_orders` (
    order_id STRING NOT NULL OPTIONS(description="Primary key"),
    customer_id STRING NOT NULL OPTIONS(description="FK to dim_customers"),
    order_date DATE NOT NULL,
    order_date_key INT64 NOT NULL OPTIONS(description="FK to dim_date"),
    order_status STRING,
    payment_method STRING,
    item_count INT64,
    total_quantity INT64,
    total_amount NUMERIC,
    items_calculated_total NUMERIC,
    is_revenue_order INT64 OPTIONS(description="1 for Completed/Shipped/Processing, else 0"),
    net_revenue NUMERIC,
    ingested_at TIMESTAMP
)
PARTITION BY order_date
CLUSTER BY customer_id, order_status
OPTIONS(description="Order-level fact table partitioned by order_date and clustered by customer_id, order_status");

CREATE TABLE IF NOT EXISTS `ecommerce_dw.fact_order_items` (
    order_item_id STRING NOT NULL OPTIONS(description="Primary key"),
    order_id STRING NOT NULL OPTIONS(description="FK to fact_orders"),
    customer_id STRING NOT NULL OPTIONS(description="FK to dim_customers"),
    product_id STRING NOT NULL OPTIONS(description="FK to dim_products"),
    order_date DATE NOT NULL,
    order_date_key INT64 NOT NULL OPTIONS(description="FK to dim_date"),
    order_status STRING,
    quantity INT64,
    unit_price NUMERIC,
    line_total NUMERIC,
    is_revenue_item INT64,
    ingested_at TIMESTAMP
)
PARTITION BY order_date
CLUSTER BY product_id, customer_id
OPTIONS(description="Order line-item fact table for product and category revenue analytics");

-- 4. Looker Studio Executive BI View
CREATE OR REPLACE VIEW `ecommerce_dw.vw_ecommerce_executive_bi` AS
SELECT
    fi.order_item_id,
    fi.order_id,
    fi.order_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.year_month,
    fo.order_status,
    fo.payment_method,
    fo.is_revenue_order,
    c.customer_id,
    c.full_name AS customer_name,
    c.country,
    c.city,
    c.signup_date,
    p.product_id,
    p.product_name,
    p.category,
    p.price_tier,
    fi.quantity,
    fi.unit_price,
    fi.line_total,
    CASE WHEN fo.is_revenue_order = 1 THEN fi.line_total ELSE 0 END AS net_item_revenue
FROM `ecommerce_dw.fact_order_items` fi
JOIN `ecommerce_dw.fact_orders` fo ON fi.order_id = fo.order_id
JOIN `ecommerce_dw.dim_customers` c ON fi.customer_id = c.customer_id
JOIN `ecommerce_dw.dim_products` p ON fi.product_id = p.product_id
JOIN `ecommerce_dw.dim_date` d ON fi.order_date_key = d.date_key;
