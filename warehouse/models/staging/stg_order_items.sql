select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date as ship_by,
    price::decimal(12, 2) as price,
    freight_value::decimal(12, 2) as freight
from {{ source('raw', 'olist_order_items_dataset') }}
