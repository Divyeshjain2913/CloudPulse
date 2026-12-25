select
    customer_id,
    first_name,
    last_name,
    concat(first_name, ' ', last_name) as full_name,
    email,
    city,
    country,
    signup_date,
    current_timestamp() as updated_at
from {{ ref('stg_customers') }}
