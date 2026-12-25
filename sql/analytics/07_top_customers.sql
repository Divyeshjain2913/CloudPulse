-- 07. Top 15 Customers by Total Spending
SELECT
    c.customer_id,
    c.full_name,
    c.country,
    c.city,
    COUNT(fo.order_id) AS orders_placed,
    ROUND(SUM(fo.net_revenue), 2) AS total_spent,
    ROUND(AVG(fo.net_revenue), 2) AS avg_order_spend
FROM fact_orders fo
JOIN dim_customers c ON fo.customer_id = c.customer_id
WHERE fo.is_revenue_order = 1
GROUP BY c.customer_id, c.full_name, c.country, c.city
ORDER BY total_spent DESC
LIMIT 15;
