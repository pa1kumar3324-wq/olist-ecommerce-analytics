-- =============================================================================
-- 03_data_validation.sql  |  Integrity and reconciliation checks
-- status:  PASS = as expected | FAIL = unexpected | INFO = known source-data property,
--          documented in PROJECT_AUDIT.md (NOT silently fixed)
-- =============================================================================
SET search_path TO olist;

-- @query V01: Data integrity and reconciliation checks
WITH checks AS (
    SELECT 1 AS ord, 'row count: customers' AS check_name, '99441' AS expected, (SELECT COUNT(*) FROM customers)::text AS actual, 'PASS_IF_EQUAL' AS rule
    UNION ALL SELECT 2,  'row count: orders',         '99441',  (SELECT COUNT(*) FROM orders)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 3,  'row count: order_items',    '112650', (SELECT COUNT(*) FROM order_items)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 4,  'row count: order_payments', '103886', (SELECT COUNT(*) FROM order_payments)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 5,  'row count: order_reviews',  '99224',  (SELECT COUNT(*) FROM order_reviews)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 6,  'row count: products',       '32951',  (SELECT COUNT(*) FROM products)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 7,  'row count: sellers',        '3095',   (SELECT COUNT(*) FROM sellers)::text, 'PASS_IF_EQUAL'
    -- structural integrity (also enforced by PK/FK constraints; re-checked explicitly)
    UNION ALL SELECT 10, 'orders without a matching customer', '0',
        (SELECT COUNT(*) FROM orders o LEFT JOIN customers c USING (customer_id) WHERE c.customer_id IS NULL)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 11, 'items without a matching order/product/seller', '0',
        (SELECT COUNT(*) FROM order_items oi
          LEFT JOIN orders o USING (order_id) LEFT JOIN products p USING (product_id) LEFT JOIN sellers s USING (seller_id)
          WHERE o.order_id IS NULL OR p.product_id IS NULL OR s.seller_id IS NULL)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 12, 'customer_unique_id < customer_id count (customer_id is per order)', 'INFO',
        (SELECT COUNT(DISTINCT customer_unique_id)::text || ' persons / ' || COUNT(*)::text || ' customer_id' FROM customers), 'INFO'
    -- known source-data properties (documented, not modified)
    UNION ALL SELECT 20, 'orders with NO item rows (mostly unavailable/canceled)', 'INFO',
        (SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id = o.order_id))::text, 'INFO'
    UNION ALL SELECT 21, 'orders with NO payment row', 'INFO',
        (SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_payments p WHERE p.order_id = o.order_id))::text, 'INFO'
    UNION ALL SELECT 22, 'orders with more than one review', 'INFO',
        (SELECT COUNT(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1) x)::text, 'INFO'
    UNION ALL SELECT 23, 'review_id values reused across different orders', 'INFO',
        (SELECT COUNT(*) FROM (SELECT review_id FROM order_reviews GROUP BY review_id HAVING COUNT(*) > 1) x)::text, 'INFO'
    UNION ALL SELECT 24, 'delivered orders missing customer-delivery timestamp (excluded from delivery KPIs, not imputed)', 'INFO',
        (SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL)::text, 'INFO'
    UNION ALL SELECT 25, 'delivered orders missing approval timestamp (not imputed)', 'INFO',
        (SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' AND order_approved_at IS NULL)::text, 'INFO'
    UNION ALL SELECT 26, 'carrier date before purchase date (timestamp anomaly)', 'INFO',
        (SELECT COUNT(*) FROM orders WHERE order_delivered_carrier_date < order_purchase_timestamp)::text, 'INFO'
    UNION ALL SELECT 27, 'customer delivery before carrier pickup (timestamp anomaly)', 'INFO',
        (SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date < order_delivered_carrier_date)::text, 'INFO'
    UNION ALL SELECT 28, 'customer delivery before purchase (impossible)', '0',
        (SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 29, 'products with no category (shown as "unknown")', 'INFO',
        (SELECT COUNT(*) FROM products WHERE product_category_name IS NULL)::text, 'INFO'
    UNION ALL SELECT 30, 'product categories missing from translation table', '0',
        (SELECT COUNT(DISTINCT p.product_category_name) FROM products p
          LEFT JOIN product_category_translation t USING (product_category_name)
          WHERE p.product_category_name IS NOT NULL AND t.product_category_name IS NULL)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 31, 'customer zip prefixes with no geolocation record', 'INFO',
        (SELECT COUNT(*) FROM customers c LEFT JOIN geolocation_zip g ON g.geolocation_zip_code_prefix = c.customer_zip_code_prefix
          WHERE g.geolocation_zip_code_prefix IS NULL)::text, 'INFO'
    UNION ALL SELECT 32, 'payments with payment_type not_defined (value 0)', 'INFO',
        (SELECT COUNT(*) FROM order_payments WHERE payment_type = 'not_defined')::text, 'INFO'
    -- reconciliation: payments vs items + freight, at ORDER grain (no row multiplication)
    UNION ALL SELECT 40, 'orders where |payments - (price+freight)| > R$0.05', 'INFO',
        (SELECT COUNT(*) FROM (
            SELECT i.order_id FROM (SELECT order_id, SUM(price + freight_value) AS v FROM order_items GROUP BY order_id) i
            JOIN   (SELECT order_id, SUM(payment_value) AS v FROM order_payments GROUP BY order_id) p USING (order_id)
            WHERE  ABS(p.v - i.v) > 0.05) x)::text, 'INFO'
    -- join-explosion demonstration: naive items x payments join inflates revenue
    UNION ALL SELECT 41, 'naive items JOIN payments: SUM(price) inflation vs true (>0 proves the join-multiplication risk)', 'INFO',
        (SELECT ROUND(SUM(oi.price) - (SELECT SUM(price) FROM order_items), 2)
         FROM order_items oi JOIN order_payments op USING (order_id))::text, 'INFO'
    UNION ALL SELECT 42, 'naive items JOIN reviews: SUM(price) distortion vs true (non-zero proves the risk; negative = unreviewed orders drop out)', 'INFO',
        (SELECT ROUND(SUM(oi.price) - (SELECT SUM(price) FROM order_items), 2)
         FROM order_items oi JOIN order_reviews r USING (order_id))::text, 'INFO'
    UNION ALL SELECT 43, 'v_order_summary rows = orders (no multiplication)', '99441',
        (SELECT COUNT(*) FROM v_order_summary)::text, 'PASS_IF_EQUAL'
    UNION ALL SELECT 44, 'v_order_summary product_revenue = SUM(order_items.price)', 'EQUAL',
        (SELECT CASE WHEN ROUND((SELECT SUM(product_revenue) FROM v_order_summary), 2) = ROUND((SELECT SUM(price) FROM order_items), 2)
                     THEN 'EQUAL' ELSE 'DIFFERENT' END), 'PASS_IF_EQUAL'
    UNION ALL SELECT 45, 'v_order_items_enriched rows = order_items', '112650',
        (SELECT COUNT(*) FROM v_order_items_enriched)::text, 'PASS_IF_EQUAL'
)
SELECT ord, check_name, expected, actual,
       CASE WHEN rule = 'INFO' THEN 'INFO'
            WHEN expected = actual THEN 'PASS' ELSE 'FAIL' END AS status
FROM   checks
ORDER  BY ord;
