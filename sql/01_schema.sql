-- =============================================================================
-- 01_schema.sql  |  PostgreSQL 13+  |  Olist e-commerce analytics
-- Creates the `olist` schema with primary keys, foreign keys and CHECK rules.
--
-- Grain of each table (important for join safety):
--   customers            1 row per customer_id        (a customer_id exists per ORDER;
--                                                      the real person is customer_unique_id)
--   orders               1 row per order
--   order_items          1 row per item in an order   (PK order_id + order_item_id)
--   order_payments       1 row per payment instrument (an order may have several)
--   order_reviews        1+ rows per order            (PK review_id + order_id; review_id alone
--                                                      is NOT unique in the source data)
--   geolocation_zip      1 row per zip-code prefix    (raw file collapsed in prepare_data.py)
-- =============================================================================
DROP SCHEMA IF EXISTS olist CASCADE;
CREATE SCHEMA olist;
SET search_path TO olist;

CREATE TABLE customers (
    customer_id               TEXT PRIMARY KEY,
    customer_unique_id        TEXT NOT NULL,
    customer_zip_code_prefix  INTEGER,
    customer_city             TEXT,
    customer_state            CHAR(2) NOT NULL
);

CREATE TABLE sellers (
    seller_id               TEXT PRIMARY KEY,
    seller_zip_code_prefix  INTEGER,
    seller_city             TEXT,
    seller_state            CHAR(2) NOT NULL
);

CREATE TABLE product_category_translation (
    product_category_name          TEXT PRIMARY KEY,
    product_category_name_english  TEXT NOT NULL,
    is_manual_addition             BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE products (
    product_id                  TEXT PRIMARY KEY,
    product_category_name       TEXT REFERENCES product_category_translation (product_category_name),
    product_name_length         NUMERIC,
    product_description_length  NUMERIC,
    product_photos_qty          NUMERIC,
    product_weight_g            NUMERIC CHECK (product_weight_g >= 0),
    product_length_cm           NUMERIC,
    product_height_cm           NUMERIC,
    product_width_cm            NUMERIC
);

-- Soft relationship only: 278 customer zip prefixes (and 7 seller prefixes) have no
-- geolocation record, so a foreign key to this table would be violated by the source data.
CREATE TABLE geolocation_zip (
    geolocation_zip_code_prefix  INTEGER PRIMARY KEY,
    geolocation_lat              NUMERIC(9, 6) NOT NULL,
    geolocation_lng              NUMERIC(9, 6) NOT NULL,
    geolocation_city             TEXT,
    geolocation_state            CHAR(2),
    source_point_count           INTEGER
);

CREATE TABLE orders (
    order_id                       TEXT PRIMARY KEY,
    customer_id                    TEXT NOT NULL REFERENCES customers (customer_id),
    order_status                   TEXT NOT NULL CHECK (order_status IN
        ('created','approved','invoiced','processing','shipped','delivered','unavailable','canceled')),
    order_purchase_timestamp       TIMESTAMP NOT NULL,
    order_approved_at              TIMESTAMP,      -- NULLs are genuine (not imputed)
    order_delivered_carrier_date   TIMESTAMP,
    order_delivered_customer_date  TIMESTAMP,
    order_estimated_delivery_date  TIMESTAMP NOT NULL
);

CREATE TABLE order_items (
    order_id             TEXT NOT NULL REFERENCES orders (order_id),
    order_item_id        INTEGER NOT NULL,
    product_id           TEXT NOT NULL REFERENCES products (product_id),
    seller_id            TEXT NOT NULL REFERENCES sellers (seller_id),
    shipping_limit_date  TIMESTAMP,
    price                NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    freight_value        NUMERIC(10, 2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE order_payments (
    order_id              TEXT NOT NULL REFERENCES orders (order_id),
    payment_sequential    INTEGER NOT NULL,
    payment_type          TEXT NOT NULL,
    payment_installments  INTEGER NOT NULL CHECK (payment_installments >= 0),
    payment_value         NUMERIC(10, 2) NOT NULL CHECK (payment_value >= 0),
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE order_reviews (
    review_id                TEXT NOT NULL,
    order_id                 TEXT NOT NULL REFERENCES orders (order_id),
    review_score             SMALLINT NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title     TEXT,
    review_comment_message   TEXT,
    review_creation_date     TIMESTAMP,
    review_answer_timestamp  TIMESTAMP,
    PRIMARY KEY (review_id, order_id)
);

-- Indexes that support the analytical joins / filters
CREATE INDEX idx_orders_customer     ON orders (customer_id);
CREATE INDEX idx_orders_purchase     ON orders (order_purchase_timestamp);
CREATE INDEX idx_orders_status       ON orders (order_status);
CREATE INDEX idx_items_product       ON order_items (product_id);
CREATE INDEX idx_items_seller        ON order_items (seller_id);
CREATE INDEX idx_reviews_order       ON order_reviews (order_id);
CREATE INDEX idx_customers_unique    ON customers (customer_unique_id);
