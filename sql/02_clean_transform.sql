BEGIN;

DROP TABLE IF EXISTS urbancart.orders_clean;
CREATE TABLE urbancart.orders_clean AS
WITH standardized AS (
    SELECT
        TRIM(order_id) AS order_id,
        TRIM(customer_id) AS customer_id,
        order_timestamp::timestamp AS order_timestamp,
        COALESCE(NULLIF(INITCAP(TRIM(customer_segment)), ''), 'Unknown') AS customer_segment,
        loyalty_score::int AS loyalty_score,
        LOWER(TRIM(is_new_customer)) = 'yes' AS is_new_customer,
        CASE LOWER(TRIM(city))
            WHEN 'manama' THEN 'Manama' WHEN 'riyadh' THEN 'Riyadh'
            WHEN 'dubai' THEN 'Dubai' WHEN 'doha' THEN 'Doha'
            WHEN 'kuwait city' THEN 'Kuwait City' WHEN 'muscat' THEN 'Muscat'
            ELSE INITCAP(TRIM(city)) END AS city,
        TRIM(country) AS country,
        TRIM(sales_channel) AS sales_channel,
        TRIM(device_os) AS device_os,
        TRIM(primary_category) AS primary_category,
        items_count::int AS items_count,
        gross_merchandise_value_usd::numeric(12,2) AS gross_merchandise_value_usd,
        NULLIF(TRIM(promo_code), 'NONE') AS promo_code,
        discount_usd::numeric(12,2) AS discount_usd,
        delivery_fee_usd::numeric(12,2) AS delivery_fee_usd,
        net_revenue_usd::numeric(12,2) AS net_revenue_usd,
        INITCAP(REPLACE(TRIM(payment_method), '_', ' ')) AS payment_method,
        INITCAP(TRIM(traffic_level)) AS traffic_level,
        INITCAP(TRIM(weather_condition)) AS weather_condition,
        NULLIF(delivery_minutes::int, -1) AS delivery_minutes,
        substituted_items::int AS substituted_items,
        INITCAP(TRIM(order_status)) AS order_status,
        TRIM(cancellation_reason) AS cancellation_reason,
        CASE LOWER(TRIM(on_time_delivery)) WHEN 'yes' THEN TRUE WHEN 'no' THEN FALSE ELSE NULL END AS on_time_delivery,
        NULLIF(customer_rating, '')::numeric(2,1) AS customer_rating,
        cogs_usd::numeric(12,2) AS cogs_usd,
        fulfillment_cost_usd::numeric(12,2) AS fulfillment_cost_usd,
        delivery_cost_usd::numeric(12,2) AS delivery_cost_usd,
        refund_usd::numeric(12,2) AS refund_usd,
        contribution_margin_usd::numeric(12,2) AS contribution_margin_usd,
        LOWER(TRIM(is_ramadan)) = 'yes' AS is_ramadan,
        ROW_NUMBER() OVER (PARTITION BY TRIM(order_id) ORDER BY order_timestamp::timestamp DESC, ctid DESC) AS duplicate_rank
    FROM urbancart.orders_raw
), validated AS (
    SELECT * FROM standardized
    WHERE order_id ~ '^ORD-[0-9]{7}$'
      AND customer_id ~ '^CUS-[0-9]{5}$'
      AND items_count BETWEEN 1 AND 50
      AND gross_merchandise_value_usd >= 0
      AND discount_usd BETWEEN 0 AND gross_merchandise_value_usd
      AND (customer_rating BETWEEN 1 AND 5 OR customer_rating IS NULL)
)
SELECT
    order_id, customer_id, order_timestamp,
    order_timestamp::date AS order_date,
    DATE_TRUNC('month', order_timestamp)::date AS order_month,
    EXTRACT(YEAR FROM order_timestamp)::int AS order_year,
    TO_CHAR(order_timestamp, 'Dy') AS day_name,
    EXTRACT(HOUR FROM order_timestamp)::int AS order_hour,
    CASE WHEN EXTRACT(HOUR FROM order_timestamp) BETWEEN 18 AND 22 THEN 'Evening Peak' ELSE 'Off Peak' END AS demand_period,
    customer_segment, loyalty_score, is_new_customer, city, country,
    sales_channel, device_os, primary_category, items_count,
    gross_merchandise_value_usd, promo_code, promo_code IS NOT NULL AS used_promotion,
    discount_usd, delivery_fee_usd, net_revenue_usd, payment_method,
    traffic_level, weather_condition, delivery_minutes, substituted_items,
    order_status, cancellation_reason, on_time_delivery, customer_rating,
    cogs_usd, fulfillment_cost_usd, delivery_cost_usd, refund_usd,
    contribution_margin_usd,
    ROUND(contribution_margin_usd / NULLIF(net_revenue_usd, 0), 4) AS contribution_margin_pct,
    is_ramadan
FROM validated
WHERE duplicate_rank = 1;

ALTER TABLE urbancart.orders_clean ADD PRIMARY KEY (order_id);
CREATE INDEX idx_orders_clean_date ON urbancart.orders_clean(order_date);
CREATE INDEX idx_orders_clean_city ON urbancart.orders_clean(city);
CREATE INDEX idx_orders_clean_customer ON urbancart.orders_clean(customer_id);

COMMIT;

-- Data-quality audit: all values should be zero after cleaning.
SELECT
  COUNT(*) FILTER (WHERE order_id IS NULL) AS null_order_ids,
  COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_ids,
  COUNT(*) FILTER (WHERE delivery_minutes < 0) AS negative_delivery_times,
  COUNT(*) FILTER (WHERE customer_rating NOT BETWEEN 1 AND 5) AS invalid_ratings
FROM urbancart.orders_clean;
