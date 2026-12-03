# Power BI dashboard - build specification

> **Honest status:** a `.pbix` file cannot be authored without Power BI Desktop, so this folder is the complete *implementation package*:
> modelled datasets (`data/`), loader (`power_query.m`), measures (`DAX_measures.md`), theme (`theme/olist_theme.json`),
> layouts below and Python-rendered layout previews (`previews/`). Building it takes roughly 60-90 minutes following these steps.
> Preview images show the intended content with **real numbers**; they are not Power BI screenshots.

## 1. Build steps (Windows, Power BI Desktop)
1. Run the pipeline so `powerbi/data/*.csv` exist (`run_all.bat`).
2. **Get data > Blank query**: create parameter `DataFolder` and the queries in `power_query.m` (`fnLoadCsv` first, then 9 tables).
3. **Model view**: create relationships exactly as in section 2. Mark `dim_date` as the date table (`date`).
4. **Report view > Themes > Browse for themes** -> `theme/olist_theme.json`.
5. Create the `_Measures` table and paste measures from `DAX_measures.md`.
6. Create pages and visuals per section 3 (canvas 16:9, 1280 x 720).
7. Hide key/helper columns (ids, `*_sort`, flags) from Report view; set number formats per section 5.

## 2. Data model (star schema, fact_orders as hub)
| From (one) | To (many) | Cardinality | Filter direction | Notes |
|---|---|---|---|---|
| `dim_date[date]` | `fact_orders[purchase_date]` | 1:* | Single | Mark as date table |
| `dim_geography[state]` | `fact_orders[customer_state]` | 1:* | Single | Customer geography |
| `dim_customer[customer_unique_id]` | `fact_orders[customer_unique_id]` | 1:* | Single | Person-level, never `customer_id` |
| `dim_delay_bucket[delay_bucket]` | `fact_orders[delay_bucket]` | 1:* | Single | Sort by `delay_bucket_sort` |
| `fact_orders[order_id]` | `fact_order_items[order_id]` | 1:* | **Single (orders -> items)** | Date/state slicers reach items through orders |
| `fact_orders[order_id]` | `fact_payments[order_id]` | 1:* | Single | |
| `dim_product[product_id]` | `fact_order_items[product_id]` | 1:* | Single | `category` is English |
| `dim_seller[seller_id]` | `fact_order_items[seller_id]` | 1:* | Single | |

Do **not** relate `dim_geography` to `dim_seller` as active (would create an ambiguous path); use `seller_state` text where needed.
All relationships were checked for orphans/duplicate keys: `data/_model_relationship_checks.csv`.

**Granularity rules baked into the model:** item-level revenue only from `fact_order_items`; order counts only from `fact_orders` (or DISTINCTCOUNT of order_id on items); never sum `payment_value` from `fact_payments` and `price` from items in the same visual without understanding they differ by design.

## 3. Pages

Global layout: 1280x720; header band 56 px (`#1F3A5F`, white title 20 pt Segoe UI Semibold, one-line subtitle 10 pt); slicer strip below header (height 44 px); 16 px gutters; visuals on white cards with 4 px radius, 1 px `#DDE3EC` border; page background `#F4F6F9`. Page navigator: 4 buttons (page navigation action) right-aligned in the header, active page bold.
Slicers on every page (**Sync slicers** across pages): `dim_date[year_month]` (between-style, default Jan-2017 -> Aug-2018 complete months), `dim_geography[region]` (dropdown), `dim_geography[state]` (dropdown, multi-select), `fact_orders[order_status]` (dropdown, default all) . Page 2 adds `dim_product[category]` (searchable list).

### Page 1 - Executive Overview  (`previews/page1_executive_overview.png`)
| Zone | Visual | Fields | Format |
|---|---|---|---|
| Row 1 (4 cards) | Card x4 | `[Product Revenue]`, `[Sale Orders]`, `[Average Order Value]`, `[Unique Customers]` | callout 28 pt; accent bar colour navy/teal/amber/red; reference label under card: `[Freight Revenue]`, `[Cancellation Rate]`, "product only", "customer_unique_id" |
| Left middle | Clustered column | Axis `dim_date[year_month]`; Value `[Product Revenue]` | navy bars; data labels off; Y axis in R$K; filter visual to `is_full_month = 1` (or conditional colour grey for incomplete) |
| Right middle | Line + area | Axis `dim_date[year_month]`; Value `[Sale Orders]` | teal; markers on; **tooltip page** with `[Average Order Value]`, `[Revenue MoM %]` |
| Left bottom | Bar | Axis `dim_product[category]` Top N=10 by `[Product Revenue]`; Value `[Product Revenue]`, tooltip `[Category Revenue Share]` | navy, data labels R$K |
| Right bottom | Filled map / bubble map | Location `dim_geography[state]` (+lat/lng); Size `[Product Revenue]`; Tooltip `[Unique Customers]`, `[Late Delivery %]` | bubble colour `#1F3A5F` 55 % transparency; map style light |
Insight text box (optional): "Growth plateaued from Jan-2018; Nov-2017 (Black Friday) is the peak."

### Page 2 - Product Performance  (`previews/page2_product_performance.png`)
| Visual | Fields |
|---|---|
| Bar: top 15 categories | `dim_product[category]` (Top N 15), `[Product Revenue]`, label `[Category Revenue Share]` |
| Bar: items sold | category, `[Items Sold]` (Top N 10 by items) |
| Bar: average price | category, `[Avg Selling Price]` (Top 10 by revenue) |
| Line: Pareto | X `dim_product[category]` sorted by revenue; Y `[Cumulative Revenue Share (Pareto)]`; constant line at 80 % |
| Scatter | X `[Avg Selling Price]` (log), Y `[Items Sold]` (log), Size `[Product Revenue]`, Details `category`, colour `[Freight to Price Ratio]` |
| Table | category, `[Product Revenue]`, `[Category Revenue Share]`, `[Avg Selling Price]`, `[Avg Review Score]` (via items -> orders) with data bars on revenue, conditional colour on review (<4.0 red) |

### Page 3 - Customer Analytics  (`previews/page3_customer_analytics.png`)
| Visual | Fields |
|---|---|
| 4 cards | `[Customers (with a sale)]`, `[Repeat Customer Rate]`, `[Revenue from Repeat Customers %]`, median days to 2nd order (static text from `outputs/tables`, or DAX on a prepared table) |
| Column (log axis) | X `dim_customer[customer_segment]` / orders band, Y `[Customers (with a sale)]` |
| Heat-map matrix | Cohort retention: build from `outputs/tables/D_cohort_retention.csv` (import as an extra table; this one is not date-sliced) |
| Bubble map | `dim_geography[state]`, size `[Unique Customers]` |
| Bar | Top 10 states by `[Product Revenue]` |
| Column | `dim_date[weekday_name]` (sorted by `weekday_num`), `[Sale Orders]` as % of total |
| Bar | `[Average Order Value]` by state |
Callout: "97 % of customers bought once - the repeat rate is the largest structural lever (see recommendations)." Customer visuals use lifetime dim_customer measures; date slicer does not filter them (state/region slicers do via `customer_state`).

### Page 4 - Delivery and Satisfaction  (`previews/page4_delivery_satisfaction.png`)
| Visual | Fields |
|---|---|
| 4 cards | `[Avg Delivery Days]` (sub: `[Median Delivery Days]`), `[Avg Estimated Days]`, `[Late Delivery %]` (conditional colour via `[Late Rate Colour]`), `[Avg Review Score]` |
| Histogram / clustered column | bins of `fact_orders[delivery_days]` (bin size 2 d, cap 60) vs `estimated_days` -> two series via a binned calculated column |
| Line + column | X `year_month`; line `[Avg Delivery Days]`, column `[Late Delivery %]` (secondary axis) |
| Column | `fact_orders[review_score]` 1-5, `[Orders Placed]` as % of column total |
| Column | `dim_delay_bucket[delay_bucket]` (sorted), `[Avg Review Score]` - title "Delivery vs estimate and satisfaction (association, not proof of causation)" |
| Bar | `dim_geography[state]` by `[Late Delivery %]` Top N 14, visual-level filter `[Delivered Orders (measured)] >= 100` |
Drill-through page (optional): right-click a state -> orders table with delay and review.

## 4. Interactions, bookmarks, tooltips
- Edit interactions: map and state bars **filter** other visuals; KPI cards are not filtered by the Pareto visual.
- Bookmarks: "Complete months (default)", "All months incl. sparse" (toggle button via selection pane), "Nov-2017 + Feb-Mar-2018 delivery spotlight" (sets year_month slicer).
- Tooltip page "Month detail": `[Sale Orders]`, `[Product Revenue]`, `[Average Order Value]`, `[Revenue MoM %]`, `[Late Delivery %]`.

## 5. Formatting standards
Font Segoe UI (theme). Currency measures: `R$ #,0` (cards `R$ 0.00,,"M"` style via Display units Millions, 2 decimals); percentages 1 decimal; days 1 decimal. Titles in sentence case that state the metric and its population (e.g. "Late delivery rate - delivered orders only"). Max 4 theme colours per visual; red only for adverse metrics. No 3-D, no pie charts, no gradients. Alt text on every visual. Axis titles only when the unit is not obvious.

## 6. Data-quality notes to expose in a "Notes" tooltip/page
Incomplete months (Sep-Dec 2016, Sep-Oct 2018) are excluded from trends; 8 delivered orders lack a delivery timestamp (excluded, not imputed); revenue = product price only; one review per order (latest); 610 products have no category (shown as "unknown").
