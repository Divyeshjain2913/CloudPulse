-- 09. Order Status Distribution
SELECT
    order_status,
    COUNT(order_id) AS order_count,
    ROUND(COUNT(order_id) * 100.0 / SUM(COUNT(order_id)) OVER (), 2) AS order_share_pct,
    ROUND(SUM(total_amount), 2) AS total_order_value
FROM fact_orders
GROUP BY order_status
ORDER BY order_count DESC;
