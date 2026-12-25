{{
    config(
        materialized='table',
        cluster_by=['product_id', 'customer_id']
    )
}}

with items as (
    select * from {{ ref('stg_order_items') }}
),
orders as (
    select order_id, customer_id, order_date, order_status
    from {{ ref('stg_orders') }}
)

select
    i.order_item_id,
    i.order_id,
    o.customer_id,
    i.product_id,
    o.order_date,
    cast(format_date('%Y%m%d', o.order_date) as int64) as order_date_key,
    o.order_status,
    i.quantity,
    i.unit_price,
    i.line_total,
    case when o.order_status in ('Completed', 'Shipped', 'Processing') then 1 else 0 end as is_revenue_item,
    i.ingested_at
from items i
inner join orders o on i.order_id = o.order_id
