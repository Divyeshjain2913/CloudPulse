-- 01. Total Revenue (excluding Cancelled and Returned orders)
SELECT
    ROUND(SUM(net_revenue), 2) AS total_revenue,
    ROUND(SUM(total_amount), 2) AS gross_order_value,
    ROUND(SUM(total_amount - net_revenue), 2) AS cancelled_or_returned_value
FROM fact_orders;
