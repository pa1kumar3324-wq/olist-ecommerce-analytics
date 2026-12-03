# Resume and GitHub text

## GitHub repository description (<= 350 chars)
End-to-end Olist e-commerce analytics: audited data, reproducible Python EDA, PostgreSQL layer (47 business queries, views, constraints), Power BI star-schema/DAX package, and business recommendations. Python, SQL and raw-file results reconciled (64/64 checks).

**Topics:** `data-analysis` `python` `pandas` `postgresql` `sql` `power-bi` `dax` `eda` `e-commerce` `olist` `business-intelligence` `data-storytelling`

## Resume bullets
**Olist E-Commerce Analytics | Python, SQL (PostgreSQL), Power BI**
- Audited and analysed 99K orders / 112K items (R$ 13.5M product revenue); found that 7 of 8 "cleaned" tables were identical to raw, that geolocation held 262K duplicate rows capable of multiplying joins, and that review keys were not unique - then built a documented, reproducible pipeline.
- Designed a PostgreSQL layer (PK/FK/CHECK constraints, 7 views, 47 queries with CTEs, window functions and cohort analysis) and **reconciled Python, SQL and raw-file results with 64 automated checks**, including a mutation test proving the validator catches errors.
- Quantified business drivers: 97% one-time buyers (<1% monthly cohort retention); three months held 22% of deliveries but 48% of late orders (Rio de Janeiro hot-spot); late orders averaged a 2.27 review vs 4.29, and 32% of 1-2-star orders were late.
- Delivered a star-schema Power BI package (DAX measures, Power Query, theme, 4-page spec) and prioritised recommendations on retention, delivery capacity, Northeast fulfilment and seller management.

## One-line version
Built an audited, reconciled Python + PostgreSQL + Power BI analytics project on 99K Olist orders, surfacing retention, delivery and regional-fulfilment opportunities.

## 60-second interview story
"The data looked clean, but my audit showed the 'cleaned' files were the raw files, geolocation had 262K duplicate rows and review IDs weren't unique - any of which silently inflates revenue in a join. So I fixed grain first, defined revenue precisely (price only, excluding cancelled orders), rebuilt every KPI independently in PostgreSQL and reconciled to the cent. The business story: growth plateaued in 2018, 97% of customers never return, and delivery failures cluster in a few months and in Rio - where late orders average a 2.3-star review. I'd tackle retention and delivery capacity first, and I'm explicit that the data can't tell me margins or the cause of the delays."
