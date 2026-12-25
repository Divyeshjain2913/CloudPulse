with source as (
    select * from {{ source('raw_ecommerce', 'stg_orders') }}
)

select
    cast(order_id as string) as order_id,
    cast(customer_id as string) as customer_id,
    cast(order_date as date) as order_date,
    initcap(trim(order_status)) as order_status,
    trim(payment_method) as payment_method,
    cast(total_amount as numeric) as total_amount,
    cast(ingested_at as timestamp) as ingested_at
from source
where order_id is not null
  and total_amount >= 0
