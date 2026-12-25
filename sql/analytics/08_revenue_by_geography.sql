-- 08. Revenue by Country and City
SELECT
    c.country,
    c.city,
    COUNT(DISTINCT fo.customer_id) AS unique_customers,
    COUNT(fo.order_id) AS order_count,
    ROUND(SUM(fo.net_revenue), 2) AS total_revenue
FROM fact_orders fo
JOIN dim_customers c ON fo.customer_id = c.customer_id
WHERE fo.is_revenue_order = 1
GROUP BY c.country, c.city
ORDER BY total_revenue DESC;
