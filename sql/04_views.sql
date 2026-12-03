-- =============================================================================
-- 04_views.sql  |  Reusable analytical views (each at ONE explicit grain)
--
--   v_order_review_latest   1 row / order  latest review only
--   v_order_summary         1 row / order  items + payments + review + delivery measures
--   v_order_items_enriched  1 row / item   English category, seller, order context
--   v_customer_summary      1 row / real customer (customer_unique_id), sale orders only
--   v_monthly_kpis          1 row / purchase month
--   v_category_performance  1 row / category
--   v_seller_performance    1 row / seller
--
-- Business rules (mirrored exactly in src/analysis.py):
--   * Sale order   = status NOT IN ('canceled','unavailable')
--   * Revenue      = SUM(price) of items on sale orders (freight reported separately)
--   * Late         = delivered CALENDAR DATE > estimated date (estimate is stored at 00:00)
--   * Delivery KPIs use status='delivered' orders that have a customer-delivery timestamp
--   * One review per order = the most recently answered review
-- =============================================================================
SET search_path TO olist;

CREATE OR REPLACE VIEW v_order_review_latest AS
SELECT DISTINCT ON (order_id)
       order_id, review_score, review_creation_date, review_answer_timestamp
FROM   order_reviews
ORDER  BY order_id, review_answer_timestamp DESC, review_creation_date DESC, review_id DESC;

CREATE OR REPLACE VIEW v_order_summary AS
WITH item_totals AS (          -- aggregate items to order grain BEFORE joining
    SELECT order_id,
           COUNT(*)                   AS n_items,
           COUNT(DISTINCT product_id) AS n_distinct_products,
           COUNT(DISTINCT seller_id)  AS n_sellers,
           SUM(price)                 AS product_revenue,
           SUM(freight_value)         AS freight_value
    FROM   order_items
    GROUP  BY order_id
), pay_totals AS (             -- aggregate payments to order grain
    SELECT order_id,
           SUM(payment_value)              AS payment_value,
           COUNT(*)                        AS n_payment_rows,
           MAX(payment_installments)       AS max_installments,
           COUNT(DISTINCT payment_type)    AS n_payment_types
    FROM   order_payments
    GROUP  BY order_id
), primary_pay AS (            -- payment method carrying the largest value
    SELECT DISTINCT ON (order_id) order_id, payment_type AS primary_payment_type
    FROM   order_payments
    ORDER  BY order_id, payment_value DESC, payment_sequential
)
SELECT o.order_id,
       o.customer_id,
       c.customer_unique_id,
       c.customer_state,
       c.customer_city,
       o.order_status,
       o.order_purchase_timestamp,
       o.order_approved_at,
       o.order_delivered_carrier_date,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       TO_CHAR(o.order_purchase_timestamp, 'YYYY-MM')                      AS purchase_month,
       (o.order_status NOT IN ('canceled', 'unavailable'))                 AS is_sale,
       COALESCE(i.n_items, 0)                                              AS n_items,
       COALESCE(i.n_distinct_products, 0)                                  AS n_distinct_products,
       COALESCE(i.n_sellers, 0)                                            AS n_sellers,
       COALESCE(i.product_revenue, 0)                                      AS product_revenue,
       COALESCE(i.freight_value, 0)                                        AS freight_value,
       COALESCE(i.product_revenue, 0) + COALESCE(i.freight_value, 0)       AS order_value,
       (i.order_id IS NOT NULL)                                            AS has_items,
       p.payment_value, p.n_payment_rows, p.max_installments, p.n_payment_types,
       pp.primary_payment_type,
       r.review_score,
       -- delivery measures: NULL unless the order is delivered AND has a customer timestamp
       (o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL) AS has_delivery_metrics,
       CASE WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
            THEN EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400.0 END AS delivery_days,
       CASE WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
            THEN EXTRACT(EPOCH FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp)) / 86400.0 END AS estimated_days,
       CASE WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
            THEN o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date END                 AS delay_days,
       (o.order_delivered_carrier_date < o.order_purchase_timestamp
        OR o.order_delivered_customer_date < o.order_delivered_carrier_date)                                      AS timestamp_anomaly
FROM   orders o
JOIN   customers c           ON c.customer_id = o.customer_id
LEFT   JOIN item_totals i    ON i.order_id = o.order_id
LEFT   JOIN pay_totals  p    ON p.order_id = o.order_id
LEFT   JOIN primary_pay pp   ON pp.order_id = o.order_id
LEFT   JOIN v_order_review_latest r ON r.order_id = o.order_id;

CREATE OR REPLACE VIEW v_order_items_enriched AS
SELECT oi.order_id, oi.order_item_id, oi.product_id, oi.seller_id, oi.price, oi.freight_value,
       oi.price + oi.freight_value                                   AS item_value,
       COALESCE(t.product_category_name_english, 'unknown')          AS category,
       s.seller_state, s.seller_city,
       os.customer_unique_id, os.customer_state, os.customer_city, os.order_status, os.is_sale,
       os.purchase_month, os.order_purchase_timestamp,
       os.review_score, os.delivery_days, os.delay_days,
       (os.delay_days > 0) AS is_late
FROM   order_items oi
JOIN   v_order_summary os        ON os.order_id = oi.order_id
JOIN   products p                ON p.product_id = oi.product_id
LEFT   JOIN product_category_translation t ON t.product_category_name = p.product_category_name
JOIN   sellers s                 ON s.seller_id = oi.seller_id;

CREATE OR REPLACE VIEW v_customer_summary AS
SELECT customer_unique_id,
       COUNT(DISTINCT order_id)                     AS orders,
       MIN(order_purchase_timestamp)                AS first_order,
       MAX(order_purchase_timestamp)                AS last_order,
       SUM(product_revenue)                         AS product_revenue,
       (COUNT(DISTINCT order_id) > 1)               AS is_repeat,
       (ARRAY_AGG(customer_state ORDER BY order_purchase_timestamp DESC))[1] AS customer_state
FROM   v_order_summary
WHERE  is_sale
GROUP  BY customer_unique_id;

CREATE OR REPLACE VIEW v_monthly_kpis AS
SELECT purchase_month,
       COUNT(*)                                   AS orders,
       SUM(product_revenue)                       AS product_revenue,
       SUM(freight_value)                         AS freight,
       SUM(n_items)                               AS items,
       COUNT(DISTINCT customer_unique_id)         AS customers,
       ROUND(SUM(product_revenue) / COUNT(*), 2)  AS aov,
       (purchase_month BETWEEN '2017-01' AND '2018-08') AS is_full_month
FROM   v_order_summary
WHERE  is_sale AND has_items
GROUP  BY purchase_month;

CREATE OR REPLACE VIEW v_category_performance AS
WITH cat AS (
    SELECT category,
           SUM(price)                      AS revenue,
           SUM(freight_value)              AS freight,
           COUNT(*)                        AS items,
           COUNT(DISTINCT order_id)        AS orders,
           AVG(price)                      AS avg_price
    FROM   v_order_items_enriched
    WHERE  is_sale
    GROUP  BY category
), rev AS (                    -- one review per (order, category) so multi-item orders count once
    SELECT category, AVG(review_score) AS avg_review, COUNT(*) AS reviewed_orders
    FROM  (SELECT DISTINCT order_id, category, review_score
           FROM   v_order_items_enriched
           WHERE  is_sale AND review_score IS NOT NULL) d
    GROUP  BY category
)
SELECT cat.*,
       cat.revenue / SUM(cat.revenue) OVER ()                         AS revenue_share,
       SUM(cat.revenue) OVER (ORDER BY cat.revenue DESC) / SUM(cat.revenue) OVER () AS cumulative_revenue_share,
       cat.freight / cat.revenue                                      AS freight_to_price_ratio,
       rev.avg_review, rev.reviewed_orders
FROM   cat LEFT JOIN rev USING (category);

CREATE OR REPLACE VIEW v_seller_performance AS
WITH s AS (
    SELECT seller_id, MAX(seller_state) AS seller_state,
           SUM(price) AS revenue, COUNT(*) AS items, COUNT(DISTINCT order_id) AS orders
    FROM   v_order_items_enriched WHERE is_sale GROUP BY seller_id
), rv AS (
    SELECT seller_id, AVG(review_score) AS avg_review
    FROM  (SELECT DISTINCT order_id, seller_id, review_score FROM v_order_items_enriched
           WHERE is_sale AND review_score IS NOT NULL) d GROUP BY seller_id
), lt AS (
    SELECT seller_id, AVG((delay_days > 0)::int) AS late_rate
    FROM  (SELECT DISTINCT order_id, seller_id, delay_days FROM v_order_items_enriched
           WHERE is_sale AND delay_days IS NOT NULL) d GROUP BY seller_id
)
SELECT s.*, rv.avg_review, lt.late_rate,
       s.revenue / SUM(s.revenue) OVER ()                                   AS revenue_share,
       RANK() OVER (ORDER BY s.revenue DESC)                                AS revenue_rank
FROM   s LEFT JOIN rv USING (seller_id) LEFT JOIN lt USING (seller_id);
