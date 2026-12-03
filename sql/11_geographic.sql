-- =============================================================================
-- 11_geographic.sql  |  Geographic performance
-- Geography is the CUSTOMER's state/city unless a query says otherwise.
-- geolocation_zip has one row per zip prefix (raw file collapsed), so joining
-- it can never multiply rows.
-- =============================================================================
SET search_path TO olist;

-- @query Q11_01: State performance league table
SELECT customer_state,
       COUNT(*)                                          AS orders,
       COUNT(DISTINCT customer_unique_id)                AS customers,
       ROUND(SUM(product_revenue), 2)                    AS revenue,
       ROUND(100.0 * SUM(product_revenue) / SUM(SUM(product_revenue)) OVER (), 2) AS pct_of_revenue,
       ROUND(SUM(product_revenue) / COUNT(*), 2)         AS aov,
       ROUND(100.0 * SUM(freight_value) / SUM(product_revenue), 2) AS freight_pct_of_price,
       RANK() OVER (ORDER BY SUM(product_revenue) DESC)  AS revenue_rank
FROM   v_order_summary
WHERE  is_sale AND has_items
GROUP  BY customer_state
ORDER  BY revenue DESC;

-- @query Q11_02: Macro-regions - revenue, delivery and satisfaction (CASE maps states to IBGE regions)
SELECT CASE WHEN customer_state IN ('SP','RJ','MG','ES')                          THEN 'Southeast'
            WHEN customer_state IN ('PR','SC','RS')                               THEN 'South'
            WHEN customer_state IN ('DF','GO','MT','MS')                          THEN 'Central-West'
            WHEN customer_state IN ('BA','SE','AL','PE','PB','RN','CE','PI','MA') THEN 'Northeast'
            ELSE 'North' END                                              AS region,
       COUNT(*)                                                           AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)                 AS pct_of_orders,
       ROUND(SUM(product_revenue), 2)                                     AS revenue,
       ROUND(AVG(delivery_days)::numeric, 2)                              AS avg_delivery_days,
       ROUND(100.0 * AVG((delay_days > 0)::int), 2)                       AS late_rate_pct,
       ROUND(AVG(review_score), 3)                                        AS avg_review,
       ROUND(AVG(freight_value), 2)                                       AS avg_freight_per_order
FROM   v_order_summary
WHERE  is_sale AND has_items
GROUP  BY 1
ORDER  BY revenue DESC;

-- @query Q11_03: Top 3 cities per state by revenue, using DENSE_RANK inside a subquery (large states only)
SELECT customer_state, city_rank, customer_city, revenue, orders
FROM  (SELECT customer_state, customer_city,
              ROUND(SUM(product_revenue), 2) AS revenue, COUNT(*) AS orders,
              DENSE_RANK() OVER (PARTITION BY customer_state ORDER BY SUM(product_revenue) DESC) AS city_rank
       FROM   v_order_summary
       WHERE  is_sale AND has_items
       GROUP  BY customer_state, customer_city) c
WHERE  city_rank <= 3
  AND  customer_state IN (SELECT customer_state FROM v_order_summary WHERE is_sale GROUP BY 1 HAVING COUNT(*) >= 3000)
ORDER  BY customer_state, city_rank;

-- @query Q11_04: Top 15 cities nationally with map coordinates (LEFT JOIN to geolocation keeps cities without coordinates)
-- Customer zip prefix is aggregated to the most common prefix per city for the lookup.
WITH city_rev AS (
    SELECT customer_state, customer_city, SUM(product_revenue) AS revenue, COUNT(*) AS orders
    FROM   v_order_summary WHERE is_sale AND has_items GROUP BY customer_state, customer_city
), city_zip AS (
    SELECT customer_state, customer_city,
           MODE() WITHIN GROUP (ORDER BY customer_zip_code_prefix) AS typical_zip
    FROM   customers GROUP BY customer_state, customer_city
)
SELECT r.customer_state, r.customer_city, ROUND(r.revenue, 2) AS revenue, r.orders,
       g.geolocation_lat AS lat, g.geolocation_lng AS lng
FROM   city_rev r
JOIN   city_zip z USING (customer_state, customer_city)
LEFT   JOIN geolocation_zip g ON g.geolocation_zip_code_prefix = z.typical_zip
ORDER  BY r.revenue DESC
LIMIT  15;

-- @query Q11_05: Geolocation coverage - revenue sitting in zip prefixes with NO geolocation record (anti-join)
SELECT COUNT(DISTINCT c.customer_zip_code_prefix)                      AS zip_prefixes_without_geo,
       COUNT(DISTINCT o.order_id)                                      AS affected_orders,
       ROUND(SUM(o.product_revenue), 2)                                AS affected_revenue,
       ROUND(100.0 * SUM(o.product_revenue) / (SELECT SUM(product_revenue) FROM v_order_summary WHERE is_sale), 3) AS pct_of_revenue
FROM   v_order_summary o
JOIN   customers c ON c.customer_id = o.customer_id
LEFT   JOIN geolocation_zip g ON g.geolocation_zip_code_prefix = c.customer_zip_code_prefix
WHERE  o.is_sale AND g.geolocation_zip_code_prefix IS NULL;
