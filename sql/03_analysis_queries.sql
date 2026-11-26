-- 1. Executive monthly trend with year-over-year growth.
WITH monthly AS (
  SELECT order_month, COUNT(*) AS orders,
         SUM(net_revenue_usd) FILTER (WHERE order_status='Delivered') AS revenue,
         SUM(contribution_margin_usd) AS contribution_margin
  FROM urbancart.orders_clean GROUP BY 1
)
SELECT *, ROUND(100.0 * (revenue / NULLIF(LAG(revenue,12) OVER (ORDER BY order_month),0) - 1), 1) AS revenue_yoy_pct
FROM monthly ORDER BY order_month;

-- 2. City scorecard: commercial and operational performance.
SELECT city, COUNT(*) AS orders,
       ROUND(SUM(net_revenue_usd) FILTER (WHERE order_status='Delivered'),2) AS revenue,
       ROUND(AVG(net_revenue_usd) FILTER (WHERE order_status='Delivered'),2) AS avg_order_value,
       ROUND(100.0*AVG((order_status='Cancelled')::int),2) AS cancellation_rate_pct,
       ROUND(100.0*AVG(on_time_delivery::int) FILTER (WHERE order_status='Delivered'),2) AS on_time_rate_pct,
       ROUND(AVG(customer_rating),2) AS avg_rating,
       ROUND(SUM(contribution_margin_usd),2) AS contribution_margin
FROM urbancart.orders_clean GROUP BY city ORDER BY revenue DESC;

-- 3. Promotion incrementality proxy: compare promoted and non-promoted orders by segment.
SELECT customer_segment, used_promotion, COUNT(*) AS orders,
       ROUND(AVG(net_revenue_usd) FILTER (WHERE order_status='Delivered'),2) AS avg_order_value,
       ROUND(AVG(contribution_margin_usd),2) AS avg_contribution_margin,
       ROUND(100.0*AVG((order_status='Cancelled')::int),2) AS cancellation_rate_pct
FROM urbancart.orders_clean GROUP BY 1,2 ORDER BY 1,2;

-- 4. Delivery delay drivers.
SELECT traffic_level, weather_condition, demand_period, COUNT(*) AS orders,
       ROUND(AVG(delivery_minutes),1) AS avg_delivery_minutes,
       ROUND(100.0*AVG(on_time_delivery::int) FILTER (WHERE order_status='Delivered'),1) AS on_time_rate_pct,
       ROUND(AVG(customer_rating),2) AS avg_rating
FROM urbancart.orders_clean WHERE delivery_minutes IS NOT NULL
GROUP BY 1,2,3 HAVING COUNT(*) >= 50 ORDER BY avg_delivery_minutes DESC;

-- 5. Customer cohort retention by acquisition month.
WITH first_order AS (
  SELECT customer_id, DATE_TRUNC('month', MIN(order_date))::date AS cohort_month FROM urbancart.orders_clean GROUP BY 1
), activity AS (
  SELECT DISTINCT o.customer_id, f.cohort_month, o.order_month,
         ((DATE_PART('year',o.order_month)-DATE_PART('year',f.cohort_month))*12 + DATE_PART('month',o.order_month)-DATE_PART('month',f.cohort_month))::int AS month_number
  FROM urbancart.orders_clean o JOIN first_order f USING(customer_id)
), sizes AS (
  SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size FROM activity WHERE month_number=0 GROUP BY 1
)
SELECT a.cohort_month, a.month_number, COUNT(DISTINCT a.customer_id) AS active_customers,
       ROUND(100.0*COUNT(DISTINCT a.customer_id)/s.cohort_size,1) AS retention_pct
FROM activity a JOIN sizes s USING(cohort_month)
GROUP BY 1,2,s.cohort_size ORDER BY 1,2;

-- 6. Pareto ranking of product categories by contribution margin.
WITH category_profit AS (
 SELECT primary_category, SUM(contribution_margin_usd) AS margin FROM urbancart.orders_clean GROUP BY 1
)
SELECT primary_category, ROUND(margin,2) AS margin,
       ROUND(100.0*margin/SUM(margin) OVER(),1) AS share_pct,
       ROUND(100.0*SUM(margin) OVER(ORDER BY margin DESC)/SUM(margin) OVER(),1) AS cumulative_share_pct
FROM category_profit ORDER BY margin DESC;
