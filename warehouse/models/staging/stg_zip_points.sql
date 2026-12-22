-- One point per zip prefix. The median ignores the few points that fall outside Brazil.
select
    lpad(geolocation_zip_code_prefix::varchar, 5, '0') as zip_prefix,
    median(geolocation_lat) as lat,
    median(geolocation_lng) as lng
from {{ source('raw', 'olist_geolocation_dataset') }}
where geolocation_lat between -34 and 6 and geolocation_lng between -74 and -34
group by 1
