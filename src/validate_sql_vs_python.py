"""Step 4 - Independent reconciliation: SQL results vs Python results vs raw files.

Requires: `python src/run_eda.py` and `python src/run_sql_pipeline.py` have been run.
Writes:   outputs/validation/validation_report.csv  and  validation_report.md
Exit code 1 if any check fails.
"""
import json
import sys

import numpy as np
import pandas as pd

from config import PROJECT_ROOT, RAW_DIR, PROCESSED_DIR, RAW_FILES, TABLES_DIR, VALIDATION_DIR, ensure_output_dirs

SQL = PROJECT_ROOT / "outputs" / "sql_results"
rows: list[dict] = []


def check(area: str, name: str, python_value, sql_value, tol: float = 0.01) -> None:
    ok = bool(np.isclose(float(python_value), float(sql_value), atol=tol, rtol=0))
    rows.append({"area": area, "check": name, "python": python_value, "sql_or_raw": sql_value,
                 "abs_diff": abs(float(python_value) - float(sql_value)), "tolerance": tol, "status": "PASS" if ok else "FAIL"})


def sql(name: str) -> pd.DataFrame:
    return pd.read_csv(SQL / f"{name}.csv")


def tab(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES_DIR / f"{name}.csv")


def main() -> int:
    ensure_output_dirs()
    py = json.loads((TABLES_DIR / "kpis.json").read_text())
    kp = py["kpis"]

    # 1. Headline KPIs: Python vs SQL ------------------------------------------------
    s = sql("Q05_01").iloc[0]
    for label, key, col, tol in [
        ("sale orders", "Sale orders", "sale_orders", 0), ("total orders", "Total orders placed", "total_orders_placed", 0),
        ("product revenue", "Product revenue (R$)", "product_revenue", 0.01), ("freight revenue", "Freight revenue (R$)", "freight_revenue", 0.01),
        ("total order value", "Total order value (R$)", "total_order_value", 0.01), ("total payment value", "Total payment value (R$)", "total_payment_value", 0.01),
        ("items sold", "Total items sold", "items_sold", 0), ("AOV (product)", "Average order value - product only (R$)", "aov_product", 0.01),
        ("AOV (incl. freight)", "Average order value - incl. freight (R$)", "aov_incl_freight", 0.01),
        ("items per order", "Average items per order", "items_per_order", 1e-3), ("unique customers", "Unique customers (customer_unique_id)", "unique_customers", 0),
        ("unique sellers", "Unique sellers", "unique_sellers", 0), ("unique products", "Unique products", "unique_products", 0),
        ("avg review score", "Average review score (1 review per order)", "avg_review_score", 1e-3)]:
        check("Headline KPIs", label, kp[key], s[col], tol)
    check("Headline KPIs", "cancellation rate (%)", kp["Cancellation rate"] * 100, s["cancellation_rate_pct"], 1e-3)

    # 2. Third implementation straight from RAW csv (no shared code with analysis.py) ---
    o = pd.read_csv(RAW_DIR / RAW_FILES["orders"], usecols=["order_id", "order_status"])
    i = pd.read_csv(RAW_DIR / RAW_FILES["order_items"], usecols=["order_id", "price", "freight_value"])
    good = set(o.loc[~o["order_status"].isin(["canceled", "unavailable"]), "order_id"])
    raw_rev = i.loc[i["order_id"].isin(good), "price"].sum()
    check("Raw-file check", "product revenue straight from raw CSVs", raw_rev, kp["Product revenue (R$)"], 0.01)
    check("Raw-file check", "total orders straight from raw CSV", o["order_id"].nunique(), kp["Total orders placed"], 0)
    check("Raw-file check", "all-status gross item price from raw CSV", i["price"].sum(), kp["Gross product value incl. cancelled/unavailable (R$)"], 0.01)

    # 3. Processed tables identical to raw where no change was intended -----------------
    for name in ("customers", "order_items", "order_payments", "order_reviews", "sellers"):
        raw = pd.read_csv(RAW_DIR / RAW_FILES[name]); proc = pd.read_csv(PROCESSED_DIR / f"{name}.csv")
        same = raw.shape == proc.shape and raw.fillna("<NA>").astype(str).equals(proc.fillna("<NA>").astype(str))
        check("Source fidelity", f"{name}: processed == raw (shape and every value)", int(same), 1, 0)

    # 4. Monthly performance ----------------------------------------------------------
    pm, sm = tab("B_monthly_performance"), sql("Q05_02")
    merged = pm.merge(sm, on="purchase_month", suffixes=("_py", "_sql"))
    check("Monthly", "months compared", len(merged), len(pm), 0)
    check("Monthly", "max abs diff in monthly orders", (merged["orders_py"] - merged["orders_sql"]).abs().max(), 0, 0)
    check("Monthly", "max abs diff in monthly revenue (R$)", (merged["product_revenue"] - merged["revenue"]).abs().max(), 0, 0.01)
    check("Monthly", "max abs diff in monthly AOV (R$)", (merged["aov_py"] - merged["aov_sql"]).abs().max(), 0, 0.01)
    check("Monthly", "sum of monthly revenue == total revenue", pm["product_revenue"].sum(), kp["Product revenue (R$)"], 0.01)

    # 5. Categories ---------------------------------------------------------------------
    pc, sc = tab("C_category_performance"), sql("Q06_04")
    check("Categories", "category count", len(pc), len(sc), 0)
    check("Categories", "sum of category revenue == total revenue (Python)", pc["revenue"].sum(), kp["Product revenue (R$)"], 0.01)
    check("Categories", "sum of category revenue == total revenue (SQL)", sc["revenue"].sum(), kp["Product revenue (R$)"], 0.05)
    m = pc.merge(sc, on="category", suffixes=("_py", "_sql"))
    check("Categories", "max abs diff category revenue (R$)", (m["revenue_py"] - m["revenue_sql"]).abs().max(), 0, 0.01)
    q1 = sql("Q06_01").merge(pc[["category", "orders", "avg_review"]], on="category", suffixes=("_sql", "_py"))
    check("Categories", "max abs diff category order counts", (q1["orders_sql"] - q1["orders_py"]).abs().max(), 0, 0)
    vcat = sql("Q09_07").merge(pc[["category", "avg_review"]], on="category", suffixes=("_sql", "_py"))
    check("Categories", "max abs diff category avg review", (vcat["avg_review_sql"] - vcat["avg_review_py"]).abs().max(), 0, 2e-3)

    # 6. Customers ------------------------------------------------------------------------
    rp = py["repeat"]; s2 = sql("Q07_02").set_index("customer_type")
    check("Customers", "repeat customers", rp["repeat_customers"], s2.loc["Repeat (2+ orders)", "customers"], 0)
    check("Customers", "one-time customers", rp["one_time_customers"], s2.loc["One-time", "customers"], 0)
    check("Customers", "revenue share of repeat customers (%)", rp["revenue_from_repeat_customers_share"] * 100, s2.loc["Repeat (2+ orders)", "pct_of_revenue"], 0.01)
    s4 = sql("Q07_04").iloc[0]
    check("Customers", "median days between 1st and 2nd order", rp["median_days_between_first_and_second_order"], s4["median_gap_days"], 0.06)
    persons = sql("Q07_01").iloc[0]
    check("Customers", "customer_id records minus persons == identity re-use (SQL internal)", persons["customer_id_records"] - persons["real_customers"], persons["records_that_are_repeat_identities"], 0)
    pc_ret, sc_ret = tab("D_cohort_retention"), sql("Q07_05")
    one = sc_ret[sc_ret["month_offset"] == 1].set_index("cohort")["retention_pct"]
    py1 = pc_ret.set_index("cohort")["1"] * 100
    check("Customers", "max abs diff 1-month cohort retention (pp)", (one - py1.reindex(one.index)).abs().max(), 0, 0.01)

    # 7. States -------------------------------------------------------------------------------
    ps, ss = tab("D_state_performance"), sql("Q11_01")
    m = ps.merge(ss, on="customer_state", suffixes=("_py", "_sql"))
    check("Geography", "states compared", len(m), len(ps), 0)
    check("Geography", "max abs diff state revenue (R$)", (m["product_revenue"] - m["revenue"]).abs().max(), 0, 0.01)
    check("Geography", "max abs diff state orders", (m["orders_py"] - m["orders_sql"]).abs().max(), 0, 0)

    # 8. Delivery ---------------------------------------------------------------------------------
    d, s9 = py["delivery"], sql("Q09_01").iloc[0]
    for label, pk, sk, tol in [("orders measured", "orders_in_delivery_metrics", "delivered_orders_measured", 0),
                               ("avg delivery days", "avg_delivery_days", "avg_delivery_days", 1e-3),
                               ("median delivery days", "median_delivery_days", "median_delivery_days", 1e-3),
                               ("p90 delivery days", "p90_delivery_days", "p90_delivery_days", 1e-3),
                               ("avg estimated days", "avg_estimated_days", "avg_estimated_days", 1e-3)]:
        check("Delivery", label, d[pk], s9[sk], tol)
    check("Delivery", "late rate % (calendar-date rule)", d["late_delivery_rate"] * 100, s9["late_rate_pct_calendar_date"], 1e-3)
    check("Delivery", "late rate % (strict timestamp)", d["late_delivery_rate_strict_timestamp"] * 100, s9["late_rate_pct_strict_timestamp"], 1e-3)
    check("Delivery", "excluded: delivered but no customer timestamp", d["delivered_without_customer_timestamp_excluded"], s9["excluded_missing_timestamp"], 0)
    pds, sds = tab("E_delivery_by_state"), sql("Q09_02")
    m = pds[pds["meets_min_orders"]].merge(sds, on="customer_state", suffixes=("_py", "_sql"))
    check("Delivery", "max abs diff state avg delivery days", (m["avg_delivery_days_py"] - m["avg_delivery_days_sql"]).abs().max(), 0, 0.01)
    check("Delivery", "max abs diff state late rate (pp)", (m["late_rate"] * 100 - m["late_rate_pct"]).abs().max(), 0, 0.01)

    # 9. Satisfaction --------------------------------------------------------------------------------
    rd, srd = tab("F_review_distribution"), sql("Q09_04")
    check("Satisfaction", "max abs diff review-score counts", (rd["orders_latest_review"].to_numpy() - srd["orders"].to_numpy()).__abs__().max(), 0, 0)
    bd, sbd = tab("F_review_by_delay_bucket"), sql("Q09_05")
    check("Satisfaction", "max abs diff orders per delay bucket", (bd["orders"].to_numpy() - sbd["orders"].to_numpy()).__abs__().max(), 0, 0)
    check("Satisfaction", "max abs diff avg review per delay bucket", (bd["avg_review"].to_numpy() - sbd["avg_review"].to_numpy()).__abs__().max(), 0, 1e-3)

    # 10. Payments ---------------------------------------------------------------------------------------
    pp, sp = tab("G_payment_methods").set_index("payment_type"), sql("Q10_01").set_index("payment_type")
    check("Payments", "max abs diff total value by method (R$)", (pp["total_value"] - sp["total_value"].reindex(pp.index)).abs().max(), 0, 0.01)
    check("Payments", "max abs diff distinct orders by method", (pp["orders"] - sp["orders"].reindex(pp.index)).abs().max(), 0, 0)
    rc, s10 = py["payment_reconciliation"], sql("Q10_04").iloc[0]
    check("Payments", "orders compared in reconciliation", rc["orders_with_items_and_payments"], s10["orders_compared"], 0)
    check("Payments", "orders matching items+freight within R$0.05", rc["orders_matching_within_tolerance"], s10["matching"], 0)
    check("Payments", "orders paid more than items+freight", rc["mismatched_payment_above_items"], s10["paid_more_than_items"], 0)

    # 11. Sellers ----------------------------------------------------------------------------------------------
    sd = sql("Q08_02")
    check("Sellers", "top-decile seller revenue share (%)", py["concentration"]["top10pct_sellers_share"] * 100, sd.iloc[0]["cumulative_pct"], 0.2)

    # 12. Join-multiplication guard -----------------------------------------------------------------------------
    v = pd.read_csv(VALIDATION_DIR / "sql_data_validation.csv")
    check("Join safety", "SQL integrity checks failing", int((v["status"] == "FAIL").sum()), 0, 0)
    inflation = float(v.loc[v["check_name"].str.contains("items JOIN payments"), "actual"].iloc[0])
    rows.append({"area": "Join safety", "check": "naive items-JOIN-payments inflates SUM(price) (R$, proves why pre-aggregation is used)",
                 "python": "n/a", "sql_or_raw": inflation, "abs_diff": np.nan, "tolerance": np.nan, "status": "PASS" if inflation > 0 else "FAIL"})

    report = pd.DataFrame(rows)
    report.to_csv(VALIDATION_DIR / "validation_report.csv", index=False)
    n_fail = int((report["status"] == "FAIL").sum())
    lines = ["# Validation report - Python vs SQL vs raw files", "",
             f"**{len(report) - n_fail} of {len(report)} checks passed, {n_fail} failed.**", "",
             "| Area | Check | Python | SQL / raw | Abs. diff | Status |", "|---|---|---:|---:|---:|:---:|"]
    for r in report.itertuples():
        fmt = lambda x: f"{x:,.4f}".rstrip("0").rstrip(".") if isinstance(x, (int, float, np.floating, np.integer)) and not pd.isna(x) else str(x)
        lines.append(f"| {r.area} | {r.check} | {fmt(r.python)} | {fmt(r.sql_or_raw)} | {fmt(r.abs_diff)} | {r.status} |")
    (VALIDATION_DIR / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Validation: {len(report) - n_fail}/{len(report)} passed, {n_fail} failed")
    if n_fail:
        print(report[report["status"] == "FAIL"].to_string(index=False))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
