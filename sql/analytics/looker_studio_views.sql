-- ============================================================================
-- Looker Studio BI Views for Google BigQuery Sandbox
-- Project:  project-b20eba83-ab88-4e8b-b8e
-- Dataset:  ecommerce_dw_analytics (asia-south1)
-- Notes:
--   - Uses ONLY verified columns from the existing dbt mart tables.
--   - Views scan 0 bytes on creation and are 100% BigQuery Sandbox compatible.
--   - Leaves ecommerce_dw and all 10 dbt models untouched.
-- ============================================================================

-- 1. Order-grain BI view (KPIs, Monthly Trend, Order Status, Geography)
CREATE OR REPLACE VIEW `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.vw_looker_orders_bi` AS
SELECT
    o.order_id,
    o.order_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.year_month,
    d.day_name,
    d.is_weekend,
    o.order_status,
    o.payment_method,
    o.item_count,
    o.total_quantity,
    o.total_amount,
    o.is_revenue_order,
    o.net_revenue,
    c.customer_id,
    c.full_name AS customer_name,
    c.city,
    c.country,
    c.signup_date
FROM `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.fact_orders` o
JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_customers` c
    ON o.customer_id = c.customer_id
JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_date` d
    ON o.order_date_key = d.date_key;

-- 2. Line-item-grain BI view (Top 10 Products, Category Performance, Product Filters)
CREATE OR REPLACE VIEW `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.vw_looker_sales_items_bi` AS
SELECT
    fi.order_item_id,
    fi.order_id,
    fi.order_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.year_month,
    fi.order_status,
    fi.is_revenue_item,
    p.product_id,
    p.product_name,
    p.category,
    p.price_tier,
    c.customer_id,
    c.full_name AS customer_name,
    c.city,
    c.country,
    fi.quantity,
    fi.unit_price,
    fi.line_total,
    CASE WHEN fi.is_revenue_item = 1 THEN fi.line_total ELSE 0 END AS net_item_revenue
FROM `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.fact_order_items` fi
JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_products` p
    ON fi.product_id = p.product_id
JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_customers` c
    ON fi.customer_id = c.customer_id
JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_date` d
    ON fi.order_date_key = d.date_key;

-- 3. Customer-grain BI view (Customer Lifetime Spend, Retention & Top Customers)
CREATE OR REPLACE VIEW `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.vw_looker_customer_summary_bi` AS
SELECT
    c.customer_id,
    c.full_name AS customer_name,
    c.city,
    c.country,
    c.signup_date,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT CASE WHEN o.is_revenue_order = 1 THEN o.order_id END) AS revenue_orders,
    ROUND(COALESCE(SUM(o.net_revenue), 0), 2) AS lifetime_revenue,
    ROUND(COALESCE(AVG(CASE WHEN o.is_revenue_order = 1 THEN o.total_amount END), 0), 2) AS avg_order_value,
    MIN(o.order_date) AS first_order_date,
    MAX(o.order_date) AS last_order_date,
    CASE
        WHEN COUNT(DISTINCT CASE WHEN o.is_revenue_order = 1 THEN o.order_id END) > 1 THEN 'Repeat'
        WHEN COUNT(DISTINCT CASE WHEN o.is_revenue_order = 1 THEN o.order_id END) = 1 THEN 'One-Time'
        ELSE 'No Revenue Orders'
    END AS customer_segment
FROM `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.dim_customers` c
LEFT JOIN `project-b20eba83-ab88-4e8b-b8e.ecommerce_dw_analytics.fact_orders` o
    ON c.customer_id = o.customer_id
GROUP BY
    c.customer_id,
    c.full_name,
    c.city,
    c.country,
    c.signup_date;
