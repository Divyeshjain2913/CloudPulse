with source as (
    select * from {{ source('raw_ecommerce', 'stg_order_items') }}
)

select
    cast(order_item_id as string) as order_item_id,
    cast(order_id as string) as order_id,
    cast(product_id as string) as product_id,
    cast(quantity as int64) as quantity,
    cast(unit_price as numeric) as unit_price,
    round(cast(quantity as numeric) * cast(unit_price as numeric), 2) as line_total,
    cast(ingested_at as timestamp) as ingested_at
from source
where order_item_id is not null
  and quantity > 0
  and unit_price > 0
