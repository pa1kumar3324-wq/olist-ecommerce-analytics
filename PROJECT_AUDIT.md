# Project audit

Audit of the uploaded `Commerce_business_analysis.zip` (36 entries, ~251 MB unzipped) and a log of every correction and addition made.
Every statement is backed by a check against the actual files; scripts that reproduce the checks are in `src/legacy_checks/` and `sql/03_data_validation.sql`.

## 1. Original state

| Area | What existed | Assessment |
|---|---|---|
| `Data/Raw/` | 9 original Olist CSVs | complete, untouched |
| `Data/Processed/` | 9 "cleaned" CSVs | **Only `orders_cleaned.csv` differs from raw - and only by dropping the `00:00:00` suffix on the estimated-delivery date.** The other 7 tables (+ the translation table) are **byte-identical to raw**. "Cleaned" therefore overstated what had been done. |
| `Data/processing methods/` | 6 inspection scripts | Useful audit logic (key, FK, order-status checks). Paths were inconsistent: some assumed the working directory was the project root (`Data/Raw/...`), some `..` (`../Raw/...`), one wrote to `..\processed` (lower-case) while the folder is `Processed` - fails on case-sensitive systems; `data_inspect.py` used a Windows backslash literal `"Data\Raw"`. |
| `Notebooks/eda.py` | 31 lines: revenue, orders, AOV, monthly revenue/orders | Found no errors in syntax, but KPI logic mixed granularities (see 3). Not a notebook. Plots via `plt.show()` only, nothing saved. |
| `readme.md` | 2 bytes (empty) | missing |
| `Requirements.txt` | 0 bytes | missing |
| `Sql/`, `Reports/`, `Dashboards/` | empty folders | missing: all SQL, reports, dashboards |

## 2. What already worked (preserved)
- Raw data integrity: all primary keys unique (`customer_id`, `order_id`, `(order_id, order_item_id)`, `product_id`, `seller_id`); **0 orphan** customers, products, sellers, order-items-to-orders, payments-to-orders, reviews-to-orders.
- Correct, important discovery by the author: `customer_unique_id` (96,096) < `customer_id` (99,441).
- Correct, important discovery by the author: 8 `delivered` orders lack a delivery timestamp (2 lack a carrier date, 14 lack an approval timestamp; 11 of the 14 fall on 17-19 Feb 2017 (8 on 18-Feb), a clustered gap that points to a system issue, though the cause is not documented).
- Decision not to impute missing timestamps - kept and extended.
- The audit scripts themselves (kept in `src/legacy_checks/`, paths fixed only).

## 3. Issues found (and how each was handled)

| # | Finding (verified) | Severity | Action |
|---|---|---|---|
| 1 | "Cleaned" tables identical to raw (see above) | Documentation / trust | New reproducible `src/prepare_data.py`; processed layer rebuilt from raw; unchanged tables are verified identical in `validation_report.md` |
| 2 | **Geolocation**: 1,000,163 rows for 19,015 zip prefixes; **261,831 exact duplicate rows**; 42 coordinates outside Brazil; city spelling variants (`sao paulo` / `são paulo`); 8 zip prefixes map to >1 state. Joining it directly to customers/sellers would multiply rows | High (silent row multiplication) | Collapsed to one row per zip prefix (mean lat/lng of in-Brazil points, accent-stripped modal city/state) -> 19,010 rows (5 prefixes had only invalid points). Never joined at row level. |
| 3 | Original EDA: `total_revenue = SUM(price)` over **all** order statuses, divided by **all** 99,441 orders (incl. 775 orders with no items) -> R$ 13.59M / 99,441 = R$ 136.68 "AOV"; no freight or payment separation; "unique customers" not computed | Medium | KPIs redefined with explicit scope: sale orders only (R$ 13.494M), AOV over orders with items (R$ 137.42), freight/payment kept separate. Cancelled/unavailable gross value (R$ 97k) disclosed. |
| 4 | **Reviews**: 789 `review_id` values are reused across two different orders (1,603 rows); 547 orders have >1 review (202 with different scores). `review_id` is not a primary key; naive joins duplicate orders | High | Composite key `(review_id, order_id)`; analysis uses the *latest* review per order (documented tie-break); raw rows kept |
| 5 | **Translation table** lacks 2 categories used by products (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`); 610 products (1.4% of items, 1.3% of revenue) have no category | Medium | 2 translations added and flagged (`is_manual_addition`); missing categories shown as `unknown` (not dropped or guessed) |
| 6 | **Incomplete periods**: 4 orders in Sep-2016, 324 in Oct-2016, 1 in Dec-2016, **no orders in Nov-2016**; only 20 orders in Sep/Oct-2018 | High (misreads as decline) | Trend statements restricted to Jan-2017..Aug-2018; sparse months flagged in tables, charts and Power BI (`is_full_month`) |
| 7 | **Orders without items**: 775 (603 unavailable, 164 canceled, 5 created, 2 invoiced, 1 shipped); 1 delivered order has no payment | Medium | Kept; `has_items` flag; order-level averages use orders with items |
| 8 | **Payments vs items+freight**: equal for 98,405 of 98,665 orders (99.74%); 260 differ (241 overpaid) with higher instalments (avg 6.2 vs 2.9); 3 payments typed `not_defined` with value 0; 9 zero-value payments | Low | Documented; not altered. Cause (instalment interest?) not in data - stated as a hypothesis only |
| 9 | **Timestamp anomalies**: 166 carrier dates before purchase; 23 customer deliveries before carrier pickup (189 distinct orders flagged) | Low | Flagged (`timestamp_anomaly`); excluded only from stage-timing (hand-off vs transit); total delivery time unaffected |
| 10 | **Late-delivery definition trap**: `order_estimated_delivery_date` is always at 00:00:00, so comparing timestamps counts same-day deliveries as late (8.11% vs 6.77%) | Medium | Calendar-date rule used as primary; strict rule reported as sensitivity |
| 11 | Zip prefixes stored as integers (leading zeros lost, e.g. `01037` -> 1037) consistently in all tables; 278 customer / 7 seller prefixes have no geolocation record | Low | Left consistent; relationship kept "soft" (no FK); impact quantified (0.27% of revenue) |
| 12 | Source column typos `product_name_lenght`, `product_description_lenght` | Cosmetic | Renamed to `*_length` in the processed layer (only column renames) |
| 13 | Legacy script paths (see 1) | Reproducibility | Fixed, centralised in `src/config.py`; legacy scripts only had paths changed |

Checked and **not** a problem: no negative or zero item prices/freight; no deliveries before purchase; no review answered before creation; no duplicate rows outside geolocation; all `order_status` values valid.

## 4. What was added
| Deliverable | Location |
|---|---|
| Reproducible pipeline (config, prepare, analysis library, EDA runner, charts) | `src/` |
| 20 charts, 30+ result tables, KPI JSON | `outputs/figures`, `outputs/tables` |
| Executed EDA notebook | `notebooks/01_olist_eda.ipynb` |
| PostgreSQL layer: schema (PK/FK/CHECK), loader, validation, 7 views, 47 business queries | `sql/01..11_*.sql`, `src/run_sql_pipeline.py` |
| Python <-> SQL <-> raw reconciliation (64 checks) | `src/validate_sql_vs_python.py`, `outputs/validation/` |
| Power BI package: star schema CSVs, Power Query, DAX, theme, spec, 4 page previews | `powerbi/` |
| Business insights, README, project report, requirements, gitignore, run scripts | `docs/`, root |

## 5. What was validated
- **64/64** Python-vs-SQL-vs-raw checks pass (headline KPIs, 24 monthly rows, 74 categories, 27 states, repeat-customer metrics, cohort retention, delivery KPIs, review buckets, payment methods and reconciliation). A mutation test (injecting a R$ 10 error and a 1-order error) was caught by the validator.
- SQL layer executed on **PostgreSQL 16.15**: schema + constraints load without violations; 29 integrity checks: 0 FAIL (INFO rows are the documented source properties above); 47 queries run, 0 errors.
- Join safety proven in SQL: a naive `order_items JOIN order_payments` inflates `SUM(price)` by R$ 617k (+4.5%) because split payments duplicate items; a naive `JOIN order_reviews` distorts it by -R$ 64k (orders without reviews vanish while multi-review orders duplicate) - which is why every query aggregates to one grain first.
- Power BI datasets: all 9 relationships have 0 orphan keys and 0 duplicate dimension keys; 12 measure definitions recomputed from the exported CSVs equal the validated KPIs.

## 6. Not completed / limitations
- **No `.pbix`**: Power BI Desktop is not available here. Delivered instead: modelled data, Power Query, DAX, theme, page-by-page spec and Python-rendered previews. DAX text itself was not executed (its *logic* was recomputed and reconciled).
- Review comment text is not analysed (no NLP); 59% of reviews have no message.
- No margin, marketing or carrier data - profitability and causes of delivery failure cannot be assessed.
- Pipeline tested on Linux (Python 3.12, PostgreSQL 16, pandas 3.0 and 2.2); a Windows run was not possible here, but all paths use `pathlib` and the batch file mirrors the shell script.
