-- The source misspells "lenght"; two categories have no English name and keep the Portuguese one.
select
    p.product_id,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    p.product_weight_g / 1000.0 as weight_kg,
    p.product_length_cm * p.product_height_cm * p.product_width_cm / 1000.0 as volume_l
from {{ source('raw', 'olist_products_dataset') }} p
left join {{ source('raw', 'product_category_name_translation') }} t using (product_category_name)
