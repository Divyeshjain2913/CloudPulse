select
    product_id,
    product_name,
    category,
    price,
    stock_quantity,
    case
        when price <= 50 then 'Budget'
        when price <= 150 then 'Mid-Range'
        when price <= 300 then 'Premium'
        else 'Luxury'
    end as price_tier,
    current_timestamp() as updated_at
from {{ ref('stg_products') }}
