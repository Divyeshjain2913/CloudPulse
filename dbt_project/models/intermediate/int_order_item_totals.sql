-- Intermediate model aggregating order line items to order grain
with items as (
    select * from {{ ref('stg_order_items') }}
)

select
    order_id,
    count(order_item_id) as item_count,
    sum(quantity) as total_quantity,
    round(sum(line_total), 2) as items_calculated_total
from items
group by order_id
