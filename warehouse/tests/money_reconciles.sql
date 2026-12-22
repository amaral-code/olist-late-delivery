-- Goods and freight in the order fact must equal the items, to the cent.
select a.total, b.total as expected
from (select sum(goods_value + freight_value) as total from {{ ref('fct_orders') }}) a,
     (select sum(price + freight) as total from {{ ref('fct_order_items') }}) b
where a.total <> b.total
