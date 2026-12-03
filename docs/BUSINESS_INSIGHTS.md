# Business insights and recommendations

Every number below is produced by this project's code (`outputs/tables/`, `outputs/sql_results/`) and was reconciled between Python, SQL and the raw files
(`outputs/validation/validation_report.md`). Findings are **associations in observational data**; the dataset has no marketing, cost, margin or experiment data, so
recommendations are hypotheses to test, not forecasts. Revenue = product price on non-cancelled/unavailable orders (freight excluded). Trend statements use complete months only (Jan-2017 to Aug-2018).

## What is working well
- **Scale and fast fulfilment for most orders:** R$ 13.49M product revenue, 98,207 sale orders, 94,990 customers, 3,053 sellers. Median delivery is 10.2 days; **92% of delivered orders arrive before the promised date**.
- **Healthy base satisfaction:** 4.09 average review; 77% of reviewed orders score 4-5; 57.8% score 5.
- **Low cancellation:** 0.63% of orders cancelled (another 0.61% unavailable).
- **Clean money trail:** payments equal items + freight on 99.74% of orders.
- **Diversified catalogue:** the largest category is only 9.3% of revenue; no single-category dependence.

## Findings

### 1. Growth has plateaued since January 2018
- **Evidence:** monthly revenue rose from R$ 0.12M (Jan-2017) to R$ 1.00M (Nov-2017) and then stayed between R$ 0.84M and R$ 0.99M every month of 2018; average Mar-May 2018 R$ 0.99M vs Jun-Aug R$ 0.86M (-13%). Jan-Aug 2018 is +138% vs Jan-Aug 2017, but YoY decays from +687% (Jan) to +49% (Aug).
- **Implication:** the headline +138% reflects a 2017 ramp-up from a small base; current momentum is flat. Only one comparable year exists, so seasonality cannot be separated from trend.
- **Recommendation:** report growth month-by-month on a like-for-like basis, not annual headlines; set 2019 targets around specific levers (retention, new regions, basket size - findings 3, 7, 10) rather than extrapolating 2017.

### 2. Black Friday drives the peak - and coincides with delivery stress
- **Evidence:** 24-Nov-2017 had 1,166 orders (4.7x the November daily average of ~247); Nov-2017 is the best revenue month (R$ 1.00M, 7,421 orders). Late-delivery rate in Nov-2017 was 12.4% vs roughly 3-6% in other months, and review score dipped to 3.99.
- **Implication:** demand spikes outstrip logistics capacity, converting the best sales days into the worst customer experiences.
- **Recommendation:** capacity-plan and widen delivery estimates before promotional peaks; monitor late-rate daily during campaigns.

### 3. 97% of customers buy only once
- **Evidence:** 92,102 of 94,990 customers (97.0%) have one order; repeat rate 3.04% (2,888 customers), generating 5.6% of revenue. Cohort retention is below 1% per month for every cohort. Median time to 2nd order is 28 days, and 896 of the 2,888 repeaters reordered within 1 day (split baskets, not loyalty). First-order categories with higher repeat rates: home_appliances 9.1% (n=689), fashion_bags_accessories 5.9%; lowest: electronics 1.6%, cool_stuff 1.8%.
- **Implication:** revenue depends almost entirely on continuously acquiring new customers. (Caveat: right-censoring - late cohorts have had less time to return - but early 2017 cohorts show the same pattern.)
- **Recommendation:** pilot a post-purchase programme timed around the ~30-day window (reorder reminders, category-relevant offers) in the better-repeating categories; measure with a holdout. Data cannot show whether customers return to competitors or simply do not need to reorder.

### 4. Delivery failures are episodic and regional, not chronic
- **Evidence:** overall late rate 6.8% (8.1% on a strict timestamp rule). Three months - Nov-2017, Feb-2018, Mar-2018 - hold 21.6% of delivered orders but **48.3% of all late deliveries**; late rates were 12.4%, 14.1%, 19.0%. Rio de Janeiro was the hot-spot: 26% late in Nov-2017 and ~34% in Feb and Mar-2018 (RJ alone = 27% of those months' late orders). Late orders lose most time in carrier transit (27.9 vs 8.0 days) but also at hand-off (6.1 vs 3.0 days to carrier).
- **Implication:** the delivery network has capacity/lane problems that appear under load in specific regions. Averages hide them.
- **Recommendation:** per-lane (state x month) late-rate alerts (see `Q09_10`); investigate RJ carrier performance for those periods; add seller hand-off SLAs. The dataset cannot explain *why* (no carrier, strike or weather data) - that needs operations input.

### 5. Late delivery is the strongest observable correlate of bad reviews
- **Evidence:** average review 4.29 for on-time/early vs 2.27 for late orders; 62% of late orders get 1-2 stars vs 9% of on-time. Reviews fall steeply with days late (1-3 days: 3.29; 4-7: 2.10; 8+: ~1.7). **32.5% of all 1-2-star delivered orders were late, although late orders are only 6.7% of reviewed orders.** Spearman rho = -0.18 (delay) / -0.23 (delivery time).
- **Implication:** roughly a third of poor reviews coincide with lateness - the biggest single fixable lever. The other two-thirds are not explained by lateness (product quality, wrong item, etc.; review text was not analysed). Causation is not established: late orders also skew cross-state and multi-seller.
- **Recommendation:** proactive delay notifications and compensation rules for orders projected to miss the estimate; analyse review comment text (next step) to size non-delivery causes.

### 5b. Order complexity is also associated with poor reviews
- **Evidence:** among delivered orders, 1-2-star orders are multi-item 20.8% of the time (4-5 star: 8.0%) and multi-seller 4.8% (vs 0.7%); they also carry higher freight (R$ 27.7 vs 21.9).
- **Implication:** split shipments from several sellers are a risk factor; multi-seller baskets arrive in pieces.
- **Recommendation:** show per-item delivery estimates for multi-seller carts; consolidate shipments where possible.

### 6. The delivery promise is very conservative
- **Evidence:** average estimate 23.7 days vs actual 12.6; **73.9% of delivered orders arrive 8+ days early** and 91.9% early overall.
- **Implication:** padded estimates protect the late rate (6.8%) but may deter buyers and make "on time" meaningless for customers. On the estimated day itself reviews are lower (4.03) than early arrivals (4.20-4.32).
- **Recommendation:** test state-specific tighter estimates (e.g. SP vs North) in a controlled experiment, watching late rate and conversion together. Not testable with this data: the effect of estimates on conversion.

### 7. Geography: demand and supply are concentrated in the Southeast; distance hurts
- **Evidence:** SP = 38.3% of revenue, SP+RJ+MG = 63%; Southeast = 68.6% of orders. 60% of sellers are in SP, so only 36% of orders ship within the seller's state; **cross-state orders take 15.2 vs 8.0 days, are late 8.1% vs 4.6%, score 4.11 vs 4.28 and cost 34.8% vs 23.8% of price in freight**. Northeast: 20.0-day delivery, 12.7% late, 3.92 review, R$ 35.9 freight per order; North: 22.6 days, 4.0 reviews, R$ 41.4 freight. Slowest large states: AL, MA, SE, PA, CE (all 21-25 days); lowest satisfaction: AL 3.76, MA 3.76, SE 3.81.
- **Implication:** the Northeast/North are served from far away, at higher cost and lower quality - an underserved market (customers there are 9.5% + 1.9% of orders).
- **Recommendation:** recruit sellers or establish a fulfilment hub in the Northeast; consider freight subsidies tied to delivery SLAs. Whether lower demand there is a result of poor service or lower penetration cannot be told from this data.

### 8. Seller revenue is concentrated; a few important sellers underperform
- **Evidence:** top 10% of sellers (306) = 67.5% of revenue; top 1% = 26.2%. Seven sellers with >= R$ 20k revenue and >= 50 orders have rating < 3.5 or late rate > 15% (together R$ 384k, 2.8% of revenue) - including the 5th-largest seller (R$ 188k, rating 3.49).
- **Implication:** the marketplace's reputation rests on a small set of sellers; a few high-revenue sellers drag satisfaction.
- **Recommendation:** seller scorecards (revenue, late rate, rating) with improvement plans for key accounts (`Q08_03`); minimum thresholds before marketing support.

### 9. Category attention list
- **Evidence:** 18 of 74 categories deliver 80% of revenue. Top: health_beauty 9.3%, watches_gifts 8.9%, bed_bath_table 7.7%. `cool_stuff` grew only +9% (Jan-Aug 2018 vs 2017) while every other top-15 category grew at least +42% (e.g. baby +264%, watches_gifts +243%). `office_furniture` is the weakest large category: rating 3.62, 22.7% low-score, freight = 25% of price. `bed_bath_table` is the top category by orders (9,399) but rates 3.97 with freight 19.7% of price. 1.3% of revenue has no category (610 products).
- **Implication:** the highest-volume low-price categories carry the highest freight burden and below-average satisfaction; bulky items are logistics-sensitive.
- **Recommendation:** quality/logistics review of office_furniture and bed_bath_table; investigate cool_stuff's stall; fill missing categories at source.

### 10. Small baskets and instalment-driven payments
- **Evidence:** 90.1% of orders contain a single item (1.14 items/order); low-price categories (<R$ 80 avg) pay freight equal to 28.7% of item price vs 6.9% for premium. Credit card = 78% of payment value; 67% of card payments use 2+ instalments, rising with ticket size (1.7 avg instalments under R$ 50, 7.8 above R$ 1,000).
- **Implication:** shipping cost on single low-value items erodes the customer's value perception; instalments clearly enable bigger tickets.
- **Recommendation:** bundles / free-shipping thresholds to lift items per order; highlight instalment options on high-ticket categories. Margin data would be needed to size the benefit.

## Opportunities not testable with this dataset
Profitability, acquisition cost, promotion effect, the *cause* of delivery failures, competitor behaviour, and reasons in review text (not analysed here).
