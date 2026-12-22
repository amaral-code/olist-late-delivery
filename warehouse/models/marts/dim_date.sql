select
    d::date as date_day,
    year(d) as year,
    month(d) as month,
    strftime(d, '%Y-%m') as year_month,
    isodow(d) as weekday,
    isodow(d) > 5 as is_weekend
from generate_series(date '2016-01-01', date '2019-12-31', interval 1 day) t(d)
