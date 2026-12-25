-- 10. Monthly Customer Acquisition and Repeat Customers
WITH first_order AS (
    SELECT
        customer_id,
        MIN(order_date) AS first_order_date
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
    COUNT(DISTINCT customer_id) AS active_customers,
    COUNT(DISTINCT CASE WHEN year_month = first_order_month THEN customer_id END) AS new_customers,
    COUNT(DISTINCT CASE WHEN year_month > first_order_month THEN customer_id END) AS repeat_customers
FROM monthly_activity
GROUP BY year_month
ORDER BY year_month;
