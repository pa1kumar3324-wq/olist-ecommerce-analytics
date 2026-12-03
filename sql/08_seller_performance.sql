-- =============================================================================
-- 08_seller_performance.sql  |  Marketplace supply side
-- Seller metrics use one row per (order, seller) for reviews and lateness so an
-- order with several items from one seller is not counted several times.
-- =============================================================================
SET search_path TO olist;

-- @query Q08_01: Top 15 sellers by revenue - with share, rating and late rate
SELECT RANK() OVER (ORDER BY revenue DESC)   AS revenue_rank,
       seller_id, seller_state, ROUND(revenue, 2) AS revenue, orders,
       ROUND(100 * revenue_share, 2)         AS revenue_share_pct,
       ROUND(avg_review, 2)                  AS avg_review,
       ROUND(100 * late_rate, 1)             AS late_rate_pct
FROM   v_seller_performance
ORDER  BY revenue DESC
LIMIT  15;

-- @query Q08_02: Seller concentration by decile (NTILE) - how dependent is the marketplace on a few sellers?
WITH deciles AS (
    SELECT seller_id, revenue, NTILE(10) OVER (ORDER BY revenue DESC, seller_id) AS decile
    FROM   v_seller_performance
)
SELECT decile, COUNT(*) AS sellers, ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2)                      AS pct_of_revenue,
       ROUND(100.0 * SUM(SUM(revenue)) OVER (ORDER BY decile) / SUM(SUM(revenue)) OVER (), 2) AS cumulative_pct
FROM   deciles
GROUP  BY decile
ORDER  BY decile;

-- @query Q08_03: Sellers needing intervention - material revenue but poor service
-- Revenue >= R$20k (HAVING-style materiality), rating < 3.5 OR late rate > 15%, minimum 50 orders for reliability.
SELECT seller_id, seller_state, ROUND(revenue, 2) AS revenue, orders,
       ROUND(avg_review, 2) AS avg_review, ROUND(100 * late_rate, 1) AS late_rate_pct,
       CASE WHEN avg_review < 3.5 AND late_rate > 0.15 THEN 'Both rating and delivery'
            WHEN avg_review < 3.5                      THEN 'Rating'
            ELSE 'Delivery' END AS issue
FROM   v_seller_performance
WHERE  revenue >= 20000 AND orders >= 50
  AND  (avg_review < 3.5 OR late_rate > 0.15)
ORDER  BY revenue DESC;

-- @query Q08_04: Supply vs demand by state - where are sellers located vs where is revenue earned?
-- Two CTEs at different grains (sellers vs customer revenue) are combined by state, never joined row-to-row.
WITH supply AS (
    SELECT seller_state AS state, COUNT(*) AS sellers FROM sellers GROUP BY seller_state
), demand AS (
    SELECT customer_state AS state, SUM(product_revenue) AS revenue
    FROM   v_order_summary WHERE is_sale AND has_items GROUP BY customer_state
)
SELECT d.state,
       COALESCE(s.sellers, 0)                                  AS sellers,
       ROUND(100.0 * COALESCE(s.sellers, 0) / SUM(s.sellers) OVER (), 2) AS pct_of_sellers,
       ROUND(d.revenue, 2)                                     AS customer_revenue,
       ROUND(100.0 * d.revenue / SUM(d.revenue) OVER (), 2)    AS pct_of_revenue,
       ROUND(d.revenue / NULLIF(s.sellers, 0), 2)              AS revenue_per_local_seller
FROM   demand d LEFT JOIN supply s USING (state)
ORDER  BY d.revenue DESC;

-- @query Q08_05: Same-state vs cross-state fulfilment - does distance explain slow delivery?
-- One row per order is guaranteed by restricting to single-seller orders (n_sellers = 1).
SELECT CASE WHEN i.seller_state = os.customer_state THEN 'Same state' ELSE 'Cross-state' END AS fulfilment,
       COUNT(*)                                        AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders,
       ROUND(AVG(os.delivery_days)::numeric, 2)        AS avg_delivery_days,
       ROUND(100.0 * AVG((os.delay_days > 0)::int), 2) AS late_rate_pct,
       ROUND(AVG(os.review_score), 3)                  AS avg_review,
       ROUND(AVG(os.freight_value / NULLIF(os.product_revenue, 0)) * 100, 1) AS avg_freight_pct_of_price
FROM   v_order_summary os
JOIN  (SELECT DISTINCT order_id, seller_state FROM v_order_items_enriched) i ON i.order_id = os.order_id
WHERE  os.is_sale AND os.n_sellers = 1 AND os.has_delivery_metrics
GROUP  BY 1
ORDER  BY 1;
