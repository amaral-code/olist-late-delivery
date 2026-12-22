-- The person, not the order. Address of the latest order.
select
    customer_key,
    arg_max(c.state, o.purchased_at) as state,
    arg_max(c.city, o.purchased_at) as city,
    min(o.purchased_at) as first_order_at,
    count(*) as orders
from {{ ref('stg_customers') }} c
join {{ ref('stg_orders') }} o using (customer_id)
group by customer_key
