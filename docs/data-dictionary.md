# Data dictionary: `fct_orders`

One row per order. Built by `warehouse/models/marts/fct_orders.sql`.

| Column | Meaning |
|---|---|
| `order_id` | Order |
| `customer_key` | Person (`customer_unique_id` in the source) |
| `seller_key`, `product_key`, `category` | From the most expensive item of the order |
| `purchased_at`, `order_date` | Time and day of purchase |
| `state`, `seller_state` | State of the customer and of the seller |
| `items`, `sellers` | Number of items and of different sellers |
| `goods_value`, `freight_value` | Sum of the items, in R$ |
| `weight_kg`, `volume_l` | Sum of the items |
| `payment_type`, `installments` | Largest payment; highest number of installments |
| `distance_km` | Straight line between the zip prefixes; empty in 477 delivered orders |
| `promised_date`, `promised_days` | Date shown at purchase; days until it |
| `handed_to_carrier_at` | Seller handed the parcel to the carrier |
| `seller_shipped_late` | Handed over after the seller's limit |
| `delivered_at`, `delivery_days` | Delivery; days from purchase |
| `days_late`, `is_late` | Calendar days after the promise; negative is early |
| `score` | Stars, 1 to 5; empty in 646 delivered orders |
| `survey_sent_on`, `answered_at` | Survey sent and answered |
| `answered_before_delivery` | The customer answered before the parcel arrived |
| `order_number` | 1 for the person's first order |
| `next_order_at` | First order placed after this one was delivered |
| `days_observed` | Days between the delivery and the end of the data |
