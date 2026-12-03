"""Step 5 - Export the Power BI star schema (powerbi/data/*.csv) and self-check it.

fact_orders is the hub (1 row / order). fact_order_items, fact_payments hang off it;
dim_date, dim_geography, dim_customer filter fact_orders; dim_product / dim_seller
filter fact_order_items. Boolean flags are exported as 1/0 for robust Power Query typing.
"""
import json

import numpy as np
import pandas as pd

import analysis as a
from config import FULL_MONTH_END, FULL_MONTH_START, POWERBI_DATA_DIR, TABLES_DIR, ensure_output_dirs

STATES = {
    "AC": ("Acre", "North"), "AL": ("Alagoas", "Northeast"), "AM": ("Amazonas", "North"), "AP": ("Amapa", "North"),
    "BA": ("Bahia", "Northeast"), "CE": ("Ceara", "Northeast"), "DF": ("Distrito Federal", "Central-West"),
    "ES": ("Espirito Santo", "Southeast"), "GO": ("Goias", "Central-West"), "MA": ("Maranhao", "Northeast"),
    "MG": ("Minas Gerais", "Southeast"), "MS": ("Mato Grosso do Sul", "Central-West"), "MT": ("Mato Grosso", "Central-West"),
    "PA": ("Para", "North"), "PB": ("Paraiba", "Northeast"), "PE": ("Pernambuco", "Northeast"), "PI": ("Piaui", "Northeast"),
    "PR": ("Parana", "South"), "RJ": ("Rio de Janeiro", "Southeast"), "RN": ("Rio Grande do Norte", "Northeast"),
    "RO": ("Rondonia", "North"), "RR": ("Roraima", "North"), "RS": ("Rio Grande do Sul", "South"),
    "SC": ("Santa Catarina", "South"), "SE": ("Sergipe", "Northeast"), "SP": ("Sao Paulo", "Southeast"), "TO": ("Tocantins", "North"),
}


def flag(series: pd.Series) -> pd.Series:
    return series.fillna(False).astype(int)


def build_dim_date(start="2016-09-01", end="2018-10-31") -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    d["year"] = d["date"].dt.year; d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["month_num"] = d["date"].dt.month; d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m"); d["month_start"] = d["date"].dt.to_period("M").dt.start_time
    d["weekday_num"] = d["date"].dt.dayofweek + 1; d["weekday_name"] = d["date"].dt.strftime("%a")
    d["is_full_month"] = d["year_month"].between(FULL_MONTH_START, FULL_MONTH_END).astype(int)
    d["period_status"] = np.where(d["is_full_month"] == 1, "Complete month", "Incomplete / sparse month")
    return d


def main() -> None:
    ensure_output_dirs()
    t = a.load_tables(); orders = a.build_order_facts(t); items = a.build_item_facts(t, orders)
    out = POWERBI_DATA_DIR

    # ---- facts ----------------------------------------------------------------
    bucket_sort = {b: i + 1 for i, b in enumerate(a.DELAY_BUCKET_ORDER)}
    fo = pd.DataFrame({
        "order_id": orders["order_id"], "customer_unique_id": orders["customer_unique_id"],
        "customer_state": orders["customer_state"], "customer_city": orders["customer_city"],
        "order_status": orders["order_status"], "purchase_date": orders["purchase_date"].dt.date,
        "purchase_timestamp": orders["order_purchase_timestamp"], "year_month": orders["purchase_month"],
        "is_sale": flag(orders["is_sale"]), "has_items": flag(orders["has_items"]),
        "n_items": orders["n_items"].astype(int), "product_revenue": orders["product_revenue"].round(2),
        "freight_value": orders["freight_value"].round(2), "order_value": orders["order_value"].round(2),
        "payment_value": orders["payment_value"].round(2), "max_installments": orders["max_installments"],
        "primary_payment_type": orders["primary_payment_type"], "review_score": orders["review_score"],
        "has_delivery_metrics": flag(orders["has_delivery_metrics"]),
        "delivery_days": orders["delivery_days"].round(3), "estimated_days": orders["estimated_days"].round(3),
        "delay_days": orders["delay_days"], "is_late": orders["is_late"].map({True: 1, False: 0}),
        "delay_bucket": orders["delay_bucket"].astype(object), "delay_bucket_sort": orders["delay_bucket"].astype(object).map(bucket_sort),
    })
    fi = pd.DataFrame({
        "order_id": items["order_id"], "order_item_id": items["order_item_id"], "product_id": items["product_id"],
        "seller_id": items["seller_id"], "category": items["category"], "price": items["price"], "freight_value": items["freight_value"],
        "is_sale": flag(items["is_sale"]), "seller_state": items["seller_state"], "customer_state": items["customer_state"],
    })
    fp = t["order_payments"][["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"]]

    # ---- dimensions -----------------------------------------------------------
    sale = orders[orders["is_sale"]]
    cust_sale = sale.groupby("customer_unique_id").agg(orders=("order_id", "nunique"), product_revenue=("product_revenue", "sum"),
                                                       first_order_date=("order_purchase_timestamp", "min"),
                                                       last_order_date=("order_purchase_timestamp", "max")).reset_index()
    latest = (orders.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id", keep="last")
              [["customer_unique_id", "customer_state", "customer_city"]])
    dc = latest.merge(cust_sale, on="customer_unique_id", how="left")
    dc["orders"] = dc["orders"].fillna(0).astype(int); dc["product_revenue"] = dc["product_revenue"].fillna(0).round(2)
    dc["is_repeat"] = (dc["orders"] > 1).astype(int)
    dc["customer_segment"] = np.select([dc["orders"] == 0, dc["orders"] == 1], ["No completed sale", "One-time"], "Repeat")
    dc["first_order_date"] = dc["first_order_date"].dt.date; dc["last_order_date"] = dc["last_order_date"].dt.date

    prod = t["products"].merge(t["category_translation"][["product_category_name", "product_category_name_english"]], on="product_category_name", how="left")
    dp = pd.DataFrame({"product_id": prod["product_id"], "category": prod["product_category_name_english"].fillna("unknown"),
                       "category_pt": prod["product_category_name"], "product_weight_g": prod["product_weight_g"], "product_photos_qty": prod["product_photos_qty"]})
    ds = t["sellers"][["seller_id", "seller_state", "seller_city"]]
    geo = t["geolocation"].groupby("geolocation_state").agg(lat=("geolocation_lat", "mean"), lng=("geolocation_lng", "mean")).round(4).reset_index()
    dg = pd.DataFrame([{"state": k, "state_name": v[0], "region": v[1]} for k, v in STATES.items()]).merge(geo, left_on="state", right_on="geolocation_state", how="left").drop(columns="geolocation_state")
    dbucket = pd.DataFrame({"delay_bucket": a.DELAY_BUCKET_ORDER, "delay_bucket_sort": range(1, 8)})

    tables = {"fact_orders": fo, "fact_order_items": fi, "fact_payments": fp, "dim_date": build_dim_date(), "dim_customer": dc,
              "dim_product": dp, "dim_seller": ds, "dim_geography": dg, "dim_delay_bucket": dbucket}
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
        print(f"  {name:<18} {len(df):>8,} rows x {df.shape[1]} cols")

    # ---- integrity of the model (relationships would be valid in Power BI) -------------
    rel = []
    def rel_check(name, child, child_key, parent, parent_key):
        orphans = int((~child[child_key].dropna().isin(parent[parent_key])).sum())
        dup = int(parent[parent_key].duplicated().sum())
        rel.append({"relationship": name, "orphan_child_rows": orphans, "duplicate_parent_keys": dup, "status": "OK" if orphans == 0 and dup == 0 else "CHECK"})
    fo_dates = pd.to_datetime(fo["purchase_date"]).dt.normalize()
    rel_check("dim_date[date] 1-* fact_orders[purchase_date]", pd.DataFrame({"d": fo_dates}), "d", tables["dim_date"], "date")
    rel_check("dim_geography[state] 1-* fact_orders[customer_state]", fo, "customer_state", dg, "state")
    rel_check("dim_customer[customer_unique_id] 1-* fact_orders[customer_unique_id]", fo, "customer_unique_id", dc, "customer_unique_id")
    rel_check("fact_orders[order_id] 1-* fact_order_items[order_id]", fi, "order_id", fo, "order_id")
    rel_check("fact_orders[order_id] 1-* fact_payments[order_id]", fp, "order_id", fo, "order_id")
    rel_check("dim_product[product_id] 1-* fact_order_items[product_id]", fi, "product_id", dp, "product_id")
    rel_check("dim_seller[seller_id] 1-* fact_order_items[seller_id]", fi, "seller_id", ds, "seller_id")
    rel_check("dim_delay_bucket[delay_bucket] 1-* fact_orders[delay_bucket]", fo.dropna(subset=["delay_bucket"]), "delay_bucket", dbucket, "delay_bucket")
    rel_check("dim_geography[state] 1-* dim_seller[seller_state] (supply side, optional)", ds, "seller_state", dg, "state")
    pd.DataFrame(rel).to_csv(out / "_model_relationship_checks.csv", index=False)

    # ---- re-compute the DAX measures' logic from the exported files and compare -----------
    kp = json.loads((TABLES_DIR / "kpis.json").read_text())
    k = kp["kpis"]; sale_i = fi[fi["is_sale"] == 1]; sale_o = fo[fo["is_sale"] == 1]
    meas = {
        "[Product Revenue]": sale_i["price"].sum(), "[Freight Revenue]": sale_i["freight_value"].sum(),
        "[Sale Orders]": sale_o["order_id"].nunique(), "[Items Sold]": len(sale_i),
        "[Average Order Value]": sale_i["price"].sum() / sale_o.loc[sale_o["has_items"] == 1, "order_id"].nunique(),
        "[Unique Customers]": sale_o["customer_unique_id"].nunique(), "[Avg Review Score]": fo["review_score"].mean(),
        "[Cancellation Rate]": (fo["order_status"] == "canceled").mean(),
        "[Avg Delivery Days]": fo.loc[fo["has_delivery_metrics"] == 1, "delivery_days"].mean(),
        "[Late Delivery %]": fo.loc[fo["has_delivery_metrics"] == 1, "is_late"].mean(),
        "[Repeat Customer Rate]": (dc["orders"] > 1).sum() / (dc["orders"] >= 1).sum(),
        "[Total Payment Value] (sale orders)": fp[fp["order_id"].isin(sale_o["order_id"])]["payment_value"].sum(),
    }
    expected = {"[Product Revenue]": k["Product revenue (R$)"], "[Freight Revenue]": k["Freight revenue (R$)"], "[Sale Orders]": k["Sale orders"],
                "[Items Sold]": k["Total items sold"], "[Average Order Value]": k["Average order value - product only (R$)"],
                "[Unique Customers]": k["Unique customers (customer_unique_id)"], "[Avg Review Score]": k["Average review score (1 review per order)"],
                "[Cancellation Rate]": k["Cancellation rate"], "[Avg Delivery Days]": kp["delivery"]["avg_delivery_days"],
                "[Late Delivery %]": kp["delivery"]["late_delivery_rate"], "[Repeat Customer Rate]": kp["repeat"]["repeat_rate"],
                "[Total Payment Value] (sale orders)": k["Total payment value (R$)"]}
    check = pd.DataFrame([{"measure": m, "recomputed_from_powerbi_csvs": v, "validated_python_kpi": expected[m],
                           "status": "OK" if np.isclose(v, expected[m], rtol=1e-6, atol=0.011) else "MISMATCH"} for m, v in meas.items()])
    check.to_csv(out / "_dax_logic_checks.csv", index=False)
    print(check.to_string(index=False)); print(pd.DataFrame(rel)[["relationship", "orphan_child_rows", "duplicate_parent_keys", "status"]].to_string(index=False))


if __name__ == "__main__":
    main()
