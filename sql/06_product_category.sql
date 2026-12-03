-- =============================================================================
-- 06_product_category.sql  |  Product category performance
-- Category names come from the English translation table (LEFT JOIN so products
-- without a category survive as 'unknown' instead of silently disappearing).
-- =============================================================================
SET search_path TO olist;

-- @query Q06_01: Which categories drive revenue? Revenue, share and cumulative share
-- Window SUM gives the Pareto curve; HAVING hides trivial categories from the ranking.
SELECT category,
       ROUND(revenue, 2)                        AS revenue,
       items, orders,
       ROUND(avg_price, 2)                      AS avg_price,
       ROUND(100 * revenue_share, 2)            AS revenue_share_pct,
       ROUND(100 * cumulative_revenue_share, 2) AS cumulative_share_pct,
       RANK() OVER (ORDER BY revenue DESC)      AS revenue_rank,
       RANK() OVER (ORDER BY orders DESC)       AS orders_rank
FROM   v_category_performance
WHERE  items >= 30
ORDER  BY revenue DESC;

-- @query Q06_02: Price tiers - are we selling cheap volume or premium items?
-- CASE WHEN buckets categories; compares revenue vs volume contribution per tier.
WITH cat AS (
    SELECT category, revenue, items, avg_price, freight_to_price_ratio FROM v_category_performance WHERE items >= 30
)
SELECT CASE WHEN avg_price < 80  THEN '1. Low price (<R$80)'
            WHEN avg_price < 150 THEN '2. Mid price (R$80-150)'
            WHEN avg_price < 300 THEN '3. High price (R$150-300)'
            ELSE '4. Premium (R$300+)' END           AS price_tier,
       COUNT(*)                                       AS categories,
       SUM(items)                                     AS items,
       ROUND(SUM(revenue), 2)                         AS revenue,
       ROUND(100 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct,
       ROUND(100 * SUM(items)::numeric / SUM(SUM(items)) OVER (), 2) AS item_share_pct,
       ROUND(AVG(100 * freight_to_price_ratio), 1)    AS avg_freight_pct_of_price
FROM   cat
GROUP  BY 1
ORDER  BY 1;

-- @query Q06_03: Category growth Jan-Aug 2018 vs Jan-Aug 2017 (like-for-like months)
-- CTE + conditional aggregation; HAVING keeps categories with meaningful base revenue.
WITH cat_year AS (
    SELECT category,
           SUM(price) FILTER (WHERE purchase_month BETWEEN '2017-01' AND '2017-08') AS rev_2017,
           SUM(price) FILTER (WHERE purchase_month BETWEEN '2018-01' AND '2018-08') AS rev_2018
    FROM   v_order_items_enriched
    WHERE  is_sale
    GROUP  BY category
    HAVING SUM(price) FILTER (WHERE purchase_month BETWEEN '2017-01' AND '2017-08') >= 20000
)
SELECT category, ROUND(rev_2017, 2) AS rev_janaug_2017, ROUND(rev_2018, 2) AS rev_janaug_2018,
       ROUND(100 * (rev_2018 / rev_2017 - 1), 1) AS growth_pct,
       ROUND(rev_2018 - rev_2017, 2)             AS revenue_change,
       RANK() OVER (ORDER BY rev_2018 / rev_2017 DESC) AS growth_rank
FROM   cat_year
ORDER  BY rev_2018 DESC
LIMIT  20;

-- @query Q06_04: ABC classification - which categories form the core 80% of revenue?
-- Nested subquery: cumulative share BEFORE the current row decides the class (A until 80%, B until 95%).
SELECT category, revenue, ROUND(100 * revenue_share, 2) AS revenue_share_pct,
       CASE WHEN prior_cum_share < 0.80 THEN 'A (core 80%)'
            WHEN prior_cum_share < 0.95 THEN 'B (next 15%)'
            ELSE 'C (long tail)' END AS abc_class
FROM  (SELECT category, ROUND(revenue, 2) AS revenue, revenue_share,
              cumulative_revenue_share - revenue_share AS prior_cum_share
       FROM   v_category_performance) x
ORDER BY revenue DESC;

-- @query Q06_05: Top 3 categories in each customer state (ROW_NUMBER within partition)
-- Regional demand differs from the national ranking - useful for regional merchandising.
WITH state_cat AS (
    SELECT customer_state, category, SUM(price) AS revenue,
           ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY SUM(price) DESC) AS rn
    FROM   v_order_items_enriched
    WHERE  is_sale
    GROUP  BY customer_state, category
)
SELECT customer_state, rn AS rank_in_state, category, ROUND(revenue, 2) AS revenue
FROM   state_cat
WHERE  rn <= 3
ORDER  BY customer_state, rn;

-- @query Q06_06: Big categories with weak satisfaction (revenue above median AND rating below average)
-- Scalar subqueries supply the thresholds. These are the categories where quality fixes pay off most.
SELECT category, ROUND(revenue, 2) AS revenue, orders,
       ROUND(avg_review, 3) AS avg_review, reviewed_orders
FROM   v_category_performance
WHERE  reviewed_orders >= 300
  AND  revenue > (SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY revenue) FROM v_category_performance)
  AND  avg_review < (SELECT AVG(review_score) FROM v_order_summary)
ORDER  BY revenue DESC;
