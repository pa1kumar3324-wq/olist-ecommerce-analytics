-- =============================================================================
-- 05_revenue_and_monthly.sql  |  Revenue and monthly performance
-- Metric definitions: see header of 04_views.sql. Revenue = product price only.
-- =============================================================================
SET search_path TO olist;

-- @query Q05_01: Headline KPIs - how big is the business?
-- Items are aggregated per order first, payments per order, so no join multiplication.
WITH sale_orders AS (
    SELECT * FROM v_order_summary WHERE is_sale
)
SELECT COUNT(*)                                                         AS sale_orders,
       (SELECT COUNT(*) FROM orders)                                    AS total_orders_placed,
       ROUND(SUM(product_revenue), 2)                                   AS product_revenue,
       ROUND(SUM(freight_value), 2)                                     AS freight_revenue,
       ROUND(SUM(order_value), 2)                                       AS total_order_value,
       ROUND(SUM(payment_value), 2)                                     AS total_payment_value,
       SUM(n_items)                                                     AS items_sold,
       ROUND(SUM(product_revenue) / COUNT(*) FILTER (WHERE has_items), 2) AS aov_product,
       ROUND(SUM(order_value)     / COUNT(*) FILTER (WHERE has_items), 2) AS aov_incl_freight,
       ROUND(SUM(n_items)::numeric / COUNT(*) FILTER (WHERE has_items), 4) AS items_per_order,
       COUNT(DISTINCT customer_unique_id)                               AS unique_customers,
       (SELECT COUNT(DISTINCT seller_id)  FROM v_order_items_enriched WHERE is_sale) AS unique_sellers,
       (SELECT COUNT(DISTINCT product_id) FROM v_order_items_enriched WHERE is_sale) AS unique_products,
       (SELECT ROUND(AVG(review_score), 4) FROM v_order_summary)        AS avg_review_score,
       (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*), 4) FROM orders) AS cancellation_rate_pct
FROM sale_orders;

-- @query Q05_02: Monthly revenue, orders, AOV with MoM growth, running total and 3-month average
-- Window functions: LAG for growth, SUM OVER for running total, AVG with ROWS frame for smoothing.
-- Growth is blanked for months adjacent to incomplete periods (partial months are not declines).
WITH monthly AS (
    SELECT purchase_month,
           COUNT(*)                         AS orders,
           SUM(product_revenue)             AS revenue,
           SUM(product_revenue) / COUNT(*)  AS aov,
           (purchase_month BETWEEN '2017-01' AND '2018-08') AS is_full_month
    FROM   v_order_summary
    WHERE  is_sale AND has_items
    GROUP  BY purchase_month
)
SELECT purchase_month, orders, ROUND(revenue, 2) AS revenue, ROUND(aov, 2) AS aov, is_full_month,
       CASE WHEN is_full_month AND LAG(is_full_month) OVER w
            THEN ROUND(100.0 * (revenue / LAG(revenue) OVER w - 1), 2) END         AS mom_growth_pct,
       ROUND(SUM(revenue) OVER (ORDER BY purchase_month), 2)                         AS cumulative_revenue,
       ROUND(AVG(revenue) OVER (ORDER BY purchase_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS revenue_3m_avg
FROM   monthly
WINDOW w AS (ORDER BY purchase_month)
ORDER  BY purchase_month;

-- @query Q05_03: Like-for-like year-over-year, Jan-Aug 2018 vs Jan-Aug 2017
-- Conditional aggregation (FILTER) pivots the two years side by side; only these 8 months are complete in both years.
SELECT SUBSTRING(purchase_month FROM 6 FOR 2)                              AS month_num,
       COUNT(*) FILTER (WHERE purchase_month LIKE '2017-%')                AS orders_2017,
       COUNT(*) FILTER (WHERE purchase_month LIKE '2018-%')                AS orders_2018,
       ROUND(SUM(product_revenue) FILTER (WHERE purchase_month LIKE '2017-%'), 2) AS revenue_2017,
       ROUND(SUM(product_revenue) FILTER (WHERE purchase_month LIKE '2018-%'), 2) AS revenue_2018,
       ROUND(100.0 * (SUM(product_revenue) FILTER (WHERE purchase_month LIKE '2018-%')
                    / SUM(product_revenue) FILTER (WHERE purchase_month LIKE '2017-%') - 1), 1) AS revenue_yoy_pct
FROM   v_order_summary
WHERE  is_sale AND has_items
  AND  SUBSTRING(purchase_month FROM 6 FOR 2) BETWEEN '01' AND '08'
  AND  SUBSTRING(purchase_month FROM 1 FOR 4) IN ('2017', '2018')
GROUP  BY ROLLUP (SUBSTRING(purchase_month FROM 6 FOR 2))
ORDER  BY month_num NULLS LAST;

-- @query Q05_04: When do customers buy? Weekday and hour-of-day pattern (full months only)
-- Date/time functions: EXTRACT(ISODOW/HOUR). Helps schedule campaigns and customer-support staffing.
SELECT EXTRACT(ISODOW FROM order_purchase_timestamp)::int  AS iso_weekday,
       TO_CHAR(order_purchase_timestamp, 'Dy')             AS weekday,
       COUNT(*)                                            AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_of_orders,
       ROUND(SUM(product_revenue), 2)                      AS revenue
FROM   v_order_summary
WHERE  is_sale AND has_items AND purchase_month BETWEEN '2017-01' AND '2018-08'
GROUP  BY 1, 2
ORDER  BY 1;

-- @query Q05_05: Peak sales days - ranked with RANK()
-- Identifies campaign-type spikes. Expect Black Friday (2017-11-24) to dominate.
SELECT *
FROM  (SELECT order_purchase_timestamp::date AS order_date,
              COUNT(*)                       AS orders,
              ROUND(SUM(product_revenue), 2) AS revenue,
              RANK() OVER (ORDER BY COUNT(*) DESC) AS orders_rank
       FROM   v_order_summary
       WHERE  is_sale AND has_items
       GROUP  BY 1) d
WHERE orders_rank <= 10
ORDER BY orders_rank;

-- @query Q05_06: Order status mix - how many placed orders never become sales?
-- Window total gives each status its share of all orders.
SELECT order_status,
       COUNT(*)                                            AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3)  AS pct_of_orders,
       COUNT(*) FILTER (WHERE has_items)                   AS orders_with_items,
       ROUND(SUM(product_revenue), 2)                      AS product_value
FROM   v_order_summary
GROUP  BY order_status
ORDER  BY orders DESC;
