-- 551 orders have more than one review. The first answer is kept: it is the one closest to the delivery.
select
    order_id,
    review_id,
    review_score as score,
    review_creation_date::date as survey_sent_on,
    review_answer_timestamp as answered_at
from {{ source('raw', 'olist_order_reviews_dataset') }}
qualify row_number() over (partition by order_id order by review_answer_timestamp, review_id) = 1
