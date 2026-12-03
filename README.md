# Olist E-Commerce Analytics
### Turning 99K+ Brazilian E-Commerce Orders into Business Insights

An end-to-end business analytics project using **Python, PostgreSQL, SQL and Power BI** to investigate revenue performance, customer retention, product categories, seller performance, delivery operations and customer satisfaction.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![Status](https://img.shields.io/badge/Status-Completed-success)]()

---

## Project Overview

Olist is a Brazilian e-commerce marketplace connecting small businesses and sellers with customers across Brazil.

The objective of this project was to approach the dataset from a business analyst's perspective and answer questions that could influence real business decisions:

- How is the marketplace performing financially?
- Is revenue growth sustainable?
- Which product categories and sellers contribute most to revenue?
- Are customers returning after their first purchase?
- Which regions experience delivery problems?
- How strongly is delivery performance associated with customer satisfaction?
- Where should the business prioritise operational improvements?

The analysis covers **99,441 orders** from September 2016 to October 2018.

Rather than stopping at exploratory data analysis, the project builds a reproducible analytical pipeline, independently implements business logic in PostgreSQL, validates results across multiple sources and prepares a Power BI dashboard implementation.

## Business Performance at a Glance

| Metric | Result |
|---|---:|
| Product Revenue | **R$ 13.49M** |
| Freight Revenue | R$ 2.24M |
| Total Payment Value | R$ 15.74M |
| Orders | 99,441 |
| Sale Orders | 98,207 |
| Unique Customers | 94,990 |
| Unique Sellers | 3,053 |
| Unique Products | 32,729 |
| Average Order Value | R$ 137.42 |
| Average Review Score | 4.09 / 5 |
| Repeat Customer Rate | 3.0% |
| Cancellation Rate | 0.63% |
| Average Delivery Time | 12.6 days |
| Late Delivery Rate | 6.8% |

*Metric definitions and populations matter: product revenue excludes freight and excludes cancelled/unavailable orders. Average order value is product revenue divided by sale orders with items.*

## Key Business Insights

### 1. Revenue Growth Has Plateaued

- Revenue reached a monthly range of approximately R$ 0.84M–R$ 0.99M from January 2018 onward.
- November 2017 was the peak revenue month.
- The strong year-over-year growth figure during early 2018 needs context: it follows the marketplace's rapid expansion during 2017.

**Business implication:** Focus on improving revenue from the existing customer base and identifying sustainable growth opportunities rather than relying solely on historical growth rates.

### 2. Customer Retention Is a Major Opportunity

- Approximately 97% of customers made only one purchase.
- The repeat-customer rate is approximately 3%.
- Monthly cohort retention remains below 1%.

**Business implication:** Customer retention deserves attention through post-purchase engagement, loyalty initiatives and targeted repeat-purchase campaigns.

### 3. Delivery Performance Is a Regional Challenge

- Approximately 6.8% of measured deliveries were late under the project's calendar-date definition.
- Rio de Janeiro emerged as a regional delivery-performance hotspot, with late-delivery rates around 26–34% in the analysed state-level comparisons.
- Cross-state orders take longer and have higher freight costs relative to product price.

**Business implication:** Investigate regional fulfilment performance, seller distribution and logistics coverage, particularly in underserved regions.

### 4. Late Deliveries Are Strongly Associated With Poor Reviews

| Delivery group | Average review score |
|---|---:|
| On-time deliveries | 4.29 |
| Late deliveries | 2.27 |

A substantial share of low-rated delivered orders experienced late delivery.

**Business implication:** Delivery reliability should be treated as an important customer-experience metric.

*This is an observed association, not proof that delivery delays alone cause poor reviews.*

### 5. Seller and Product Concentration

- The top 10% of sellers account for approximately 67.5% of seller revenue.
- Around 60% of sellers are located in São Paulo.
- Certain categories show weaker customer ratings and relatively high freight costs.

**Business implication:** Monitor seller concentration risk, evaluate category-level profitability drivers and identify opportunities to improve regional supply coverage.

For the complete analysis and recommendations, see [`docs/BUSINESS_INSIGHTS.md`](docs/BUSINESS_INSIGHTS.md).

---

## Analytical Dashboards

The project includes four dashboard page previews designed around business questions and executive decision-making.

These are Python-rendered layout previews using the analytical outputs, not screenshots of a completed Power BI Desktop report.

### Executive Overview
![Executive Overview](powerbi/previews/page1_executive_overview.png)

### Product Performance
![Product Performance](powerbi/previews/page2_product_performance.png)

### Customer Analytics
![Customer Analytics](powerbi/previews/page3_customer_analytics.png)

### Delivery & Customer Satisfaction
![Delivery and Satisfaction](powerbi/previews/page4_delivery_satisfaction.png)

**Power BI implementation:** The repository includes star-schema datasets, Power Query transformations, 50+ documented DAX measures, a theme and detailed page-by-page dashboard specifications.

A finished `.pbix` file is not included.

---

## Technical Implementation

### 1. Data Quality and Preparation

Before analysing the data, I audited its structure and integrity.

The work included:

- Primary-key and foreign-key validation.
- Duplicate and missing-value investigation.
- Timestamp and order-status checks.
- Dataset grain analysis.
- Documented data corrections.
- Consistent treatment of incomplete records.

The pipeline prepares analysis-ready datasets without silently imputing missing timestamps or modifying the original raw files.

### 2. Python Analytics

Used Python to perform:

- Exploratory data analysis.
- Revenue and order trend analysis.
- Product and category performance analysis.
- Customer purchase frequency and cohort analysis.
- Seller performance analysis.
- Delivery and review analysis.
- Data visualisation and export.

Libraries: Pandas, NumPy, SciPy and Matplotlib.

### 3. PostgreSQL and SQL

Rebuilt the business analysis independently using PostgreSQL.

SQL techniques include:

- Joins and aggregations.
- Common Table Expressions (CTEs).
- Window functions.
- Conditional aggregation and `FILTER`.
- Percentiles and statistical summaries.
- `DISTINCT ON`.
- `ROLLUP`.
- Analytical views and reusable queries.

The repository contains **47 business queries** covering revenue, products, customers, sellers, payments, geography, delivery and satisfaction.

### 4. Cross-Validation

One of the important parts of this project was ensuring that the business metrics were trustworthy.

The Python and SQL implementations were independently reconciled against the raw data.

**64 out of 64 validation checks passed.**

This helps ensure that headline metrics are consistent across the analytical implementations.

### 5. Power BI Data Modelling

Prepared a star-schema analytical layer with:

- Fact and dimension tables.
- Power Query transformations.
- Documented DAX measures.
- KPI definitions.
- Dashboard specifications.
- Visual layout previews.

---

## Technology Stack

| Technology | Application |
|---|---|
| Python | Data preparation, analysis and visualisation |
| Pandas | Data manipulation and aggregation |
| NumPy | Numerical operations |
| SciPy | Statistical analysis |
| Matplotlib | Data visualisation |
| PostgreSQL | Relational database and analytical queries |
| SQL | Business metrics and analytical reporting |
| Power BI | Dashboard implementation package |
| DAX | Business measures |
| Power Query M | Data transformation |
| Jupyter Notebook | Exploratory analysis |
| Git & GitHub | Version control |

---

## Repository Structure

```text
olist-ecommerce-analytics/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   └── 01_olist_eda.ipynb
│
├── src/
│   ├── config.py
│   ├── prepare_data.py
│   ├── analysis.py
│   ├── viz.py
│   ├── run_eda.py
│   ├── run_sql_pipeline.py
│   ├── validate_sql_vs_python.py
│   ├── build_powerbi_data.py
│   └── make_dashboard_previews.py
│
├── sql/
│   ├── 01_schema.sql
│   ├── 02_load_data.sql
│   ├── 03_data_validation.sql
│   ├── 04_views.sql
│   └── ... business analysis queries
│
├── powerbi/
│   ├── data/
│   ├── previews/
│   ├── theme/
│   ├── DAX_measures.md
│   ├── power_query.m
│   └── DASHBOARD_SPEC.md
│
├── outputs/
│   ├── figures/
│   ├── tables/
│   ├── sql_results/
│   └── validation/
│
├── docs/
│   ├── BUSINESS_INSIGHTS.md
│   └── RESUME_AND_GITHUB.md
│
├── PROJECT_AUDIT.md
├── PROJECT_REPORT.md
├── requirements.txt
├── run_all.bat
└── run_all.sh
```

---

## Running the Project Locally

### Prerequisites

- Python 3.10+
- PostgreSQL 13+ (for SQL analysis)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/pa1kumar3324-wq/olist-ecommerce-analytics.git

cd olist-ecommerce-analytics
```

### 2. Set up the Python environment

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Add the dataset

Download the Brazilian E-Commerce Public Dataset by Olist from Kaggle.

Place the nine original CSV files inside:

```text
data/raw/
```

The raw and processed datasets are excluded from Git by default.

### 4. Run the analytical pipeline

Windows:

```powershell
run_all.bat
```

macOS/Linux:

```bash
chmod +x run_all.sh
./run_all.sh
```

### 5. Run the PostgreSQL analysis

Create a PostgreSQL database named `olist`, configure your connection environment variables and execute:

```bash
python src/run_sql_pipeline.py
```

Then run the reconciliation:

```bash
python src/validate_sql_vs_python.py
```

See the project documentation for detailed database setup and execution instructions.

---

## Dataset

**Brazilian E-Commerce Public Dataset by Olist**

Source: [Kaggle - Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

The dataset contains information about customers, orders, order items, payments, reviews, products, sellers, geolocation and product category translations.

License: CC BY-NC-SA 4.0.

---

## Limitations and Analytical Considerations

- The dataset covers an incomplete period at its beginning and end. Revenue trend comparisons use complete months from January 2017 to August 2018.
- The dataset does not contain product costs, marketing expenditure, carrier-level data or competitor information. Profitability and causal attribution are therefore outside the scope of this analysis.
- Delivery delays and review scores show an association, not proven causation.
- Repeat-purchase metrics are limited by the observation window.
- Some payment values do not reconcile exactly with item and freight values; these discrepancies are documented rather than silently corrected.
- The Power BI DAX definitions are documented, but the `.pbix` implementation has not been executed in Power BI Desktop.

---

## About This Project

This project demonstrates an end-to-end analytical workflow, from raw data auditing and preparation to SQL analysis, validation, business interpretation and dashboard design.

The emphasis is not just on calculating metrics, but on defining them correctly, validating them independently and translating the results into actionable business recommendations.

**Built as a Data Analyst portfolio project.**

---

*If you find this project interesting, feel free to explore the SQL scripts, analytical outputs and business insights.*
