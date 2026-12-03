"""Reusable analysis functions for the Olist project.

Grain discipline (the main source of silent errors in this dataset):
  order_items  : 1 row per item        (112,650)  -> revenue, categories, sellers
  orders       : 1 row per order       (99,441)   -> order counts, delivery
  payments     : 1 row per payment     (103,886)  -> payment methods (orders can have several)
  reviews      : 1+ rows per order     (99,224)   -> collapsed to ONE per order here
  customers    : customer_id (per order) vs customer_unique_id (per person)

Every function below works on one explicit grain; item-grain, payment-grain
and review-grain data are aggregated to order grain BEFORE being joined.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import (FULL_MONTH_END, FULL_MONTH_START, MIN_ORDERS_FOR_RANKING,
                    NON_SALE_STATUSES, ORDER_DATETIME_COLUMNS, PROCESSED_DIR)

DELAY_BUCKET_ORDER = ["Early 8+ days", "Early 1-7 days", "On estimated day",
                      "Late 1-3 days", "Late 4-7 days", "Late 8-14 days", "Late 15+ days"]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_tables(processed_dir=PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Load processed tables with correct dtypes (datetimes parsed, no imputation)."""
    def read(name, **kw):
        path = processed_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found - run `python src/prepare_data.py` first.")
        return pd.read_csv(path, **kw)

    tables = {
        "customers": read("customers"),
        "orders": read("orders", parse_dates=ORDER_DATETIME_COLUMNS),
        "order_items": read("order_items", parse_dates=["shipping_limit_date"]),
        "order_payments": read("order_payments"),
        "order_reviews": read("order_reviews", parse_dates=["review_creation_date", "review_answer_timestamp"]),
        "products": read("products"),
        "sellers": read("sellers"),
        "geolocation": read("geolocation_zip"),
        "category_translation": read("product_category_translation"),
    }
    return tables


# ---------------------------------------------------------------------------
# Order-grain and item-grain fact tables
# ---------------------------------------------------------------------------
def latest_review_per_order(reviews: pd.DataFrame) -> pd.DataFrame:
    """One review per order: the most recently answered (ties broken by creation date, review_id)."""
    ordered = reviews.sort_values(["order_id", "review_answer_timestamp", "review_creation_date", "review_id"])
    return ordered.drop_duplicates("order_id", keep="last")[["order_id", "review_score"]]


def delay_bucket(delay_days: pd.Series) -> pd.Series:
    bins = [-np.inf, -8, 0 - 1e-9, 0 + 1e-9, 3, 7, 14, np.inf]
    # delay_days is an integer number of calendar days: <=-8, -7..-1, 0, 1..3, 4..7, 8..14, 15+
    edges = [-np.inf, -8, -0.5, 0.5, 3.5, 7.5, 14.5, np.inf]
    return pd.cut(delay_days, bins=edges, labels=DELAY_BUCKET_ORDER)


def build_order_facts(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per order with item, payment, review and delivery measures attached."""
    orders = t["orders"].copy()
    customers = t["customers"][["customer_id", "customer_unique_id", "customer_state", "customer_city"]]
    orders = orders.merge(customers, on="customer_id", how="left", validate="m:1")

    item_totals = (t["order_items"].groupby("order_id")
                   .agg(n_items=("order_item_id", "size"),
                        n_distinct_products=("product_id", "nunique"),
                        n_sellers=("seller_id", "nunique"),
                        product_revenue=("price", "sum"),
                        freight_value=("freight_value", "sum")).reset_index())
    pay = t["order_payments"]
    pay_totals = (pay.groupby("order_id")
                  .agg(payment_value=("payment_value", "sum"),
                       n_payment_rows=("payment_sequential", "size"),
                       max_installments=("payment_installments", "max"),
                       n_payment_types=("payment_type", "nunique")).reset_index())
    # primary payment type = the payment row with the largest value
    primary = (pay.sort_values(["order_id", "payment_value"], ascending=[True, False])
               .drop_duplicates("order_id")[["order_id", "payment_type"]]
               .rename(columns={"payment_type": "primary_payment_type"}))

    facts = (orders.merge(item_totals, on="order_id", how="left", validate="1:1")
                   .merge(pay_totals, on="order_id", how="left", validate="1:1")
                   .merge(primary, on="order_id", how="left", validate="1:1")
                   .merge(latest_review_per_order(t["order_reviews"]), on="order_id", how="left", validate="1:1"))
    for col in ("n_items", "n_distinct_products", "n_sellers", "product_revenue", "freight_value"):
        facts[col] = facts[col].fillna(0)  # genuinely zero: the order has no item rows
    facts["order_value"] = facts["product_revenue"] + facts["freight_value"]
    facts["is_sale"] = ~facts["order_status"].isin(NON_SALE_STATUSES)
    facts["has_items"] = facts["n_items"] > 0

    ts = facts["order_purchase_timestamp"]
    facts["purchase_date"] = ts.dt.normalize()
    facts["purchase_month"] = ts.dt.to_period("M").astype(str)
    facts["purchase_year"] = ts.dt.year
    facts["in_full_month_window"] = facts["purchase_month"].between(FULL_MONTH_START, FULL_MONTH_END)

    # ---- delivery metrics: only for delivered orders that HAVE a customer delivery timestamp
    delivered_at = facts["order_delivered_customer_date"]
    estimated_at = facts["order_estimated_delivery_date"]
    facts["has_delivery_metrics"] = (facts["order_status"] == "delivered") & delivered_at.notna()
    facts["delivery_days"] = ((delivered_at - ts).dt.total_seconds() / 86400).where(facts["has_delivery_metrics"])
    facts["estimated_days"] = ((estimated_at - ts).dt.total_seconds() / 86400).where(facts["has_delivery_metrics"])
    # Estimated date is stored at 00:00, so lateness is judged on calendar dates:
    # an order delivered at 15:00 on the estimated day is NOT late.
    facts["delay_days"] = (delivered_at.dt.normalize() - estimated_at.dt.normalize()).dt.days.where(facts["has_delivery_metrics"])
    facts["is_late"] = (facts["delay_days"] > 0).where(facts["has_delivery_metrics"])
    facts["is_late_strict_timestamp"] = (delivered_at > estimated_at).where(facts["has_delivery_metrics"])
    facts["delay_bucket"] = delay_bucket(facts["delay_days"])
    facts["timestamp_anomaly"] = (
        (facts["order_delivered_carrier_date"] < ts) |
        (facts["order_delivered_customer_date"] < facts["order_delivered_carrier_date"]))
    return facts


def build_item_facts(t: dict[str, pd.DataFrame], order_facts: pd.DataFrame) -> pd.DataFrame:
    """One row per order item with category (English), order and seller context."""
    translation = t["category_translation"][["product_category_name", "product_category_name_english"]]
    products = (t["products"][["product_id", "product_category_name"]]
                .merge(translation, on="product_category_name", how="left", validate="m:1"))
    products["category"] = products["product_category_name_english"].fillna("unknown")
    sellers = t["sellers"][["seller_id", "seller_state", "seller_city"]]
    order_cols = order_facts[["order_id", "customer_unique_id", "customer_state", "order_status", "is_sale",
                              "purchase_month", "purchase_date", "in_full_month_window",
                              "delivery_days", "delay_days", "is_late", "review_score"]]
    items = (t["order_items"]
             .merge(products[["product_id", "category"]], on="product_id", how="left", validate="m:1")
             .merge(sellers, on="seller_id", how="left", validate="m:1")
             .merge(order_cols, on="order_id", how="left", validate="m:1"))
    items["category"] = items["category"].fillna("unknown")
    items["item_value"] = items["price"] + items["freight_value"]
    return items


# ---------------------------------------------------------------------------
# A. Overall KPIs
# ---------------------------------------------------------------------------
def overall_kpis(order_facts: pd.DataFrame, item_facts: pd.DataFrame, payments: pd.DataFrame,
                 reviews: pd.DataFrame) -> pd.DataFrame:
    sale_orders = order_facts[order_facts["is_sale"]]
    sale_with_items = sale_orders[sale_orders["has_items"]]
    sale_items = item_facts[item_facts["is_sale"]]
    sale_payments = payments[payments["order_id"].isin(sale_orders["order_id"])]
    n_orders = len(order_facts)
    rows = [
        ("Total orders placed", n_orders, "count", "All distinct order_id in orders table (any status)."),
        ("Sale orders", len(sale_orders), "count", "Orders whose status is not canceled/unavailable."),
        ("Sale orders with item rows", len(sale_with_items), "count", "Sale orders that have >=1 order_items row (denominator for order-level averages)."),
        ("Product revenue (R$)", sale_items["price"].sum(), "R$", "SUM(price) of items on sale orders. Excludes freight. HEADLINE REVENUE."),
        ("Freight revenue (R$)", sale_items["freight_value"].sum(), "R$", "SUM(freight_value) of items on sale orders. Shipping charged to customers."),
        ("Total order value (R$)", sale_items["item_value"].sum(), "R$", "Product revenue + freight on sale orders."),
        ("Total payment value (R$)", sale_payments["payment_value"].sum(), "R$", "SUM(payment_value) on sale orders. Can exceed order value (instalment effects) - see reconciliation."),
        ("Gross product value incl. cancelled/unavailable (R$)", item_facts["price"].sum(), "R$", "SUM(price) over every item row regardless of order status."),
        ("Total items sold", len(sale_items), "count", "Item rows on sale orders."),
        ("Average order value - product only (R$)", sale_items["price"].sum() / len(sale_with_items), "R$", "Product revenue / sale orders with items."),
        ("Average order value - incl. freight (R$)", sale_items["item_value"].sum() / len(sale_with_items), "R$", "Total order value / sale orders with items."),
        ("Average payment per order (R$)", sale_payments["payment_value"].sum() / sale_payments["order_id"].nunique(), "R$", "Total payment value / sale orders that have payment rows."),
        ("Average items per order", len(sale_items) / len(sale_with_items), "items", "Item rows / sale orders with items."),
        ("Unique customers (customer_unique_id)", sale_orders["customer_unique_id"].nunique(), "count", "Distinct real people with >=1 sale order. NOT customer_id."),
        ("Customer records (customer_id)", sale_orders["customer_id"].nunique(), "count", "Distinct customer_id on sale orders (one per order)."),
        ("Unique sellers", sale_items["seller_id"].nunique(), "count", "Distinct sellers with >=1 item on a sale order."),
        ("Unique products", sale_items["product_id"].nunique(), "count", "Distinct products sold on sale orders."),
        ("Average review score (1 review per order)", order_facts["review_score"].mean(), "score", "Mean of the latest review per order, all reviewed orders."),
        ("Reviewed orders", int(order_facts["review_score"].notna().sum()), "count", "Orders with >=1 review."),
        ("Cancellation rate", (order_facts["order_status"] == "canceled").mean(), "ratio", "canceled orders / total orders placed."),
        ("Unavailable rate", (order_facts["order_status"] == "unavailable").mean(), "ratio", "unavailable orders / total orders placed."),
        ("Delivered share of orders", (order_facts["order_status"] == "delivered").mean(), "ratio", "delivered orders / total orders placed."),
    ]
    return pd.DataFrame(rows, columns=["kpi", "value", "unit", "definition"])


def order_status_summary(order_facts: pd.DataFrame) -> pd.DataFrame:
    out = order_facts.groupby("order_status").agg(orders=("order_id", "size"),
                                                  with_items=("has_items", "sum"),
                                                  product_value=("product_revenue", "sum")).reset_index()
    out["share_of_orders"] = out["orders"] / out["orders"].sum()
    return out.sort_values("orders", ascending=False)


# ---------------------------------------------------------------------------
# B. Sales performance
# ---------------------------------------------------------------------------
def monthly_performance(order_facts: pd.DataFrame) -> pd.DataFrame:
    sale = order_facts[order_facts["is_sale"] & order_facts["has_items"]]
    m = sale.groupby("purchase_month").agg(orders=("order_id", "nunique"),
                                           product_revenue=("product_revenue", "sum"),
                                           freight=("freight_value", "sum"),
                                           items=("n_items", "sum"),
                                           customers=("customer_unique_id", "nunique")).reset_index()
    m["aov"] = m["product_revenue"] / m["orders"]
    m["mom_revenue_growth"] = m["product_revenue"].pct_change()
    m["is_full_month"] = m["purchase_month"].between(FULL_MONTH_START, FULL_MONTH_END)
    # growth is only meaningful between consecutive FULL months
    m.loc[~m["is_full_month"] | ~m["is_full_month"].shift(1, fill_value=False), "mom_revenue_growth"] = np.nan
    m["completeness_note"] = np.where(m["is_full_month"], "complete", "incomplete / sparse - exclude from trend conclusions")
    return m


def like_for_like_yoy(order_facts: pd.DataFrame, months=("01", "02", "03", "04", "05", "06", "07", "08")) -> pd.DataFrame:
    """Jan-Aug 2017 vs Jan-Aug 2018 (the only 8 months present with full data in both years)."""
    sale = order_facts[order_facts["is_sale"] & order_facts["has_items"]].copy()
    sale["month_num"] = sale["purchase_month"].str[5:]
    sale = sale[sale["month_num"].isin(months) & sale["purchase_year"].isin([2017, 2018])]
    by = sale.groupby(["month_num", "purchase_year"]).agg(orders=("order_id", "nunique"),
                                                          revenue=("product_revenue", "sum")).reset_index()
    wide = by.pivot(index="month_num", columns="purchase_year", values=["orders", "revenue"])
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    wide["revenue_yoy"] = wide["revenue_2018"] / wide["revenue_2017"] - 1
    wide["orders_yoy"] = wide["orders_2018"] / wide["orders_2017"] - 1
    total = {"month_num": "Jan-Aug total", **{c: wide[c].sum() for c in wide.columns if c not in ("month_num", "revenue_yoy", "orders_yoy")}}
    total["revenue_yoy"] = total["revenue_2018"] / total["revenue_2017"] - 1
    total["orders_yoy"] = total["orders_2018"] / total["orders_2017"] - 1
    return pd.concat([wide, pd.DataFrame([total])], ignore_index=True)


def seasonality(order_facts: pd.DataFrame) -> dict[str, pd.DataFrame]:
    sale = order_facts[order_facts["is_sale"] & order_facts["has_items"] & order_facts["in_full_month_window"]].copy()
    sale["weekday"] = sale["order_purchase_timestamp"].dt.day_name()
    sale["hour"] = sale["order_purchase_timestamp"].dt.hour
    weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_weekday = (sale.groupby("weekday").agg(orders=("order_id", "nunique"), revenue=("product_revenue", "sum"))
                  .reindex(weekday_order).reset_index())
    by_weekday["share_of_orders"] = by_weekday["orders"] / by_weekday["orders"].sum()
    by_hour = sale.groupby("hour").agg(orders=("order_id", "nunique"), revenue=("product_revenue", "sum")).reset_index()
    by_hour["share_of_orders"] = by_hour["orders"] / by_hour["orders"].sum()
    daily = (order_facts[order_facts["is_sale"] & order_facts["has_items"]]
             .groupby("purchase_date").agg(orders=("order_id", "nunique"), revenue=("product_revenue", "sum")).reset_index())
    return {"weekday": by_weekday, "hour": by_hour, "top_days": daily.sort_values("orders", ascending=False).head(10)}


# ---------------------------------------------------------------------------
# C. Product / category performance
# ---------------------------------------------------------------------------
def category_performance(item_facts: pd.DataFrame) -> pd.DataFrame:
    sale = item_facts[item_facts["is_sale"]]
    cat = sale.groupby("category").agg(revenue=("price", "sum"), freight=("freight_value", "sum"),
                                       items=("order_item_id", "size"), orders=("order_id", "nunique"),
                                       avg_price=("price", "mean"), median_price=("price", "median"),
                                       sellers=("seller_id", "nunique"), products=("product_id", "nunique")).reset_index()
    cat["revenue_share"] = cat["revenue"] / cat["revenue"].sum()
    cat = cat.sort_values("revenue", ascending=False).reset_index(drop=True)
    cat["cumulative_revenue_share"] = cat["revenue_share"].cumsum()
    cat["freight_to_price_ratio"] = cat["freight"] / cat["revenue"]
    # order-level review per (order, category) pair so multi-item orders are not double counted
    pairs = sale.dropna(subset=["review_score"]).drop_duplicates(["order_id", "category"])
    rev = pairs.groupby("category").agg(avg_review=("review_score", "mean"), reviewed_orders=("order_id", "size"),
                                        low_score_share=("review_score", lambda s: (s <= 2).mean())).reset_index()
    return cat.merge(rev, on="category", how="left")


def category_growth(item_facts: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    """Jan-Aug 2018 vs Jan-Aug 2017 product revenue by category (like-for-like months)."""
    sale = item_facts[item_facts["is_sale"]].copy()
    sale["year"] = sale["purchase_month"].str[:4]
    sale["month_num"] = sale["purchase_month"].str[5:]
    sale = sale[sale["month_num"].between("01", "08") & sale["year"].isin(["2017", "2018"])]
    pivot = sale.pivot_table(index="category", columns="year", values="price", aggfunc="sum", fill_value=0)
    pivot.columns = ["revenue_janaug_2017", "revenue_janaug_2018"]
    pivot["growth"] = pivot["revenue_janaug_2018"] / pivot["revenue_janaug_2017"].replace(0, np.nan) - 1
    pivot["revenue_change"] = pivot["revenue_janaug_2018"] - pivot["revenue_janaug_2017"]
    top = pivot.sort_values("revenue_janaug_2018", ascending=False).head(top_n)
    return top.reset_index()


def monthly_category_revenue(item_facts: pd.DataFrame, top_n: int = 8) -> pd.DataFrame:
    sale = item_facts[item_facts["is_sale"] & item_facts["in_full_month_window"]]
    top = sale.groupby("category")["price"].sum().nlargest(top_n).index
    return (sale[sale["category"].isin(top)].groupby(["purchase_month", "category"])["price"].sum().reset_index())


# ---------------------------------------------------------------------------
# D. Customer behaviour
# ---------------------------------------------------------------------------
def customer_table(order_facts: pd.DataFrame) -> pd.DataFrame:
    """One row per real customer (customer_unique_id), sale orders only."""
    sale = order_facts[order_facts["is_sale"]].sort_values("order_purchase_timestamp")
    g = sale.groupby("customer_unique_id")
    cust = g.agg(orders=("order_id", "nunique"), first_order=("order_purchase_timestamp", "min"),
                 last_order=("order_purchase_timestamp", "max"), product_revenue=("product_revenue", "sum"),
                 total_payment=("payment_value", "sum")).reset_index()
    last = sale.drop_duplicates("customer_unique_id", keep="last")[["customer_unique_id", "customer_state", "customer_city"]]
    cust = cust.merge(last, on="customer_unique_id", how="left")
    cust["is_repeat"] = cust["orders"] > 1
    cust["first_order_month"] = cust["first_order"].dt.to_period("M").astype(str)
    return cust


def repeat_summary(cust: pd.DataFrame, order_facts: pd.DataFrame) -> dict:
    n = len(cust)
    repeat = cust[cust["is_repeat"]]
    sale = order_facts[order_facts["is_sale"]].sort_values("order_purchase_timestamp")
    sale = sale.assign(order_seq=sale.groupby("customer_unique_id").cumcount() + 1)
    first_two = sale[sale["order_seq"].isin([1, 2])].pivot(index="customer_unique_id", columns="order_seq",
                                                           values="order_purchase_timestamp").dropna()
    gap_days = (first_two[2] - first_two[1]).dt.total_seconds() / 86400
    same_day = int((gap_days < 1).sum())
    sorted_rev = cust["product_revenue"].sort_values(ascending=False).to_numpy()
    top10_n = int(np.ceil(0.10 * n))
    return {
        "unique_customers": n,
        "one_time_customers": int((~cust["is_repeat"]).sum()),
        "repeat_customers": int(cust["is_repeat"].sum()),
        "repeat_rate": float(cust["is_repeat"].mean()),
        "max_orders_by_one_customer": int(cust["orders"].max()),
        "orders_from_repeat_customers_share": float(repeat["orders"].sum() / cust["orders"].sum()),
        "revenue_from_repeat_customers_share": float(repeat["product_revenue"].sum() / cust["product_revenue"].sum()),
        "avg_orders_per_customer": float(cust["orders"].mean()),
        "median_days_between_first_and_second_order": float(gap_days.median()),
        "repeat_customers_with_second_order_within_1_day": same_day,
        "repeat_pairs_second_order_within_30_days_share": float((gap_days <= 30).mean()),
        "top10pct_customers_revenue_share": float(sorted_rev[:top10_n].sum() / sorted_rev.sum()),
        "customers_with_multiple_states": int((order_facts[order_facts["is_sale"]].groupby("customer_unique_id")["customer_state"].nunique() > 1).sum()),
    }


def frequency_distribution(cust: pd.DataFrame) -> pd.DataFrame:
    dist = cust["orders"].clip(upper=5).value_counts().sort_index().rename("customers").reset_index()
    dist["orders"] = dist["orders"].astype(str).replace({"5": "5+"})
    dist["share"] = dist["customers"] / dist["customers"].sum()
    return dist


def cohort_retention(order_facts: pd.DataFrame, max_offset: int = 6) -> pd.DataFrame:
    """Share of each first-purchase-month cohort that orders again k months later (full-month cohorts)."""
    sale = order_facts[order_facts["is_sale"]].copy()
    sale["m"] = sale["order_purchase_timestamp"].dt.to_period("M")
    first = sale.groupby("customer_unique_id")["m"].min().rename("cohort")
    sale = sale.join(first, on="customer_unique_id")
    sale["offset"] = (sale["m"] - sale["cohort"]).apply(lambda x: x.n)
    cohort_size = sale[sale["offset"] == 0].groupby("cohort")["customer_unique_id"].nunique()
    active = sale[sale["offset"].between(1, max_offset)].groupby(["cohort", "offset"])["customer_unique_id"].nunique().unstack(fill_value=0)
    ret = active.div(cohort_size, axis=0).reindex(cohort_size.index).fillna(0)
    ret.insert(0, "cohort_size", cohort_size)
    ret.index = ret.index.astype(str)
    ret = ret.loc[(ret.index >= FULL_MONTH_START) & (ret.index <= "2018-02")]
    return ret.reset_index().rename(columns={"index": "cohort"})


def state_performance(order_facts: pd.DataFrame) -> pd.DataFrame:
    sale = order_facts[order_facts["is_sale"] & order_facts["has_items"]]
    s = sale.groupby("customer_state").agg(orders=("order_id", "nunique"), customers=("customer_unique_id", "nunique"),
                                           product_revenue=("product_revenue", "sum"), freight=("freight_value", "sum"),
                                           items=("n_items", "sum")).reset_index()
    s["revenue_share"] = s["product_revenue"] / s["product_revenue"].sum()
    s["aov"] = s["product_revenue"] / s["orders"]
    s["freight_to_price_ratio"] = s["freight"] / s["product_revenue"]
    return s.sort_values("product_revenue", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# E. Delivery
# ---------------------------------------------------------------------------
def delivered_orders(order_facts: pd.DataFrame) -> pd.DataFrame:
    return order_facts[order_facts["has_delivery_metrics"]]


def delivery_summary(order_facts: pd.DataFrame) -> dict:
    d = delivered_orders(order_facts)
    late = d[d["is_late"] == True]  # noqa: E712
    delivered_status = order_facts[order_facts["order_status"] == "delivered"]
    return {
        "delivered_status_orders": len(delivered_status),
        "delivered_without_customer_timestamp_excluded": int(delivered_status["order_delivered_customer_date"].isna().sum()),
        "orders_in_delivery_metrics": len(d),
        "avg_delivery_days": float(d["delivery_days"].mean()),
        "median_delivery_days": float(d["delivery_days"].median()),
        "p90_delivery_days": float(d["delivery_days"].quantile(0.9)),
        "max_delivery_days": float(d["delivery_days"].max()),
        "avg_estimated_days": float(d["estimated_days"].mean()),
        "median_estimated_days": float(d["estimated_days"].median()),
        "avg_days_earlier_than_estimate_all_orders": float(-d["delay_days"].mean()),
        "late_delivery_rate": float(d["is_late"].mean()),
        "late_delivery_rate_strict_timestamp": float(d["is_late_strict_timestamp"].mean()),
        "avg_delay_days_when_late": float(late["delay_days"].mean()),
        "median_delay_days_when_late": float(late["delay_days"].median()),
        "late_orders_8plus_days_share_of_late": float((late["delay_days"] >= 8).mean()),
        "timestamp_anomaly_orders": int(order_facts["timestamp_anomaly"].sum()),
        "delivered_status_missing_approval": int(delivered_status["order_approved_at"].isna().sum()),
        "delivered_status_missing_carrier_date": int(delivered_status["order_delivered_carrier_date"].isna().sum()),
    }


def delivery_by_state(order_facts: pd.DataFrame, min_orders: int = MIN_ORDERS_FOR_RANKING) -> pd.DataFrame:
    d = delivered_orders(order_facts)
    out = d.groupby("customer_state").agg(delivered_orders=("order_id", "size"), avg_delivery_days=("delivery_days", "mean"),
                                          median_delivery_days=("delivery_days", "median"), avg_estimated_days=("estimated_days", "mean"),
                                          late_rate=("is_late", "mean"), avg_review=("review_score", "mean"),
                                          avg_freight=("freight_value", "mean")).reset_index()
    out["meets_min_orders"] = out["delivered_orders"] >= min_orders
    return out.sort_values("avg_delivery_days", ascending=False).reset_index(drop=True)


def delivery_by_month(order_facts: pd.DataFrame) -> pd.DataFrame:
    d = delivered_orders(order_facts)
    out = d.groupby("purchase_month").agg(delivered_orders=("order_id", "size"), avg_delivery_days=("delivery_days", "mean"),
                                          median_delivery_days=("delivery_days", "median"), avg_estimated_days=("estimated_days", "mean"),
                                          late_rate=("is_late", "mean"), avg_review=("review_score", "mean")).reset_index()
    out["is_full_month"] = out["purchase_month"].between(FULL_MONTH_START, FULL_MONTH_END)
    return out


# ---------------------------------------------------------------------------
# F. Satisfaction
# ---------------------------------------------------------------------------
def review_distribution(order_facts: pd.DataFrame, reviews: pd.DataFrame) -> pd.DataFrame:
    per_order = order_facts["review_score"].dropna().astype(int).value_counts().sort_index()
    raw_rows = reviews["review_score"].value_counts().sort_index()
    out = pd.DataFrame({"orders_latest_review": per_order, "raw_review_rows": raw_rows}).reset_index(names="review_score")
    out["share_orders"] = out["orders_latest_review"] / out["orders_latest_review"].sum()
    return out


def satisfaction_by_delay(order_facts: pd.DataFrame) -> pd.DataFrame:
    d = delivered_orders(order_facts).dropna(subset=["review_score", "delay_bucket"])
    out = d.groupby("delay_bucket", observed=True).agg(orders=("order_id", "size"), avg_review=("review_score", "mean"),
                                                       low_score_share=("review_score", lambda s: (s <= 2).mean()),
                                                       five_star_share=("review_score", lambda s: (s == 5).mean())).reset_index()
    return out


def satisfaction_late_vs_ontime(order_facts: pd.DataFrame) -> pd.DataFrame:
    d = delivered_orders(order_facts).dropna(subset=["review_score"])
    out = d.groupby("is_late").agg(orders=("order_id", "size"), avg_review=("review_score", "mean"),
                                   low_score_share=("review_score", lambda s: (s <= 2).mean()),
                                   five_star_share=("review_score", lambda s: (s == 5).mean())).reset_index()
    out["is_late"] = out["is_late"].map({True: "Late", False: "On time / early"})
    return out


def delay_review_correlation(order_facts: pd.DataFrame) -> dict:
    from scipy import stats
    d = delivered_orders(order_facts).dropna(subset=["review_score"])
    rho, p = stats.spearmanr(d["delay_days"], d["review_score"])
    rho_t, _ = stats.spearmanr(d["delivery_days"], d["review_score"])
    late = d.loc[d["is_late"] == True, "review_score"]  # noqa: E712
    ontime = d.loc[d["is_late"] == False, "review_score"]  # noqa: E712
    u, p_u = stats.mannwhitneyu(late, ontime, alternative="two-sided")
    return {"orders": len(d), "spearman_delay_days_vs_score": float(rho), "spearman_p": float(p),
            "spearman_delivery_days_vs_score": float(rho_t),
            "mannwhitney_late_vs_ontime_p": float(p_u),
            "note": "Association only. Late orders may also differ in category, seller, region, or product problems."}


def satisfaction_by_state(order_facts: pd.DataFrame, min_orders: int = MIN_ORDERS_FOR_RANKING) -> pd.DataFrame:
    r = order_facts.dropna(subset=["review_score"])
    out = r.groupby("customer_state").agg(reviewed_orders=("order_id", "size"), avg_review=("review_score", "mean"),
                                          low_score_share=("review_score", lambda s: (s <= 2).mean())).reset_index()
    out["meets_min_orders"] = out["reviewed_orders"] >= min_orders
    return out.sort_values("avg_review").reset_index(drop=True)


def low_score_drivers(order_facts: pd.DataFrame) -> pd.DataFrame:
    """Compare 1-2 star orders with 4-5 star orders on observable order attributes."""
    r = delivered_orders(order_facts).dropna(subset=["review_score"]).copy()
    r["group"] = np.where(r["review_score"] <= 2, "Low (1-2 stars)", np.where(r["review_score"] >= 4, "High (4-5 stars)", "Neutral (3)"))
    out = r.groupby("group").agg(orders=("order_id", "size"), late_rate=("is_late", "mean"),
                                 avg_delivery_days=("delivery_days", "mean"), avg_delay_days=("delay_days", "mean"),
                                 avg_product_revenue=("product_revenue", "mean"), avg_freight=("freight_value", "mean"),
                                 multi_item_share=("n_items", lambda s: (s > 1).mean()),
                                 multi_seller_share=("n_sellers", lambda s: (s > 1).mean())).reset_index()
    return out


# ---------------------------------------------------------------------------
# G. Payments
# ---------------------------------------------------------------------------
def payment_methods(payments: pd.DataFrame) -> pd.DataFrame:
    g = payments.groupby("payment_type").agg(payment_rows=("order_id", "size"), orders=("order_id", "nunique"),
                                             total_value=("payment_value", "sum"), avg_payment=("payment_value", "mean"),
                                             median_payment=("payment_value", "median"),
                                             avg_installments=("payment_installments", "mean")).reset_index()
    g["share_of_value"] = g["total_value"] / g["total_value"].sum()
    g["share_of_orders"] = g["orders"] / payments["order_id"].nunique()
    return g.sort_values("total_value", ascending=False)


def installment_distribution(payments: pd.DataFrame) -> pd.DataFrame:
    cc = payments[payments["payment_type"] == "credit_card"].copy()
    cc["installment_band"] = pd.cut(cc["payment_installments"], [0, 1, 3, 6, 10, 100],
                                    labels=["1 (single)", "2-3", "4-6", "7-10", "11+"])
    out = cc.groupby("installment_band", observed=True).agg(payments=("order_id", "size"), avg_value=("payment_value", "mean"),
                                                            total_value=("payment_value", "sum")).reset_index()
    out["share_of_card_payments"] = out["payments"] / out["payments"].sum()
    return out


def installments_by_value(payments: pd.DataFrame) -> pd.DataFrame:
    cc = payments[payments["payment_type"] == "credit_card"].copy()
    cc["value_band"] = pd.cut(cc["payment_value"], [0, 50, 100, 200, 500, 1000, np.inf],
                              labels=["<50", "50-100", "100-200", "200-500", "500-1000", "1000+"])
    return cc.groupby("value_band", observed=True).agg(payments=("order_id", "size"),
                                                       avg_installments=("payment_installments", "mean"),
                                                       single_payment_share=("payment_installments", lambda s: (s == 1).mean())).reset_index()


def payment_reconciliation(order_facts: pd.DataFrame, tolerance: float = 0.05) -> dict:
    """Does SUM(payments) equal SUM(price + freight) per order?"""
    both = order_facts[order_facts["has_items"] & order_facts["payment_value"].notna()].copy()
    both["diff"] = both["payment_value"] - both["order_value"]
    off = both[both["diff"].abs() > tolerance]
    return {
        "orders_with_items_and_payments": len(both),
        "orders_matching_within_tolerance": int((both["diff"].abs() <= tolerance).sum()),
        "match_rate": float((both["diff"].abs() <= tolerance).mean()),
        "orders_mismatched": len(off),
        "mismatched_payment_above_items": int((off["diff"] > 0).sum()),
        "mismatched_payment_below_items": int((off["diff"] < 0).sum()),
        "net_difference_on_mismatched_R$": float(off["diff"].sum()),
        "total_payment_minus_total_order_value_R$": float(both["payment_value"].sum() - both["order_value"].sum()),
        "avg_max_installments_mismatched": float(off["max_installments"].mean()),
        "avg_max_installments_matched": float(both.loc[both["diff"].abs() <= tolerance, "max_installments"].mean()),
        "orders_in_items_without_payment": int((order_facts["has_items"] & order_facts["payment_value"].isna()).sum()),
        "orders_with_payment_but_no_items": int((~order_facts["has_items"] & order_facts["payment_value"].notna()).sum()),
        "note": "Payments exceed items+freight mostly where instalments are used (consistent with instalment interest, "
                "but the dataset does not state the cause).",
    }


def payment_behaviour_by_order(order_facts: pd.DataFrame) -> pd.DataFrame:
    sale = order_facts[order_facts["is_sale"] & order_facts["payment_value"].notna()]
    out = sale.groupby("primary_payment_type").agg(orders=("order_id", "size"), avg_payment=("payment_value", "mean"),
                                                   avg_installments=("max_installments", "mean"),
                                                   avg_review=("review_score", "mean")).reset_index()
    out["share_of_orders"] = out["orders"] / out["orders"].sum()
    mixed = float((sale["n_payment_types"] > 1).mean())
    out.attrs["mixed_method_order_share"] = mixed
    return out.sort_values("orders", ascending=False)


# ---------------------------------------------------------------------------
# Sellers
# ---------------------------------------------------------------------------
def seller_performance(item_facts: pd.DataFrame, min_orders: int = MIN_ORDERS_FOR_RANKING) -> pd.DataFrame:
    sale = item_facts[item_facts["is_sale"]]
    s = sale.groupby("seller_id").agg(revenue=("price", "sum"), items=("order_item_id", "size"), orders=("order_id", "nunique"),
                                      seller_state=("seller_state", "first")).reset_index()
    pairs = sale.dropna(subset=["review_score"]).drop_duplicates(["order_id", "seller_id"])
    rev = pairs.groupby("seller_id").agg(avg_review=("review_score", "mean")).reset_index()
    late = (sale[sale["delay_days"].notna()].drop_duplicates(["order_id", "seller_id"])
            .groupby("seller_id").agg(late_rate=("is_late", "mean")).reset_index())
    s = s.merge(rev, on="seller_id", how="left").merge(late, on="seller_id", how="left")
    s = s.sort_values("revenue", ascending=False).reset_index(drop=True)
    s["revenue_share"] = s["revenue"] / s["revenue"].sum()
    s["cumulative_revenue_share"] = s["revenue_share"].cumsum()
    s["meets_min_orders"] = s["orders"] >= min_orders
    return s


def pareto_share(values: pd.Series, top_fraction: float) -> float:
    ordered = values.sort_values(ascending=False).to_numpy()
    k = int(np.ceil(top_fraction * len(ordered)))
    return float(ordered[:k].sum() / ordered.sum())
