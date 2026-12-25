-- 06. Best-Selling Product Categories with Revenue Share (%)
WITH category_sales AS (
    SELECT
        p.category,
        COUNT(DISTINCT fi.order_id) AS order_count,
        SUM(fi.quantity) AS units_sold,
        ROUND(SUM(fi.line_total), 2) AS category_revenue
    FROM fact_order_items fi
    JOIN dim_products p ON fi.product_id = p.product_id
    WHERE fi.is_revenue_item = 1
    GROUP BY p.category
)
SELECT
    category,
    order_count,
    units_sold,
    category_revenue,
    ROUND(category_revenue * 100.0 / SUM(category_revenue) OVER (), 2) AS revenue_share_pct
FROM category_sales
ORDER BY category_revenue DESC;
