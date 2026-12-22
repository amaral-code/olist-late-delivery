-- A join that repeats orders would inflate every count. Returns a row when the totals differ.
select a.n, b.n as expected
from (select count(*) as n from {{ ref('fct_orders') }}) a, (select count(*) as n from {{ ref('stg_orders') }}) b
where a.n <> b.n
