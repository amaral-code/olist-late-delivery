-- One row per order, delivered or not.
-- days_late compares calendar days: delivered on the promised day is on time.
with last_day as (
    -- the export thins out after August 2018; later orders are almost all canceled
    select max(purchased_at)::date as day from {{ ref('stg_orders') }} where order_status = 'delivered'
)
select
    o.order_id,
    c.customer_key,
    i.seller_key,
    i.product_key,
    o.purchased_at::date as order_date,
    o.purchased_at,
    o.order_status,
    c.state,
    s.state as seller_state,
    i.category,
    i.items,
    i.sellers,
    i.goods_value,
    i.freight_value,
    i.weight_kg,
    i.volume_l,
    p.payment_type,
    p.installments,
    -- great-circle distance between the two zip prefixes
    2 * 6371 * asin(sqrt(
        pow(sin(radians(zs.lat - zc.lat) / 2), 2)
        + cos(radians(zc.lat)) * cos(radians(zs.lat)) * pow(sin(radians(zs.lng - zc.lng) / 2), 2)
    )) as distance_km,
    o.promised_date,
    o.handed_to_carrier_at,
    o.delivered_at,
    date_diff('day', o.purchased_at::date, o.promised_date) as promised_days,
    date_diff('day', o.purchased_at::date, o.delivered_at::date) as delivery_days,
    date_diff('day', o.promised_date, o.delivered_at::date) as days_late,
    o.delivered_at::date > o.promised_date as is_late,
    o.handed_to_carrier_at > i.ship_by as seller_shipped_late,
    r.score,
    r.survey_sent_on,
    r.answered_at,
    r.answered_at < o.delivered_at as answered_before_delivery,
    row_number() over (partition by c.customer_key order by o.purchased_at, o.order_id) as order_number,
    (
        select min(n.purchased_at) from {{ ref('stg_orders') }} n join {{ ref('stg_customers') }} nc using (customer_id)
        where nc.customer_key = c.customer_key and n.purchased_at > o.delivered_at
    ) as next_order_at,
    date_diff('day', o.delivered_at::date, l.day) as days_observed
from {{ ref('stg_orders') }} o
cross join last_day l
join {{ ref('stg_customers') }} c using (customer_id)
left join {{ ref('int_order_items') }} i using (order_id)
left join {{ ref('int_order_payments') }} p using (order_id)
left join {{ ref('stg_reviews') }} r using (order_id)
left join {{ ref('dim_seller') }} s on s.seller_key = i.seller_key
left join {{ ref('stg_zip_points') }} zc on zc.zip_prefix = c.zip_prefix
left join {{ ref('stg_zip_points') }} zs on zs.zip_prefix = s.zip_prefix
