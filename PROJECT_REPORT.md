# Project report - Olist E-Commerce Analytics

## 1. Objectives
1. Audit an in-progress Olist analytics project and correct genuine data issues without overwriting working components.
2. Measure business performance with precisely defined KPIs (product revenue vs freight vs payment value vs order value kept distinct).
3. Explain sales, product, customer, delivery, satisfaction and payment behaviour, and turn them into evidence-based recommendations.
4. Rebuild the analysis independently in PostgreSQL and reconcile it to Python and the raw files.
5. Prepare a Power BI implementation (model, measures, layouts) and a reproducible, GitHub-ready repository.

## 2. Data and methodology
**Source.** Nine Olist CSVs: customers (99,441), orders (99,441), order items (112,650), payments (103,886), reviews (99,224), products (32,951), sellers (3,095), geolocation (1,000,163) and the category translation (71 rows). Orders span 2016-09-04 to 2018-10-17.

**Grain discipline.** The dataset mixes grains: a customer has one `customer_id` *per order*; an order has several items, possibly several payments, and sometimes several reviews. All analysis therefore (a) fixes the grain of each metric, (b) aggregates to that grain *before* joining, and (c) asserts that row counts are unchanged after joins (`validate=` arguments in pandas; row-count checks in SQL).

**Business rules** (centralised in `src/config.py`, mirrored in `sql/04_views.sql`):
| Rule | Definition | Why |
|---|---|---|
| Sale order | status not `canceled`/`unavailable` | cancelled/unavailable items are not revenue (R$ 97k excluded; disclosed) |
| Revenue | SUM(price); freight separate; payment value separate | the three differ by design (R$ 13.49M / 2.24M / 15.74M) |
| Customer | `customer_unique_id` | 99,441 customer_ids are only 96,096 people (94,990 with a sale) |
| Complete months | Jan-2017 to Aug-2018 | 2016 and Sep/Oct-2018 are extract edges (no Nov-2016 orders at all) |
| Delivery measured | status `delivered` with a customer timestamp (96,470) | 8 delivered orders lack the timestamp: excluded, never imputed |
| Late | delivered calendar date > estimated date | estimate is stored at 00:00; timestamp comparison overstates lateness (8.1% vs 6.8%) |
| Review | latest review per order | 547 orders have >1 review; review_id is reused across orders |
| Category | English translation; 2 manual additions; missing -> `unknown` | 610 products have no category |

## 3. Data preparation
The existing "cleaned" files were found to be identical to raw (except one cosmetic timestamp format). `src/prepare_data.py` rebuilds the processed layer from raw and applies only justified changes: parse timestamps; rename two misspelt columns; add two category translations; and collapse geolocation (261,831 duplicates, 42 impossible coordinates, accent variants) to one row per zip prefix (19,010 rows) so that geography can never multiply rows. Full table of findings: `PROJECT_AUDIT.md`.

## 4. Exploratory data analysis (Python)
Code: `src/analysis.py`, `src/run_eda.py`, `notebooks/01_olist_eda.ipynb`; 20 charts in `outputs/figures`.

**A. Overall.** R$ 13.49M product revenue; R$ 2.24M freight; R$ 15.74M payments; 98,207 sale orders; 112,101 items; AOV R$ 137.42 (160.24 with freight); 1.14 items/order; 94,990 customers; 3,053 sellers; 32,729 products; review 4.09; cancellation 0.63%.

**B. Sales.** Revenue grew from R$ 0.12M (Jan-2017) to R$ 1.00M (Nov-2017, Black Friday: 1,166 orders on 24-Nov) then plateaued at R$ 0.84-0.99M in 2018 (Mar-May avg R$ 0.99M, Jun-Aug R$ 0.86M). Like-for-like Jan-Aug: +138% revenue, +137% orders, but the YoY rate decays from +687% to +49%. AOV is stable at R$ 125-153. Orders peak Monday-Tuesday (16%) and trough on Saturday (11%).

**C. Products.** 74 categories; 8 make 50% and 18 make 80% of revenue. Top by revenue: health_beauty R$ 1.26M (9.3%), watches_gifts R$ 1.20M (8.9%), bed_bath_table R$ 1.04M (7.7%), sports_leisure, computers_accessories. By orders: bed_bath_table (9,399), health_beauty, sports_leisure. Highest average price: computers (R$ 1,098, 203 items). Mid-price categories (R$ 80-150) deliver 70% of revenue; low-price categories pay freight equal to ~29% of price. cool_stuff grew +9% Jan-Aug YoY vs +138% overall.

**D. Customers.** 97.0% one-time; 3.04% repeat (2,888), 5.6% of revenue; max 16 orders by one customer; median 28 days to the 2nd order (896 within a day); cohort retention <1%; top 10% of customers = 41% of revenue (basket size, not loyalty). SP = 38.3% of revenue; SP+RJ+MG = 63%.

**E. Delivery.** Mean 12.6 / median 10.2 / p90 23.1 days vs estimate 23.7; 6.8% late (mean 10.6 days late, 44% of late orders 8+ days). Slowest: AM 26.4, AL 24.5, PA 23.8 days; fastest: SP 8.8. Late-rate peaks: Nov-2017 12.4%, Feb-2018 14.1%, Mar-2018 19.0% (RJ 26-34%).

**F. Satisfaction.** 57.8% five-star, 14.7% one-two stars. On-time/early 4.29 vs late 2.27; Spearman rho -0.18 (days late) and -0.23 (delivery days); delivery-delay buckets drop from 4.32 (8+ days early) to ~1.7 (8+ days late). 1-2-star orders are more often multi-item, multi-seller and costlier to ship. Lowest-rated large categories: office_furniture 3.62; states: AL/MA/SE ~3.8. *Association only.*

**G. Payments.** Credit card 78.3% of value / 77% of orders; boleto 17.9% / 20%; voucher 2.4%; debit 1.4%. 67% of card payments use 2+ instalments (avg 1.7 under R$ 50, 7.8 above R$ 1,000). Payments equal items + freight on 99.74% of orders; 2.25% of orders split payment (card + voucher).

## 5. SQL analysis (PostgreSQL)
`sql/01_schema.sql` defines 9 tables with PK, FK, CHECK and indexes; `02_load_data.sql` loads via `\copy`; `03_data_validation.sql` runs 29 integrity/reconciliation checks (0 FAIL; INFO rows document known source properties); `04_views.sql` builds 7 views at explicit grain; `05-11_*.sql` contain 47 queries, each headed by its business question: headline KPIs, monthly trend with LAG / running totals / moving average, like-for-like YoY with FILTER and ROLLUP, peak days with RANK, category Pareto and ABC classes, price tiers, state x category ROW_NUMBER, repeat-customer and cohort analysis, NTILE concentration (customers and sellers), seller scorecards (HAVING, subqueries), same-state vs cross-state fulfilment, delivery percentiles (PERCENTILE_CONT), delay buckets (CASE), time-in-stage analysis, payment reconciliation, instalment behaviour, boleto dependence, regional roll-ups, geolocation coverage (anti-join). `src/run_sql_pipeline.py` executes everything and exports each result to CSV.

**Validation.** `src/validate_sql_vs_python.py` compares 64 values between SQL, Python and (for revenue and orders) a third implementation that reads only the raw CSVs: all pass (`outputs/validation/validation_report.md`). A mutation test confirmed the validator detects a R$ 10 or a one-order error. The join-multiplication risk is demonstrated: naively joining items to payments inflates revenue by R$ 617k.

## 6. Dashboard design
A Power BI package rather than a `.pbix` (Power BI Desktop unavailable): star schema with `fact_orders` as the hub (9 tables, relationships verified for orphans and duplicate keys), Power Query with a single `DataFolder` parameter, 50+ DAX measures (logic recomputed from the exported CSVs: 12/12 reconcile), a custom theme (navy/teal/amber/red palette, Segoe UI), synced slicers (period, region, state, status) and four pages - Executive Overview, Product Performance, Customer Analytics, Delivery & Satisfaction - specified visual by visual in `powerbi/DASHBOARD_SPEC.md`, with data-quality notes surfaced on the page (incomplete months greyed out; revenue definition in the subtitle). Layout previews were rendered from the real data.

## 7. Findings and recommendations (summary)
Full finding / evidence / implication / recommendation write-ups: `docs/BUSINESS_INSIGHTS.md`.
| # | Finding | Recommendation |
|---|---|---|
| 1 | Growth plateaued since Jan-2018 (R$ 0.84-0.99M/month) | Track like-for-like monthly growth; target specific levers instead of extrapolating 2017 |
| 2 | Black Friday peak coincides with delivery stress | Capacity-plan and widen estimates before peaks; daily late-rate monitoring |
| 3 | 97% one-time buyers; cohort retention <1% | Pilot ~30-day post-purchase programme with holdout, starting in higher-repeat categories |
| 4 | Late deliveries cluster in 3 months and in Rio (48% of late orders in 22% of deliveries) | Lane-level late-rate alerts; RJ carrier review; seller hand-off SLAs |
| 5 | Late orders review 2.27 vs 4.29; 1/3 of 1-2-star orders were late | Proactive delay notices and compensation; analyse review text for the other two-thirds |
| 6 | Estimates padded (74% arrive 8+ days early) | Controlled test of tighter state-specific estimates |
| 7 | 60% of sellers in SP; cross-state is slower and costlier; North/Northeast underserved | Recruit sellers / hub in the Northeast; freight-SLA programme |
| 8 | Top 10% of sellers = 67.5% of revenue; 7 material sellers underperform | Seller scorecards and improvement plans |
| 9 | office_furniture and bed_bath_table weak ratings; cool_stuff stalled | Quality/logistics review; investigate cool_stuff |
| 10 | 90% single-item orders; high freight burden on cheap items; instalments scale with ticket | Bundles / free-shipping thresholds; promote instalments on high-ticket categories |

## 8. Limitations
- **Coverage:** one marketplace sample; trends rely on 20 complete months; one comparable year, so seasonality and trend cannot be separated; Sep-2018 onward is nearly empty.
- **Missing information:** no cost, margin, marketing spend, carrier, promotion or competitor data; review text not analysed; therefore profitability, ROI and the *causes* of delivery problems are not assessed.
- **Inference:** delay-vs-review and every region/category pattern are associations; repeat rates are right-censored; seller/category averages are only ranked above minimum volumes (100 orders; 300 reviews for categories).
- **Source data quirks left unmodified (documented):** 260 orders with payments differing from items + freight; 189 orders with inconsistent timestamps; 8 delivered orders lacking a delivery timestamp; 610 products without a category; zip-prefix leading zeros lost in the source.
- **Tooling:** no `.pbix`; DAX text not executed; Windows run not performed in the authoring environment.

## 9. Conclusion
Olist is a sizeable, well-reviewed marketplace whose growth stalled after a strong 2017, whose customers almost never return, and whose delivery network fails episodically and regionally - with those failures strongly associated with the worst reviews. The most defensible next steps are (1) retention experiments, (2) delivery-capacity monitoring and regional fulfilment, and (3) seller/category quality management. Analytically, the project's key contribution is rigour: explicit grain and KPI definitions, documented handling of source issues, and a three-way reconciliation (Python, SQL, raw files) showing the reported numbers can be trusted.
