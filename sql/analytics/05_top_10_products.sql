-- 05. Top 10 Products by Net Revenue
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(fi.quantity) AS units_sold,
    ROUND(SUM(fi.line_total), 2) AS product_revenue
FROM fact_order_items fi
JOIN dim_products p ON fi.product_id = p.product_id
WHERE fi.is_revenue_item = 1
GROUP BY p.product_id, p.product_name, p.category
ORDER BY product_revenue DESC
LIMIT 10;
