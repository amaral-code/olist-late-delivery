select
    order_id,
    sum(amount) as paid,
    max(installments) as installments,
    arg_max(payment_type, amount) as payment_type
from {{ ref('stg_payments') }}
group by order_id
