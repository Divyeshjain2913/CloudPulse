-- Custom dbt test: fails if any order has a negative total_amount or net_revenue
select
    order_id,
    total_amount,
    net_revenue
from {{ ref('fact_orders') }}
where total_amount < 0
   or net_revenue < 0
