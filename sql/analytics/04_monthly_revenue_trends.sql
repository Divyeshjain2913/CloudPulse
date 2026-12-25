-- 04. Monthly Revenue Trends with Month-over-Month Growth (%)
WITH monthly AS (
    SELECT
        d.year_month,
        COUNT(DISTINCT fo.order_id) AS order_count,
        ROUND(SUM(fo.net_revenue), 2) AS monthly_revenue
    FROM fact_orders fo
    JOIN dim_date d ON fo.order_date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    order_count,
    monthly_revenue,
    LAG(monthly_revenue) OVER (ORDER BY year_month) AS prev_month_revenue,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year_month))
        * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY year_month;
