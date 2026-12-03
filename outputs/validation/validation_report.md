# Validation report - Python vs SQL vs raw files

**64 of 64 checks passed, 0 failed.**

| Area | Check | Python | SQL / raw | Abs. diff | Status |
|---|---|---:|---:|---:|:---:|
| Headline KPIs | sale orders | 98,207 | 98,207 | 0 | PASS |
| Headline KPIs | total orders | 99,441 | 99,441 | 0 | PASS |
| Headline KPIs | product revenue | 13,494,400.74 | 13,494,400.74 | 0 | PASS |
| Headline KPIs | freight revenue | 2,241,126.29 | 2,241,126.29 | 0 | PASS |
| Headline KPIs | total order value | 15,735,527.03 | 15,735,527.03 | 0 | PASS |
| Headline KPIs | total payment value | 15,739,137.01 | 15,739,137.01 | 0 | PASS |
| Headline KPIs | items sold | 112,101 | 112,101 | 0 | PASS |
| Headline KPIs | AOV (product) | 137.4189 | 137.42 | 0.0011 | PASS |
| Headline KPIs | AOV (incl. freight) | 160.2412 | 160.24 | 0.0012 | PASS |
| Headline KPIs | items per order | 1.1416 | 1.1416 | 0 | PASS |
| Headline KPIs | unique customers | 94,990 | 94,990 | 0 | PASS |
| Headline KPIs | unique sellers | 3,053 | 3,053 | 0 | PASS |
| Headline KPIs | unique products | 32,729 | 32,729 | 0 | PASS |
| Headline KPIs | avg review score | 4.0864 | 4.0864 | 0 | PASS |
| Headline KPIs | cancellation rate (%) | 0.6285 | 0.6285 | 0 | PASS |
| Raw-file check | product revenue straight from raw CSVs | 13,494,400.74 | 13,494,400.74 | 0 | PASS |
| Raw-file check | total orders straight from raw CSV | 99,441 | 99,441 | 0 | PASS |
| Raw-file check | all-status gross item price from raw CSV | 13,591,643.7 | 13,591,643.7 | 0 | PASS |
| Source fidelity | customers: processed == raw (shape and every value) | 1 | 1 | 0 | PASS |
| Source fidelity | order_items: processed == raw (shape and every value) | 1 | 1 | 0 | PASS |
| Source fidelity | order_payments: processed == raw (shape and every value) | 1 | 1 | 0 | PASS |
| Source fidelity | order_reviews: processed == raw (shape and every value) | 1 | 1 | 0 | PASS |
| Source fidelity | sellers: processed == raw (shape and every value) | 1 | 1 | 0 | PASS |
| Monthly | months compared | 24 | 24 | 0 | PASS |
| Monthly | max abs diff in monthly orders | 0 | 0 | 0 | PASS |
| Monthly | max abs diff in monthly revenue (R$) | 0 | 0 | 0 | PASS |
| Monthly | max abs diff in monthly AOV (R$) | 0.0046 | 0 | 0.0046 | PASS |
| Monthly | sum of monthly revenue == total revenue | 13,494,400.74 | 13,494,400.74 | 0 | PASS |
| Categories | category count | 74 | 74 | 0 | PASS |
| Categories | sum of category revenue == total revenue (Python) | 13,494,400.74 | 13,494,400.74 | 0 | PASS |
| Categories | sum of category revenue == total revenue (SQL) | 13,494,400.74 | 13,494,400.74 | 0 | PASS |
| Categories | max abs diff category revenue (R$) | 0 | 0 | 0 | PASS |
| Categories | max abs diff category order counts | 0 | 0 | 0 | PASS |
| Categories | max abs diff category avg review | 0.0005 | 0 | 0.0005 | PASS |
| Customers | repeat customers | 2,888 | 2,888 | 0 | PASS |
| Customers | one-time customers | 92,102 | 92,102 | 0 | PASS |
| Customers | revenue share of repeat customers (%) | 5.5615 | 5.56 | 0.0015 | PASS |
| Customers | median days between 1st and 2nd order | 28.1176 | 28.1 | 0.0176 | PASS |
| Customers | customer_id records minus persons == identity re-use (SQL internal) | 3,345 | 3,345 | 0 | PASS |
| Customers | max abs diff 1-month cohort retention (pp) | 0.0044 | 0 | 0.0044 | PASS |
| Geography | states compared | 27 | 27 | 0 | PASS |
| Geography | max abs diff state revenue (R$) | 0 | 0 | 0 | PASS |
| Geography | max abs diff state orders | 0 | 0 | 0 | PASS |
| Delivery | orders measured | 96,470 | 96,470 | 0 | PASS |
| Delivery | avg delivery days | 12.5582 | 12.558 | 0.0002 | PASS |
| Delivery | median delivery days | 10.2175 | 10.217 | 0.0005 | PASS |
| Delivery | p90 delivery days | 23.0964 | 23.096 | 0.0004 | PASS |
| Delivery | avg estimated days | 23.7363 | 23.736 | 0.0003 | PASS |
| Delivery | late rate % (calendar-date rule) | 6.7731 | 6.773 | 0.0001 | PASS |
| Delivery | late rate % (strict timestamp) | 8.1124 | 8.112 | 0.0004 | PASS |
| Delivery | excluded: delivered but no customer timestamp | 8 | 8 | 0 | PASS |
| Delivery | max abs diff state avg delivery days | 0.0048 | 0 | 0.0048 | PASS |
| Delivery | max abs diff state late rate (pp) | 0.0049 | 0 | 0.0049 | PASS |
| Satisfaction | max abs diff review-score counts | 0 | 0 | 0 | PASS |
| Satisfaction | max abs diff orders per delay bucket | 0 | 0 | 0 | PASS |
| Satisfaction | max abs diff avg review per delay bucket | 0.0004 | 0 | 0.0004 | PASS |
| Payments | max abs diff total value by method (R$) | 0 | 0 | 0 | PASS |
| Payments | max abs diff distinct orders by method | 0 | 0 | 0 | PASS |
| Payments | orders compared in reconciliation | 98,665 | 98,665 | 0 | PASS |
| Payments | orders matching items+freight within R$0.05 | 98,405 | 98,405 | 0 | PASS |
| Payments | orders paid more than items+freight | 241 | 241 | 0 | PASS |
| Sellers | top-decile seller revenue share (%) | 67.5001 | 67.5 | 0.0001 | PASS |
| Join safety | SQL integrity checks failing | 0 | 0 | 0 | PASS |
| Join safety | naive items-JOIN-payments inflates SUM(price) (R$, proves why pre-aggregation is used) | n/a | 617,471.64 | nan | PASS |
