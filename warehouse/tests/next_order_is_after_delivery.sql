select order_id from {{ ref('fct_orders') }} where next_order_at <= delivered_at
