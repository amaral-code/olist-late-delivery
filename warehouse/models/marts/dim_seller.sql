select seller_key, city, state, zip_prefix from {{ ref('stg_sellers') }}
