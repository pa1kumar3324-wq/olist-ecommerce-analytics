# DAX measures

Create a **disconnected table** `_Measures` (Enter data -> one blank column, then delete the column) and add every measure below to it.
All definitions mirror the validated Python/SQL logic. `powerbi/data/_dax_logic_checks.csv` shows the same logic recomputed from the exported CSVs
and reconciled to the validated results. (The DAX text itself must be executed in Power BI Desktop - it could not be run in the authoring environment.)

## Core KPIs
```dax
Product Revenue =
CALCULATE ( SUM ( fact_order_items[price] ), fact_order_items[is_sale] = 1 )

Freight Revenue =
CALCULATE ( SUM ( fact_order_items[freight_value] ), fact_order_items[is_sale] = 1 )

Total Order Value = [Product Revenue] + [Freight Revenue]

Total Payment Value =
CALCULATE ( SUM ( fact_orders[payment_value] ), fact_orders[is_sale] = 1 )

Orders Placed = DISTINCTCOUNT ( fact_orders[order_id] )

Sale Orders =
CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ), fact_orders[is_sale] = 1 )

Orders With Items =
CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ), fact_orders[is_sale] = 1, fact_orders[has_items] = 1 )

Items Sold =
CALCULATE ( COUNTROWS ( fact_order_items ), fact_order_items[is_sale] = 1 )

Average Order Value = DIVIDE ( [Product Revenue], [Orders With Items] )

Average Order Value incl Freight = DIVIDE ( [Total Order Value], [Orders With Items] )

Items per Order = DIVIDE ( [Items Sold], [Orders With Items] )

Unique Customers =
CALCULATE ( DISTINCTCOUNT ( fact_orders[customer_unique_id] ), fact_orders[is_sale] = 1 )

Unique Sellers =
CALCULATE ( DISTINCTCOUNT ( fact_order_items[seller_id] ), fact_order_items[is_sale] = 1 )

Unique Products =
CALCULATE ( DISTINCTCOUNT ( fact_order_items[product_id] ), fact_order_items[is_sale] = 1 )

Cancellation Rate =
DIVIDE ( CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[order_status] = "canceled" ), COUNTROWS ( fact_orders ) )

Avg Review Score = AVERAGE ( fact_orders[review_score] )   -- latest review per order; blanks ignored
```

## Time intelligence (dim_date must be marked as the date table on [date])
```dax
Revenue Previous Month =
CALCULATE ( [Product Revenue], DATEADD ( dim_date[date], -1, MONTH ) )

Revenue MoM % =
VAR prev = [Revenue Previous Month]
RETURN IF ( SELECTEDVALUE ( dim_date[is_full_month] ) = 1 && NOT ISBLANK ( prev ), DIVIDE ( [Product Revenue] - prev, prev ) )

Revenue Same Period Last Year =
CALCULATE ( [Product Revenue], SAMEPERIODLASTYEAR ( dim_date[date] ) )

-- Only valid for months present in both years (Jan-Aug). Show BLANK otherwise.
Revenue YoY % =
VAR ly = [Revenue Same Period Last Year]
RETURN IF ( ISBLANK ( ly ), BLANK (), DIVIDE ( [Product Revenue] - ly, ly ) )

Revenue 3M Avg =
DIVIDE ( CALCULATE ( [Product Revenue], DATESINPERIOD ( dim_date[date], EOMONTH ( MAX ( dim_date[date] ), 0 ), -3, MONTH ) ), 3 )

Revenue (complete months only) =
CALCULATE ( [Product Revenue], dim_date[is_full_month] = 1 )
```

## Products
```dax
Category Revenue Share =
DIVIDE ( [Product Revenue], CALCULATE ( [Product Revenue], ALLSELECTED ( dim_product[category] ) ) )

Category Orders =
CALCULATE ( DISTINCTCOUNT ( fact_order_items[order_id] ), fact_order_items[is_sale] = 1 )

Avg Selling Price =
DIVIDE ( [Product Revenue], [Items Sold] )

Category Revenue Rank =
RANKX ( ALLSELECTED ( dim_product[category] ), [Product Revenue], , DESC, DENSE )

Cumulative Revenue Share (Pareto) =
VAR cur = [Product Revenue]
VAR cats = ALLSELECTED ( dim_product[category] )
VAR upto = FILTER ( cats, [Product Revenue] >= cur )
RETURN DIVIDE ( SUMX ( upto, [Product Revenue] ), CALCULATE ( [Product Revenue], cats ) )

Freight to Price Ratio = DIVIDE ( [Freight Revenue], [Product Revenue] )
```

## Customers (lifetime within the dataset window; not affected by the date slicer)
```dax
Customers (with a sale) =
CALCULATE ( COUNTROWS ( dim_customer ), dim_customer[orders] >= 1 )

Repeat Customers =
CALCULATE ( COUNTROWS ( dim_customer ), dim_customer[orders] > 1 )

One-time Customers =
CALCULATE ( COUNTROWS ( dim_customer ), dim_customer[orders] = 1 )

Repeat Customer Rate = DIVIDE ( [Repeat Customers], [Customers (with a sale)] )

Revenue from Repeat Customers % =
DIVIDE ( CALCULATE ( SUM ( dim_customer[product_revenue] ), dim_customer[orders] > 1 ),
         CALCULATE ( SUM ( dim_customer[product_revenue] ), dim_customer[orders] >= 1 ) )

Orders per Customer = DIVIDE ( [Sale Orders], [Unique Customers] )
```

## Delivery and satisfaction
```dax
Delivered Orders (measured) =
CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[has_delivery_metrics] = 1 )

Avg Delivery Days =
CALCULATE ( AVERAGE ( fact_orders[delivery_days] ), fact_orders[has_delivery_metrics] = 1 )

Median Delivery Days =
CALCULATE ( MEDIAN ( fact_orders[delivery_days] ), fact_orders[has_delivery_metrics] = 1 )

Avg Estimated Days =
CALCULATE ( AVERAGE ( fact_orders[estimated_days] ), fact_orders[has_delivery_metrics] = 1 )

Late Orders =
CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[is_late] = 1 )

Late Delivery % = DIVIDE ( [Late Orders], [Delivered Orders (measured)] )

Avg Days Late (when late) =
CALCULATE ( AVERAGE ( fact_orders[delay_days] ), fact_orders[is_late] = 1 )

Low Score % (1-2 stars) =
DIVIDE ( CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[review_score] <= 2 ),
         CALCULATE ( COUNTROWS ( fact_orders ), NOT ISBLANK ( fact_orders[review_score] ) ) )

Avg Review - Late Orders =
CALCULATE ( [Avg Review Score], fact_orders[is_late] = 1 )

Avg Review - On-time Orders =
CALCULATE ( [Avg Review Score], fact_orders[is_late] = 0 )

Late Rate Target = 0.05   -- editable reference line used in conditional formatting
Late Rate Colour = IF ( [Late Delivery %] > [Late Rate Target], "#D1495B", "#2A9D8F" )
```

## Payments
```dax
Payment Value (all methods) = SUM ( fact_payments[payment_value] )
Orders by Payment Type = DISTINCTCOUNT ( fact_payments[order_id] )     -- orders can appear under >1 type
Avg Instalments (credit card) =
CALCULATE ( AVERAGE ( fact_payments[payment_installments] ), fact_payments[payment_type] = "credit_card" )
Payment Share % =
DIVIDE ( [Payment Value (all methods)], CALCULATE ( [Payment Value (all methods)], ALLSELECTED ( fact_payments[payment_type] ) ) )
```

## Titles with context
```dax
Page Subtitle =
"Complete months only: " & IF ( SELECTEDVALUE ( dim_date[is_full_month] ) = 1, "yes", "includes sparse months - interpret trends carefully" )
```
