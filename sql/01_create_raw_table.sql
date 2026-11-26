-- PostgreSQL 15+
CREATE SCHEMA IF NOT EXISTS urbancart;

DROP TABLE IF EXISTS urbancart.orders_raw;
CREATE TABLE urbancart.orders_raw (
    order_id TEXT, order_timestamp TEXT, customer_id TEXT, customer_segment TEXT,
    loyalty_score TEXT, is_new_customer TEXT, city TEXT, country TEXT,
    sales_channel TEXT, device_os TEXT, primary_category TEXT, items_count TEXT,
    gross_merchandise_value_usd TEXT, promo_code TEXT, discount_usd TEXT,
    delivery_fee_usd TEXT, net_revenue_usd TEXT, payment_method TEXT,
    traffic_level TEXT, weather_condition TEXT, delivery_minutes TEXT,
    substituted_items TEXT, order_status TEXT, cancellation_reason TEXT,
    on_time_delivery TEXT, customer_rating TEXT, cogs_usd TEXT,
    fulfillment_cost_usd TEXT, delivery_cost_usd TEXT, refund_usd TEXT,
    contribution_margin_usd TEXT, is_ramadan TEXT
);

-- Run from psql and adjust the path if needed:
-- \copy urbancart.orders_raw FROM 'data/raw/gcc_grocery_delivery_orders_raw.csv' CSV HEADER;
