// =============================================================================
// Power Query (M) - load the 9 CSVs from powerbi/data/
// 1. Home > Transform data > Manage Parameters > New:  Name = DataFolder, Type = Text,
//    Current value = the full path of this repo's  powerbi\data  folder
//    (e.g.  C:\Projects\olist-ecommerce-analytics\powerbi\data)   <- the ONLY machine-specific value
// 2. New Source > Blank Query > Advanced Editor: paste fnLoadCsv once (name the query fnLoadCsv),
//    then create one query per table using the snippets below.
// =============================================================================

// ---- fnLoadCsv -------------------------------------------------------------
(fileName as text, columnTypes as list) as table =>
let
    Source   = Csv.Document(File.Contents(DataFolder & "\" & fileName), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, columnTypes, "en-US")
in
    Typed

// ---- fact_orders -------------------------------------------------------------
let
    Source = fnLoadCsv("fact_orders.csv", {
        {"order_id", type text}, {"customer_unique_id", type text}, {"customer_state", type text}, {"customer_city", type text},
        {"order_status", type text}, {"purchase_date", type date}, {"purchase_timestamp", type datetime}, {"year_month", type text},
        {"is_sale", Int64.Type}, {"has_items", Int64.Type}, {"n_items", Int64.Type},
        {"product_revenue", type number}, {"freight_value", type number}, {"order_value", type number}, {"payment_value", type number},
        {"max_installments", Int64.Type}, {"primary_payment_type", type text}, {"review_score", Int64.Type},
        {"has_delivery_metrics", Int64.Type}, {"delivery_days", type number}, {"estimated_days", type number},
        {"delay_days", Int64.Type}, {"is_late", Int64.Type}, {"delay_bucket", type text}, {"delay_bucket_sort", Int64.Type}})
in
    Source

// ---- fact_order_items ----------------------------------------------------------
let
    Source = fnLoadCsv("fact_order_items.csv", {
        {"order_id", type text}, {"order_item_id", Int64.Type}, {"product_id", type text}, {"seller_id", type text}, {"category", type text},
        {"price", type number}, {"freight_value", type number}, {"is_sale", Int64.Type}, {"seller_state", type text}, {"customer_state", type text}})
in
    Source

// ---- fact_payments ---------------------------------------------------------------
let
    Source = fnLoadCsv("fact_payments.csv", {
        {"order_id", type text}, {"payment_sequential", Int64.Type}, {"payment_type", type text},
        {"payment_installments", Int64.Type}, {"payment_value", type number}})
in
    Source

// ---- dim_date ----------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_date.csv", {
        {"date", type date}, {"year", Int64.Type}, {"quarter", type text}, {"month_num", Int64.Type}, {"month_name", type text},
        {"year_month", type text}, {"month_start", type date}, {"weekday_num", Int64.Type}, {"weekday_name", type text},
        {"is_full_month", Int64.Type}, {"period_status", type text}})
in
    Source
// After loading: Column tools > Sort by column:  month_name by month_num | weekday_name by weekday_num

// ---- dim_customer ---------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_customer.csv", {
        {"customer_unique_id", type text}, {"customer_state", type text}, {"customer_city", type text}, {"orders", Int64.Type},
        {"product_revenue", type number}, {"first_order_date", type date}, {"last_order_date", type date},
        {"is_repeat", Int64.Type}, {"customer_segment", type text}})
in
    Source

// ---- dim_product -------------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_product.csv", {
        {"product_id", type text}, {"category", type text}, {"category_pt", type text}, {"product_weight_g", type number}, {"product_photos_qty", Int64.Type}})
in
    Source

// ---- dim_seller -------------------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_seller.csv", {{"seller_id", type text}, {"seller_state", type text}, {"seller_city", type text}})
in
    Source

// ---- dim_geography -------------------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_geography.csv", {{"state", type text}, {"state_name", type text}, {"region", type text}, {"lat", type number}, {"lng", type number}})
in
    Source
// After loading: set Data category = State or Province for [state]; Latitude for [lat]; Longitude for [lng].

// ---- dim_delay_bucket --------------------------------------------------------------------------------
let
    Source = fnLoadCsv("dim_delay_bucket.csv", {{"delay_bucket", type text}, {"delay_bucket_sort", Int64.Type}})
in
    Source
// After loading: Sort delay_bucket by delay_bucket_sort.
