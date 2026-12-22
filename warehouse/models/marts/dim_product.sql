select product_id as product_key, category, weight_kg, volume_l from {{ ref('stg_products') }}
