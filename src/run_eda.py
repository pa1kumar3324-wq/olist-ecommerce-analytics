"""Step 2 - Run the full exploratory analysis.

Writes: outputs/tables/*.csv, outputs/tables/kpis.json, outputs/figures/*.png
Run:    python src/run_eda.py
"""
import json

import pandas as pd

import analysis as a
import viz
from config import TABLES_DIR, ensure_output_dirs


def save_table(df: pd.DataFrame, name: str) -> None:
    df.to_csv(TABLES_DIR / f"{name}.csv", index=False)


def main() -> dict:
    ensure_output_dirs()
    viz.apply_theme()
    t = a.load_tables()
    orders = a.build_order_facts(t)
    items = a.build_item_facts(t, orders)
    results: dict = {}

    # A. overall --------------------------------------------------------------
    kpis = a.overall_kpis(orders, items, t["order_payments"], t["order_reviews"])
    save_table(kpis, "A_overall_kpis"); save_table(a.order_status_summary(orders), "A_order_status")

    # B. sales -----------------------------------------------------------------
    monthly = a.monthly_performance(orders); yoy = a.like_for_like_yoy(orders); seas = a.seasonality(orders)
    save_table(monthly, "B_monthly_performance"); save_table(yoy, "B_yoy_like_for_like")
    for k, v in seas.items(): save_table(v, f"B_seasonality_{k}")
    viz.monthly_revenue_orders(monthly); viz.monthly_aov(monthly); viz.yoy(yoy); viz.seasonality(seas["weekday"], seas["hour"])

    # C. products --------------------------------------------------------------
    cat = a.category_performance(items); growth = a.category_growth(items)
    save_table(cat, "C_category_performance"); save_table(growth, "C_category_growth")
    save_table(a.monthly_category_revenue(items), "C_monthly_category_revenue")
    viz.top_categories(cat); viz.category_pareto(cat); viz.category_price_volume(cat); viz.category_growth(growth)

    # D. customers -------------------------------------------------------------
    cust = a.customer_table(orders); rep = a.repeat_summary(cust, orders); freq = a.frequency_distribution(cust)
    states = a.state_performance(orders); cohort = a.cohort_retention(orders)
    save_table(freq, "D_purchase_frequency"); save_table(states, "D_state_performance"); save_table(cohort, "D_cohort_retention")
    viz.customer_frequency(freq, rep); viz.state_revenue(states); viz.cohort_heatmap(cohort)

    # E. delivery --------------------------------------------------------------
    dsum = a.delivery_summary(orders); dstate = a.delivery_by_state(orders); dmonth = a.delivery_by_month(orders)
    save_table(dstate, "E_delivery_by_state"); save_table(dmonth, "E_delivery_by_month")
    viz.delivery_distribution(a.delivered_orders(orders)); viz.delivery_by_state(dstate); viz.delivery_trend(dmonth)

    # F. satisfaction ----------------------------------------------------------
    rdist = a.review_distribution(orders, t["order_reviews"]); by_delay = a.satisfaction_by_delay(orders)
    late_vs = a.satisfaction_late_vs_ontime(orders); corr = a.delay_review_correlation(orders)
    sstate = a.satisfaction_by_state(orders); drivers = a.low_score_drivers(orders)
    for name, df in (("F_review_distribution", rdist), ("F_review_by_delay_bucket", by_delay), ("F_late_vs_ontime", late_vs),
                     ("F_review_by_state", sstate), ("F_low_score_drivers", drivers)):
        save_table(df, name)
    viz.review_distribution(rdist); viz.review_by_delay(by_delay); viz.review_by_category(cat); viz.review_by_state(sstate)

    # G. payments --------------------------------------------------------------
    pm = a.payment_methods(t["order_payments"]); inst = a.installment_distribution(t["order_payments"])
    pbo = a.payment_behaviour_by_order(orders); recon = a.payment_reconciliation(orders)
    save_table(pm, "G_payment_methods"); save_table(inst, "G_installments"); save_table(a.installments_by_value(t["order_payments"]), "G_installments_by_value")
    save_table(pbo, "G_payment_by_order")
    viz.payment_methods(pm, inst)

    # sellers ------------------------------------------------------------------
    sellers = a.seller_performance(items); save_table(sellers.head(200), "H_seller_performance_top200")
    viz.seller_concentration(sellers)

    results = {
        "kpis": {r.kpi: r.value for r in kpis.itertuples()},
        "repeat": rep, "delivery": dsum, "correlation": corr, "payment_reconciliation": recon,
        "mixed_payment_order_share": pbo.attrs["mixed_method_order_share"],
        "concentration": {
            "top_category_share": float(cat["revenue_share"].iloc[0]),
            "categories_for_50pct": int((cat["cumulative_revenue_share"] < 0.5).sum() + 1),
            "categories_for_80pct": int((cat["cumulative_revenue_share"] < 0.8).sum() + 1),
            "total_categories": len(cat),
            "top3_states_revenue_share": float(states["revenue_share"].head(3).sum()),
            "sp_revenue_share": float(states.loc[states["customer_state"] == "SP", "revenue_share"].iloc[0]),
            "top1pct_sellers_share": a.pareto_share(sellers["revenue"], 0.01),
            "top10pct_sellers_share": a.pareto_share(sellers["revenue"], 0.10),
            "sellers": len(sellers),
        },
    }
    (TABLES_DIR / "kpis.json").write_text(json.dumps(results, indent=2, default=float))
    print("EDA complete: tables ->", TABLES_DIR, "| figures ->", len(list(viz.FIGURES_DIR.glob('*.png'))))
    return results


if __name__ == "__main__":
    main()
