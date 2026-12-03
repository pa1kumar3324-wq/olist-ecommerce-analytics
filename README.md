# Olist E-Commerce Analytics - Python, PostgreSQL and Power BI

End-to-end analysis of the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (99,441 orders, Sep-2016 to Oct-2018): audited data, a reproducible Python EDA, a PostgreSQL analytical layer with 47 business queries, a Power BI implementation package, and a business recommendations memo. Every headline number is **reconciled across Python, SQL and the raw files (64/64 checks pass)**.

## Business problem
Olist is a marketplace connecting small sellers to customers across Brazil. Leadership wants to know: *How big and how healthy is the business? What drives revenue? Do customers come back? Where does logistics fail, and does it hurt satisfaction? Where should the company invest next?*

## Headline results
| KPI | Value | Definition |
|---|---:|---|
| Product revenue | **R$ 13.49M** | SUM(price) on non-cancelled/unavailable orders; **freight excluded** |
| Freight revenue | R$ 2.24M | SUM(freight_value), same scope |
| Total payment value | R$ 15.74M | SUM(payment_value) on sale orders (= items + freight, 99.7% of orders match) |
| Sale orders / all orders | 98,207 / 99,441 | |
| Average order value | R$ 137.42 (R$ 160.24 incl. freight) | product revenue / sale orders with items |
| Items per order | 1.14 | 90% of orders are single-item |
| Unique customers | 94,990 | `customer_unique_id` (not `customer_id`) |
| Unique sellers / products | 3,053 / 32,729 | |
| Average review score | 4.09 / 5 | latest review per order |
| Cancellation rate | 0.63% | canceled / all orders |
| Avg / median delivery time | 12.6 / 10.2 days | vs. 23.7 days estimated |
| Late-delivery rate | 6.8% | delivered on a later calendar date than estimated (8.1% on strict timestamps) |
| Repeat-customer rate | 3.0% | customers with 2+ orders |

## Major findings (details: [`docs/BUSINESS_INSIGHTS.md`](docs/BUSINESS_INSIGHTS.md))
1. **Growth plateaued in 2018** - R$ 0.84-0.99M every month since Jan-2018 after the 2017 ramp-up; the +138% Jan-Aug YoY figure overstates momentum. Peak: Nov-2017 (Black Friday: 1,166 orders on one day).
2. **97% of customers buy once**; monthly cohort retention is under 1%.
3. **Delivery failures are episodic and regional**: Nov-2017, Feb-2018 and Mar-2018 contain 22% of deliveries but 48% of all late orders, with Rio de Janeiro the hot-spot (26-34% late).
4. **Late delivery is the strongest correlate of bad reviews**: 4.29 vs 2.27 average score; a third of all 1-2-star delivered orders were late (association, not proven cause).
5. **Delivery estimates are padded** (74% of orders arrive 8+ days early).
6. **Supply is concentrated in Sao Paulo** (60% of sellers); cross-state orders take 15.2 vs 8.0 days and cost 35% vs 24% of price in freight - the North/Northeast are the underserved regions.
7. **Seller revenue is concentrated** (top 10% = 67.5%) and a few large sellers have poor ratings or delivery.
8. Category attention: `office_furniture` (3.62 rating, 25% freight/price), `bed_bath_table` (volume leader, below-average rating), `cool_stuff` (+9% vs +138% market).

## Dashboard
Power BI Desktop is not available in the authoring environment, so a `.pbix` is **not** included. [`powerbi/`](powerbi) contains a complete build package (star-schema CSVs, Power Query, 50+ DAX measures, theme, [page-by-page spec](powerbi/DASHBOARD_SPEC.md)). The images below are **layout previews rendered in Python from the same data**, not Power BI screenshots.

| | |
|---|---|
| ![Executive overview](powerbi/previews/page1_executive_overview.png) | ![Product performance](powerbi/previews/page2_product_performance.png) |
| ![Customer analytics](powerbi/previews/page3_customer_analytics.png) | ![Delivery and satisfaction](powerbi/previews/page4_delivery_satisfaction.png) |

## Tools and technologies
Python 3.12 (pandas, NumPy, SciPy, matplotlib), PostgreSQL 16 (CTEs, window functions, FILTER, PERCENTILE_CONT, DISTINCT ON, ROLLUP), psycopg2, Jupyter, Power BI (DAX / Power Query M).

## Project structure
```
olist-ecommerce-analytics/
|-- README.md  PROJECT_REPORT.md  PROJECT_AUDIT.md  requirements.txt  run_all.bat  run_all.sh  .gitignore
|-- data/
|   |-- raw/                 original Olist CSVs (never modified)
|   `-- processed/           SQL/analysis-ready tables built by src/prepare_data.py
|-- src/
|   |-- config.py            paths + business rules (single source of truth)
|   |-- prepare_data.py      raw -> processed (documented corrections only)
|   |-- analysis.py          reusable, grain-safe analysis functions
|   |-- viz.py               chart theme and plots
|   |-- run_eda.py           runs the EDA -> outputs/tables, outputs/figures
|   |-- build_powerbi_data.py  star-schema export + model checks
|   |-- make_dashboard_previews.py  page layout previews
|   |-- run_sql_pipeline.py  builds PostgreSQL schema, loads data, runs all queries
|   |-- validate_sql_vs_python.py  64-check reconciliation
|   `-- legacy_checks/       original author's audit scripts (paths fixed)
|-- notebooks/01_olist_eda.ipynb   executed EDA with commentary
|-- sql/                     01_schema, 02_load_data, 03_data_validation, 04_views, 05-11 business queries
|-- powerbi/                 data/, power_query.m, DAX_measures.md, theme/, DASHBOARD_SPEC.md, previews/
|-- outputs/                 figures/ (20 charts), tables/, sql_results/, validation/
`-- docs/                    BUSINESS_INSIGHTS.md, RESUME_AND_GITHUB.md
```

## Methodology (short)
1. **Audit** raw and "cleaned" data (see [PROJECT_AUDIT.md](PROJECT_AUDIT.md)): keys, foreign keys, grain, timestamps, duplicates, completeness.
2. **Prepare** only documented corrections: collapse geolocation to one row per zip prefix, add 2 missing category translations, parse timestamps (no imputation), rename misspelt columns.
3. **Analyse** at one explicit grain per metric (item / order / payment / customer); aggregate before joining. Rules: revenue = product price on sale orders; complete months only for trends; calendar-date late rule; one review per order; `customer_unique_id` for customers.
4. **Rebuild independently in SQL** (PostgreSQL) and **reconcile** with Python and the raw files.
5. **Model for BI** as a star schema and recompute the DAX logic from the exported files.

## How to reproduce (Windows, PowerShell or cmd)
```bat
git clone <your repo>  &  cd olist-ecommerce-analytics
:: put the 9 Olist CSVs in data\raw\   (already included if you received the ZIP)
python -m venv .venv  &  .venv\Scripts\activate
run_all.bat
```
`run_all.bat` installs requirements, builds `data/processed`, runs the EDA, exports the Power BI datasets and previews. Individual steps:
```bat
python src\prepare_data.py
python src\run_eda.py
python src\build_powerbi_data.py
python src\make_dashboard_previews.py
jupyter notebook notebooks\01_olist_eda.ipynb
```
macOS/Linux: `./run_all.sh`.

## SQL execution (PostgreSQL 13+)
```bat
createdb -U postgres olist
set PGUSER=postgres& set PGPASSWORD=yourpassword& set PGDATABASE=olist
python src\run_sql_pipeline.py          :: schema, load, validation, views, all 47 queries -> outputs\sql_results\*.csv
python src\validate_sql_vs_python.py    :: Python vs SQL vs raw reconciliation -> outputs\validation\
```
Or with plain `psql`, from the **project root**: `psql -d olist -f sql/01_schema.sql`, `-f sql/02_load_data.sql`, `-f sql/04_views.sql`, then any of `sql/03`, `05`-`11` (`\copy` paths are relative to the project root). Each query is marked `-- @query ID: question`.

## Limitations
- Sep-Dec 2016 and Sep-Oct 2018 are incomplete; trends cover Jan-2017 to Aug-2018 only; only one comparable year (no real seasonality estimate).
- No cost, margin, marketing, carrier or competitor data - profitability and causes of delivery failure are out of scope.
- Delay-vs-review results are associations. Review text is not analysed. Repeat rates are right-censored.
- 260 orders have payments differing from items + freight (mostly overpaid with higher instalments; cause undocumented).
- The Power BI `.pbix` was not built (see Dashboard); DAX text was not executed, its logic was recomputed and reconciled.
- Pipeline verified on Linux with pandas 3.0 and 2.2 (identical results) and PostgreSQL 16; not run on Windows in the authoring environment.

## Data
Olist (2018). *Brazilian E-Commerce Public Dataset by Olist*, Kaggle, CC BY-NC-SA 4.0. `data/raw` is excluded from Git by default (see `.gitignore`); download the CSVs from Kaggle to rebuild.

## Resume and GitHub text
See [`docs/RESUME_AND_GITHUB.md`](docs/RESUME_AND_GITHUB.md).
