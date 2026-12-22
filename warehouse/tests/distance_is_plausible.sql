-- Brazil is about 4,300 km end to end.
select order_id, distance_km from {{ ref('fct_orders') }} where distance_km < 0 or distance_km > 4400
