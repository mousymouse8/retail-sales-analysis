# Data dictionary

Each row represents one customer order. Currency fields use USD to make city comparisons consistent. The data is entirely synthetic.

| Column | Type after SQL cleaning | Meaning |
|---|---:|---|
| order_id | text | Unique order identifier |
| order_timestamp | timestamp | Local order date and time |
| customer_id | text | Synthetic customer identifier |
| customer_segment | text | Budget, Family, Convenience, Premium, or Unknown |
| loyalty_score | integer | Modeled engagement score from 0–1,000 |
| is_new_customer | boolean | Whether the customer is early in their lifecycle |
| city / country | text | Fulfilment market |
| sales_channel / device_os | text | Ordering platform and operating system |
| primary_category | text | Main basket category |
| items_count | integer | Items in the basket |
| gross_merchandise_value_usd | numeric | Basket value before discounts and fees |
| promo_code / discount_usd | text / numeric | Applied offer and discount value |
| delivery_fee_usd | numeric | Fee charged to the customer |
| net_revenue_usd | numeric | GMV less discount plus delivery fee |
| payment_method | text | Customer payment method |
| traffic_level / weather_condition | text | Operational conditions at order time |
| delivery_minutes | integer | Order-to-door duration; -1 in raw data means invalid |
| substituted_items | integer | Items replaced due to availability |
| order_status | text | Delivered or Cancelled |
| cancellation_reason | text | Reason recorded for cancelled orders |
| on_time_delivery | boolean | Delivered within 45 minutes |
| customer_rating | numeric | Optional 1–5 post-delivery rating |
| cogs_usd | numeric | Estimated cost of products sold |
| fulfillment_cost_usd | numeric | Picking and packing cost |
| delivery_cost_usd | numeric | Last-mile cost |
| refund_usd | numeric | Refund or service recovery cost |
| contribution_margin_usd | numeric | Net revenue less variable costs |
| is_ramadan | boolean | Order falls within modeled Ramadan period |
