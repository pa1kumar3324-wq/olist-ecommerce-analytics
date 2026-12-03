-- =============================================================================
-- 10_payments.sql  |  Payment behaviour
-- order_payments has one row per payment INSTRUMENT: an order can be paid with a
-- card + voucher. "Orders" below are therefore DISTINCT order_id.
-- =============================================================================
SET search_path TO olist;

-- @query Q10_01: Payment method mix - by payments, orders and value
SELECT payment_type,
       COUNT(*)                                             AS payment_rows,
       COUNT(DISTINCT order_id)                             AS orders,
       ROUND(100.0 * COUNT(DISTINCT order_id) / (SELECT COUNT(DISTINCT order_id) FROM order_payments), 2) AS pct_of_orders,
       ROUND(SUM(payment_value), 2)                         AS total_value,
       ROUND(100.0 * SUM(payment_value) / SUM(SUM(payment_value)) OVER (), 2) AS pct_of_value,
       ROUND(AVG(payment_value), 2)                         AS avg_payment,
       ROUND(AVG(payment_installments), 2)                  AS avg_installments
FROM   order_payments
GROUP  BY payment_type
ORDER  BY total_value DESC;

-- @query Q10_02: Credit-card instalment bands
SELECT CASE WHEN payment_installments = 1  THEN '1 (single)'
            WHEN payment_installments <= 3 THEN '2-3'
            WHEN payment_installments <= 6 THEN '4-6'
            WHEN payment_installments <= 10 THEN '7-10'
            ELSE '11+' END                                  AS installment_band,
       COUNT(*)                                             AS card_payments,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)   AS pct_of_card_payments,
       ROUND(AVG(payment_value), 2)                         AS avg_value,
       ROUND(SUM(payment_value), 2)                         AS total_value
FROM   order_payments
WHERE  payment_type = 'credit_card'
GROUP  BY 1
ORDER  BY MIN(payment_installments);

-- @query Q10_03: Do bigger tickets use more instalments?
SELECT CASE WHEN payment_value < 50 THEN '1. <50' WHEN payment_value < 100 THEN '2. 50-100'
            WHEN payment_value < 200 THEN '3. 100-200' WHEN payment_value < 500 THEN '4. 200-500'
            WHEN payment_value < 1000 THEN '5. 500-1000' ELSE '6. 1000+' END AS value_band,
       COUNT(*)                                             AS card_payments,
       ROUND(AVG(payment_installments), 2)                  AS avg_installments,
       ROUND(100.0 * AVG((payment_installments = 1)::int), 1) AS single_payment_pct
FROM   order_payments
WHERE  payment_type = 'credit_card' AND payment_value > 0
GROUP  BY 1
ORDER  BY 1;

-- @query Q10_04: Reconciliation - do payments equal item price + freight? (order grain, both sides pre-aggregated)
-- Result: ~99.7% of orders match; the few that do not are mostly paid MORE than the items,
-- and have higher instalment counts (consistent with instalment interest, but not stated in the data).
WITH item_side AS (SELECT order_id, SUM(price + freight_value) AS items_total FROM order_items GROUP BY order_id),
     pay_side  AS (SELECT order_id, SUM(payment_value) AS paid_total, MAX(payment_installments) AS max_inst FROM order_payments GROUP BY order_id)
SELECT COUNT(*)                                                             AS orders_compared,
       COUNT(*) FILTER (WHERE ABS(paid_total - items_total) <= 0.05)        AS matching,
       ROUND(100.0 * COUNT(*) FILTER (WHERE ABS(paid_total - items_total) <= 0.05) / COUNT(*), 3) AS match_rate_pct,
       COUNT(*) FILTER (WHERE paid_total - items_total >  0.05)             AS paid_more_than_items,
       COUNT(*) FILTER (WHERE paid_total - items_total < -0.05)             AS paid_less_than_items,
       ROUND(SUM(paid_total - items_total) FILTER (WHERE ABS(paid_total - items_total) > 0.05), 2) AS net_difference_on_mismatches,
       ROUND(AVG(max_inst) FILTER (WHERE ABS(paid_total - items_total) >  0.05), 2) AS avg_installments_mismatched,
       ROUND(AVG(max_inst) FILTER (WHERE ABS(paid_total - items_total) <= 0.05), 2) AS avg_installments_matched
FROM   item_side JOIN pay_side USING (order_id);

-- @query Q10_05: Split payments - how many orders use more than one payment method?
WITH per_order AS (
    SELECT order_id, COUNT(*) AS payment_rows, COUNT(DISTINCT payment_type) AS methods,
           STRING_AGG(DISTINCT payment_type, ' + ' ORDER BY payment_type) AS method_combo
    FROM order_payments GROUP BY order_id
)
SELECT method_combo, COUNT(*) AS orders, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM   per_order
WHERE  methods > 1
GROUP  BY method_combo
ORDER  BY orders DESC;

-- @query Q10_06: Boleto (bank slip) dependence by state - where is card penetration lowest?
-- Uses the primary payment type per sale order; HAVING keeps states with >= 500 orders.
SELECT customer_state,
       COUNT(*)                                                                AS orders,
       ROUND(100.0 * AVG((primary_payment_type = 'boleto')::int), 2)           AS boleto_pct,
       ROUND(100.0 * AVG((primary_payment_type = 'credit_card')::int), 2)      AS credit_card_pct,
       ROUND(AVG(max_installments), 2)                                         AS avg_installments,
       ROUND(AVG(payment_value), 2)                                            AS avg_payment
FROM   v_order_summary
WHERE  is_sale AND payment_value IS NOT NULL
GROUP  BY customer_state
HAVING COUNT(*) >= 500
ORDER  BY boleto_pct DESC;

-- @query Q10_07: Average order payment by primary method (order grain)
SELECT primary_payment_type, COUNT(*) AS orders,
       ROUND(AVG(payment_value), 2) AS avg_payment, ROUND(AVG(max_installments), 2) AS avg_installments,
       ROUND(AVG(review_score), 3)  AS avg_review
FROM   v_order_summary
WHERE  is_sale AND payment_value IS NOT NULL
GROUP  BY primary_payment_type
ORDER  BY orders DESC;
