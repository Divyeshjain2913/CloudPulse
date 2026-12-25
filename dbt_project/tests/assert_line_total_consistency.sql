-- Custom dbt test: fails if any order_item line_total != quantity * unit_price
select
    order_item_id,
    quantity,
    unit_price,
    line_total
from {{ ref('fact_order_items') }}
where abs(line_total - round(quantity * unit_price, 2)) > 0.01
