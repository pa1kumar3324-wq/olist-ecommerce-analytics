-- =============================================================================
-- 02_load_data.sql  |  Loads data/processed/*.csv into the olist schema.
--
-- HOW TO RUN (from the PROJECT ROOT, because paths are relative):
--   psql -U postgres -d olist -f sql/01_schema.sql
--   psql -U postgres -d olist -f sql/02_load_data.sql
-- (\copy is a psql client command, so it reads the files on YOUR machine.)
-- Alternative without psql:  python src/run_sql_pipeline.py   (parses these same lines)
--
-- Load order respects foreign keys.
-- =============================================================================
\copy olist.customers (customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state) FROM 'data/processed/customers.csv' WITH (FORMAT csv, HEADER true)
\copy olist.sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state) FROM 'data/processed/sellers.csv' WITH (FORMAT csv, HEADER true)
\copy olist.product_category_translation (product_category_name, product_category_name_english, is_manual_addition) FROM 'data/processed/product_category_translation.csv' WITH (FORMAT csv, HEADER true)
\copy olist.products (product_id, product_category_name, product_name_length, product_description_length, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm) FROM 'data/processed/products.csv' WITH (FORMAT csv, HEADER true)
\copy olist.geolocation_zip (geolocation_zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state, source_point_count) FROM 'data/processed/geolocation_zip.csv' WITH (FORMAT csv, HEADER true)
\copy olist.orders (order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date) FROM 'data/processed/orders.csv' WITH (FORMAT csv, HEADER true)
\copy olist.order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value) FROM 'data/processed/order_items.csv' WITH (FORMAT csv, HEADER true)
\copy olist.order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value) FROM 'data/processed/order_payments.csv' WITH (FORMAT csv, HEADER true)
\copy olist.order_reviews (review_id, order_id, review_score, review_comment_title, review_comment_message, review_creation_date, review_answer_timestamp) FROM 'data/processed/order_reviews.csv' WITH (FORMAT csv, HEADER true)
