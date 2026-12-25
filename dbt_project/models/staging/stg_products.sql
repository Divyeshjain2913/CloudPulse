with source as (
    select * from {{ source('raw_ecommerce', 'stg_products') }}
)

select
    cast(product_id as string) as product_id,
    trim(product_name) as product_name,
    trim(category) as category,
    cast(price as numeric) as price,
    cast(stock_quantity as int64) as stock_quantity,
    cast(ingested_at as timestamp) as ingested_at
from source
where product_id is not null
  and price > 0
