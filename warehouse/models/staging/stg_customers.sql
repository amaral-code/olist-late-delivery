-- customer_id is new for every order. The person is customer_unique_id.
select
    customer_id,
    customer_unique_id as customer_key,
    lpad(customer_zip_code_prefix::varchar, 5, '0') as zip_prefix,
    customer_city as city,
    customer_state as state
from {{ source('raw', 'olist_customers_dataset') }}
