with bounds as (
    select
        date_trunc(min(order_date), month) as min_date,
        max(order_date) as max_date
    from {{ ref('stg_orders') }}
),
date_spine as (
    select day_date
    from bounds,
    unnest(generate_date_array(min_date, max_date, interval 1 day)) as day_date
)

select
    cast(format_date('%Y%m%d', day_date) as int64) as date_key,
    day_date as full_date,
    extract(year from day_date) as year,
    extract(quarter from day_date) as quarter,
    extract(month from day_date) as month,
    format_date('%B', day_date) as month_name,
    format_date('%Y-%m', day_date) as year_month,
    extract(isoweek from day_date) as week_of_year,
    extract(day from day_date) as day_of_month,
    format_date('%A', day_date) as day_name,
    case when extract(dayofweek from day_date) in (1, 7) then 1 else 0 end as is_weekend
from date_spine
