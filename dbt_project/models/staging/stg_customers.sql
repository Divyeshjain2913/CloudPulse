with source as (
    select * from {{ source('raw_ecommerce', 'stg_customers') }}
)

select
    cast(customer_id as string) as customer_id,
    initcap(trim(first_name)) as first_name,
    initcap(trim(last_name)) as last_name,
    lower(trim(email)) as email,
    trim(city) as city,
    trim(country) as country,
    cast(signup_date as date) as signup_date,
    cast(ingested_at as timestamp) as ingested_at
from source
where customer_id is not null
  and email is not null
