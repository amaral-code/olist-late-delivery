select
    i.order_id, i.order_item_id, i.product_id as product_key, i.seller_id as seller_key,
    o.purchased_at::date as order_date, i.price, i.freight
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o using (order_id)
