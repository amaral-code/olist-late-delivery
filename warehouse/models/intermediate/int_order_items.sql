-- One row per order. The main item is the most expensive one: it gives the order its seller and category.
with ranked as (
    select
        i.*, p.category, p.weight_kg, p.volume_l,
        row_number() over (partition by i.order_id order by i.price desc, i.order_item_id) as position
    from {{ ref('stg_order_items') }} i
    left join {{ ref('stg_products') }} p using (product_id)
)
select
    order_id,
    count(*) as items,
    count(distinct seller_id) as sellers,
    sum(price) as goods_value,
    sum(freight) as freight_value,
    sum(weight_kg) as weight_kg,
    sum(volume_l) as volume_l,
    max(ship_by) as ship_by,
    max(seller_id) filter (position = 1) as seller_key,
    max(product_id) filter (position = 1) as product_key,
    max(category) filter (position = 1) as category
from ranked
group by order_id
