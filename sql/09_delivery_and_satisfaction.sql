-- =============================================================================
-- 09_delivery_and_satisfaction.sql  |  Logistics and customer satisfaction
-- Delivery KPIs: orders with status = 'delivered' AND a customer-delivery timestamp.
-- Missing timestamps are NOT imputed; they are excluded and counted separately.
-- Late = delivered calendar date > estimated date. Review = latest review per order.
-- Reviews/delay relationships are ASSOCIATIONS, not proof of causation.
-- =============================================================================
SET search_path TO olist;

-- @query Q09_01: Delivery performance headline (avg, median, p90, late rates, estimate accuracy)
SELECT COUNT(*)                                                           AS delivered_orders_measured,
       (SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL) AS excluded_missing_timestamp,
       ROUND(AVG(delivery_days)::numeric, 3)                              AS avg_delivery_days,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY delivery_days))::numeric, 3)  AS median_delivery_days,
       ROUND((PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY delivery_days))::numeric, 3)  AS p90_delivery_days,
       ROUND(AVG(estimated_days)::numeric, 3)                             AS avg_estimated_days,
       ROUND(100.0 * AVG((delay_days > 0)::int), 3)                       AS late_rate_pct_calendar_date,
       ROUND(100.0 * AVG((order_delivered_customer_date > order_estimated_delivery_date)::int), 3) AS late_rate_pct_strict_timestamp,
       ROUND(AVG(delay_days) FILTER (WHERE delay_days > 0), 3)            AS avg_days_late_when_late,
       ROUND(100.0 * COUNT(*) FILTER (WHERE delay_days >= 8) / COUNT(*) FILTER (WHERE delay_days > 0), 2) AS pct_of_late_orders_8plus_days
FROM   v_order_summary
WHERE  has_delivery_metrics;

-- @query Q09_02: Delivery performance by customer state, ranked slowest first
-- HAVING >= 100 delivered orders prevents ranking tiny states on noisy averages.
SELECT customer_state,
       COUNT(*)                                          AS delivered_orders,
       ROUND(AVG(delivery_days)::numeric, 2)             AS avg_delivery_days,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY delivery_days))::numeric, 2) AS median_delivery_days,
       ROUND(AVG(estimated_days)::numeric, 2)            AS avg_estimated_days,
       ROUND(100.0 * AVG((delay_days > 0)::int), 2)      AS late_rate_pct,
       RANK() OVER (ORDER BY AVG(delivery_days) DESC)    AS slowest_rank,
       RANK() OVER (ORDER BY AVG((delay_days > 0)::int) DESC) AS latest_rank
FROM   v_order_summary
WHERE  has_delivery_metrics
GROUP  BY customer_state
HAVING COUNT(*) >= 100
ORDER  BY avg_delivery_days DESC;

-- @query Q09_03: Monthly delivery trend with month-over-month change in late rate
-- LAG compares each month with the previous full month; incomplete months are excluded.
WITH monthly AS (
    SELECT purchase_month,
           COUNT(*)                                     AS delivered_orders,
           AVG(delivery_days)                           AS avg_delivery_days,
           AVG(estimated_days)                          AS avg_estimated_days,
           AVG((delay_days > 0)::int)                   AS late_rate,
           AVG(review_score)                            AS avg_review
    FROM   v_order_summary
    WHERE  has_delivery_metrics AND purchase_month BETWEEN '2017-01' AND '2018-08'
    GROUP  BY purchase_month
)
SELECT purchase_month, delivered_orders,
       ROUND(avg_delivery_days::numeric, 2) AS avg_delivery_days,
       ROUND(avg_estimated_days::numeric, 2) AS avg_estimated_days,
       ROUND(100 * late_rate, 2)            AS late_rate_pct,
       ROUND(100 * (late_rate - LAG(late_rate) OVER (ORDER BY purchase_month)), 2) AS late_rate_change_pp,
       ROUND(avg_review::numeric, 3)        AS avg_review
FROM   monthly
ORDER  BY purchase_month;

-- @query Q09_04: Review score distribution (latest review per order)
SELECT review_score,
       COUNT(*)                                            AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_of_reviewed_orders
FROM   v_order_review_latest
GROUP  BY review_score
ORDER  BY review_score;

-- @query Q09_05: Review score by how early/late the delivery was (CASE WHEN buckets)
SELECT CASE WHEN delay_days <= -8 THEN '1. Early 8+ days'
            WHEN delay_days <= -1 THEN '2. Early 1-7 days'
            WHEN delay_days = 0   THEN '3. On estimated day'
            WHEN delay_days <= 3  THEN '4. Late 1-3 days'
            WHEN delay_days <= 7  THEN '5. Late 4-7 days'
            WHEN delay_days <= 14 THEN '6. Late 8-14 days'
            ELSE                       '7. Late 15+ days' END AS delivery_vs_estimate,
       COUNT(*)                                         AS orders,
       ROUND(AVG(review_score), 3)                      AS avg_review,
       ROUND(100.0 * AVG((review_score <= 2)::int), 1)  AS low_score_pct,
       ROUND(100.0 * AVG((review_score = 5)::int), 1)   AS five_star_pct
FROM   v_order_summary
WHERE  has_delivery_metrics AND review_score IS NOT NULL
GROUP  BY 1
ORDER  BY 1;

-- @query Q09_06: Late vs on-time orders - satisfaction gap
SELECT CASE WHEN delay_days > 0 THEN 'Late' ELSE 'On time / early' END AS delivery_status,
       COUNT(*)                                         AS orders,
       ROUND(AVG(review_score), 3)                      AS avg_review,
       ROUND(100.0 * AVG((review_score <= 2)::int), 1)  AS low_score_pct
FROM   v_order_summary
WHERE  has_delivery_metrics AND review_score IS NOT NULL
GROUP  BY 1
ORDER  BY 1 DESC;

-- @query Q09_07: Category satisfaction ranking (minimum 300 reviewed orders)
SELECT category, reviewed_orders, ROUND(avg_review, 3) AS avg_review,
       RANK() OVER (ORDER BY avg_review ASC) AS worst_rank,
       ROUND(avg_review - (SELECT AVG(review_score) FROM v_order_summary), 3) AS vs_overall_avg
FROM   v_category_performance
WHERE  reviewed_orders >= 300
ORDER  BY avg_review ASC;

-- @query Q09_08: State view - satisfaction and delivery side by side (does slow/late = unhappy?)
-- Two independent aggregates over the same order-grain view, combined by state.
WITH sat AS (
    SELECT customer_state, COUNT(*) AS reviewed_orders, AVG(review_score) AS avg_review,
           AVG((review_score <= 2)::int) AS low_score_rate
    FROM   v_order_summary WHERE review_score IS NOT NULL GROUP BY customer_state HAVING COUNT(*) >= 100
), dlv AS (
    SELECT customer_state, AVG(delivery_days) AS avg_delivery_days, AVG((delay_days > 0)::int) AS late_rate
    FROM   v_order_summary WHERE has_delivery_metrics GROUP BY customer_state
)
SELECT s.customer_state, s.reviewed_orders,
       ROUND(s.avg_review::numeric, 3)         AS avg_review,
       ROUND(100 * s.low_score_rate::numeric, 1) AS low_score_pct,
       ROUND(d.avg_delivery_days::numeric, 2)  AS avg_delivery_days,
       ROUND(100 * d.late_rate::numeric, 2)    AS late_rate_pct,
       RANK() OVER (ORDER BY s.avg_review ASC) AS lowest_review_rank
FROM   sat s JOIN dlv d USING (customer_state)
ORDER  BY s.avg_review ASC;

-- @query Q09_09: Where is time lost in late orders? (seller hand-off vs carrier transit)
-- Excludes orders with inconsistent timestamps (carrier date before purchase, or customer date before carrier).
SELECT CASE WHEN delay_days > 0 THEN 'Late' ELSE 'On time / early' END AS delivery_status,
       COUNT(*)                                                                                    AS orders,
       ROUND(AVG(EXTRACT(EPOCH FROM (order_delivered_carrier_date - order_purchase_timestamp)) / 86400.0)::numeric, 2)  AS avg_days_purchase_to_carrier,
       ROUND(AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_delivered_carrier_date)) / 86400.0)::numeric, 2) AS avg_days_carrier_to_customer
FROM   v_order_summary
WHERE  has_delivery_metrics AND NOT COALESCE(timestamp_anomaly, FALSE) AND order_delivered_carrier_date IS NOT NULL
GROUP  BY 1
ORDER  BY 1 DESC;

-- @query Q09_10: Worst delivery months by state - top late-rate cells (state x month, min 150 orders)
-- Pinpoints where the Nov-2017 and Feb-Mar-2018 delivery problems concentrated.
SELECT *
FROM  (SELECT purchase_month, customer_state, COUNT(*) AS delivered_orders,
              ROUND(100.0 * AVG((delay_days > 0)::int), 1) AS late_rate_pct,
              ROW_NUMBER() OVER (ORDER BY AVG((delay_days > 0)::int) DESC) AS rn
       FROM   v_order_summary
       WHERE  has_delivery_metrics AND purchase_month BETWEEN '2017-01' AND '2018-08'
       GROUP  BY purchase_month, customer_state
       HAVING COUNT(*) >= 150) x
WHERE rn <= 12
ORDER BY rn;
