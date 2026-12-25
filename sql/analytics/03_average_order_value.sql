-- 03. Average Order Value (AOV) across revenue-generating orders
SELECT
    ROUND(AVG(CASE WHEN is_revenue_order = 1 THEN total_amount END), 2) AS average_order_value,
    ROUND(MIN(CASE WHEN is_revenue_order = 1 THEN total_amount END), 2) AS min_order_value,
    ROUND(MAX(CASE WHEN is_revenue_order = 1 THEN total_amount END), 2) AS max_order_value
FROM fact_orders;
