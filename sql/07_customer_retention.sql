-- =============================================================================
-- 07_customer_retention.sql  |  Customer behaviour and repeat purchase
-- customer_id is created PER ORDER; the real person is customer_unique_id.
-- Every query below counts customers by customer_unique_id.
-- =============================================================================
SET search_path TO olist;

-- @query Q07_01: customer_id vs customer_unique_id - how many "customers" are really the same person?
SELECT COUNT(*)                                       AS customer_id_records,
       COUNT(DISTINCT customer_unique_id)             AS real_customers,
       COUNT(*) - COUNT(DISTINCT customer_unique_id)  AS records_that_are_repeat_identities,
       (SELECT COUNT(*) FROM (SELECT customer_unique_id FROM customers
                              GROUP BY customer_unique_id HAVING COUNT(*) > 1) x) AS persons_with_multiple_ids
FROM   customers;

-- @query Q07_02: One-time vs repeat customers (sale orders only)
SELECT CASE WHEN is_repeat THEN 'Repeat (2+ orders)' ELSE 'One-time' END AS customer_type,
       COUNT(*)                                               AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)     AS pct_of_customers,
       SUM(orders)                                            AS orders,
       ROUND(100.0 * SUM(orders) / SUM(SUM(orders)) OVER (), 2) AS pct_of_orders,
       ROUND(SUM(product_revenue), 2)                         AS revenue,
       ROUND(100.0 * SUM(product_revenue) / SUM(SUM(product_revenue)) OVER (), 2) AS pct_of_revenue
FROM   v_customer_summary
GROUP  BY is_repeat
ORDER  BY is_repeat;

-- @query Q07_03: Purchase-frequency distribution
SELECT LEAST(orders, 5)                         AS orders_per_customer_capped_at_5,
       COUNT(*)                                 AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3) AS pct_of_customers
FROM   v_customer_summary
GROUP  BY 1
ORDER  BY 1;

-- @query Q07_04: How long until a repeat buyer comes back? (days between 1st and 2nd order)
-- ROW_NUMBER numbers each customer's sale orders chronologically; the first two are pivoted into one row.
WITH ranked AS (
    SELECT customer_unique_id, order_purchase_timestamp,
           ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp) AS order_seq
    FROM   v_order_summary
    WHERE  is_sale
), gaps AS (
    SELECT customer_unique_id,
           EXTRACT(EPOCH FROM (MAX(order_purchase_timestamp) FILTER (WHERE order_seq = 2)
                             - MAX(order_purchase_timestamp) FILTER (WHERE order_seq = 1))) / 86400.0 AS gap_days
    FROM   ranked
    WHERE  order_seq <= 2
    GROUP  BY customer_unique_id
    HAVING COUNT(*) = 2
)
SELECT COUNT(*)                                                      AS repeat_customers,
       ROUND(AVG(gap_days)::numeric, 1)                              AS avg_gap_days,
       ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY gap_days)::numeric, 1) AS median_gap_days,
       COUNT(*) FILTER (WHERE gap_days < 1)                          AS second_order_same_day,
       ROUND(100.0 * COUNT(*) FILTER (WHERE gap_days <= 30) / COUNT(*), 1) AS pct_within_30_days
FROM   gaps;

-- @query Q07_05: Monthly cohort retention - % of each first-purchase cohort ordering again k months later
-- Cohort = month of a customer's first sale order. Offset = whole months since the cohort month.
WITH orders_m AS (
    SELECT customer_unique_id, DATE_TRUNC('month', order_purchase_timestamp)::date AS order_month
    FROM   v_order_summary WHERE is_sale
), cohort AS (
    SELECT customer_unique_id, MIN(order_month) AS cohort_month FROM orders_m GROUP BY customer_unique_id
), activity AS (
    SELECT c.cohort_month,
           (EXTRACT(YEAR FROM o.order_month) * 12 + EXTRACT(MONTH FROM o.order_month))
         - (EXTRACT(YEAR FROM c.cohort_month) * 12 + EXTRACT(MONTH FROM c.cohort_month)) AS month_offset,
           COUNT(DISTINCT o.customer_unique_id) AS active_customers
    FROM   orders_m o JOIN cohort c USING (customer_unique_id)
    GROUP  BY 1, 2
)
SELECT TO_CHAR(a.cohort_month, 'YYYY-MM')                    AS cohort,
       s.active_customers                                    AS cohort_size,
       a.month_offset::int                                   AS month_offset,
       a.active_customers,
       ROUND(100.0 * a.active_customers / s.active_customers, 2) AS retention_pct
FROM   activity a
JOIN   activity s ON s.cohort_month = a.cohort_month AND s.month_offset = 0
WHERE  a.month_offset BETWEEN 1 AND 6
  AND  a.cohort_month BETWEEN DATE '2017-01-01' AND DATE '2018-02-01'
ORDER  BY a.cohort_month, a.month_offset;

-- @query Q07_06: Customer concentration - revenue share of each customer decile (NTILE)
-- Because 97% buy once, concentration mostly reflects basket size, not loyalty.
WITH deciles AS (
    SELECT customer_unique_id, product_revenue,
           NTILE(10) OVER (ORDER BY product_revenue DESC, customer_unique_id) AS decile
    FROM   v_customer_summary
)
SELECT decile, COUNT(*) AS customers,
       ROUND(SUM(product_revenue), 2) AS revenue,
       ROUND(100.0 * SUM(product_revenue) / SUM(SUM(product_revenue)) OVER (), 2) AS pct_of_revenue,
       ROUND(100.0 * SUM(SUM(product_revenue)) OVER (ORDER BY decile) / SUM(SUM(product_revenue)) OVER (), 2) AS cumulative_pct
FROM   deciles
GROUP  BY decile
ORDER  BY decile;

-- @query Q07_07: Customers and repeat rate by state (HAVING removes tiny states from the repeat-rate ranking)
SELECT customer_state,
       COUNT(*)                                        AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_customers,
       ROUND(100.0 * AVG(is_repeat::int), 2)           AS repeat_rate_pct,
       ROUND(SUM(product_revenue), 2)                  AS revenue,
       RANK() OVER (ORDER BY SUM(product_revenue) DESC) AS revenue_rank
FROM   v_customer_summary
GROUP  BY customer_state
HAVING COUNT(*) >= 100
ORDER  BY revenue DESC;

-- @query Q07_08: Which categories do repeat customers' FIRST orders come from? (acquisition categories)
-- Subquery flags repeat customers; first-order items are isolated with DISTINCT ON.
WITH first_orders AS (
    SELECT DISTINCT ON (customer_unique_id) customer_unique_id, order_id
    FROM   v_order_summary WHERE is_sale
    ORDER  BY customer_unique_id, order_purchase_timestamp
)
SELECT i.category,
       COUNT(DISTINCT f.customer_unique_id)                              AS first_order_customers,
       ROUND(100.0 * COUNT(DISTINCT f.customer_unique_id) FILTER (WHERE cs.is_repeat)
             / COUNT(DISTINCT f.customer_unique_id), 2)                  AS repeat_rate_pct
FROM   first_orders f
JOIN   v_order_items_enriched i ON i.order_id = f.order_id
JOIN   v_customer_summary cs    ON cs.customer_unique_id = f.customer_unique_id
GROUP  BY i.category
HAVING COUNT(DISTINCT f.customer_unique_id) >= 500
ORDER  BY repeat_rate_pct DESC;
