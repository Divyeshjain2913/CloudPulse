-- 02. Total Orders (overall and revenue-generating orders)
SELECT
    COUNT(order_id) AS total_orders,
    SUM(is_revenue_order) AS revenue_orders,
    COUNT(order_id) - SUM(is_revenue_order) AS non_revenue_orders
FROM fact_orders;
