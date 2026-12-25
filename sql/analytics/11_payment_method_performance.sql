-- 11. Payment Method Performance
SELECT
    payment_method,
    COUNT(order_id) AS order_count,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(AVG(CASE WHEN is_revenue_order = 1 THEN total_amount END), 2) AS avg_order_value
FROM fact_orders
GROUP BY payment_method
ORDER BY net_revenue DESC;
