{{
    config(
        materialized='table',
        cluster_by=['customer_id', 'order_status']
    )
}}

with orders as (
    select * from {{ ref('stg_orders') }}
),
totals as (
    select * from {{ ref('int_order_item_totals') }}
)

select
    o.order_id,
    o.customer_id,
    o.order_date,
    cast(format_date('%Y%m%d', o.order_date) as int64) as order_date_key,
    o.order_status,
    o.payment_method,
    coalesce(t.item_count, 0) as item_count,
    coalesce(t.total_quantity, 0) as total_quantity,
    o.total_amount,
    coalesce(t.items_calculated_total, o.total_amount) as items_calculated_total,
    case when o.order_status in ('Completed', 'Shipped', 'Processing') then 1 else 0 end as is_revenue_order,
    case when o.order_status in ('Completed', 'Shipped', 'Processing') then o.total_amount else 0 end as net_revenue,
    o.ingested_at
from orders o
left join totals t on o.order_id = t.order_id
