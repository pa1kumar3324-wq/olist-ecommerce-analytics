"""Step 6 - Render PNG previews of the 4 Power BI pages from the real analytical data.

These are LAYOUT PREVIEWS drawn with matplotlib (a .pbix cannot be authored without Power BI
Desktop). They show exactly which visuals, fields and numbers each report page should contain;
build the interactive version from powerbi/DASHBOARD_SPEC.md.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

import analysis as a
import viz
from config import POWERBI_DATA_DIR, POWERBI_PREVIEW_DIR, TABLES_DIR, ensure_output_dirs

BG, CARD = "#F4F6F9", "white"
NAVY, TEAL, AMBER, RED, GREY = viz.NAVY, viz.TEAL, viz.AMBER, viz.RED, viz.GREY
W, H = 16, 9


def tab(name):
    return pd.read_csv(TABLES_DIR / f"{name}.csv")


def page(title: str, subtitle: str, page_no: int):
    fig = plt.figure(figsize=(W, H), facecolor=BG)
    hdr = fig.add_axes([0, 0.925, 1, 0.075]); hdr.set_facecolor(NAVY); hdr.set_xticks([]); hdr.set_yticks([])
    for s in hdr.spines.values(): s.set_visible(False)
    hdr.text(0.015, 0.55, title, color="white", fontsize=20, fontweight="bold", va="center", transform=hdr.transAxes)
    hdr.text(0.015, 0.14, subtitle, color="#B8C4D9", fontsize=9.5, va="center", transform=hdr.transAxes)
    for i, name in enumerate(["Executive Overview", "Product Performance", "Customer Analytics", "Delivery & Satisfaction"], 1):
        hdr.text(0.62 + (i - 1) * 0.09, 0.5, name, color="white" if i == page_no else "#8EA0BF", fontsize=8.5,
                 fontweight="bold" if i == page_no else "normal", va="center", transform=hdr.transAxes)
    fig.text(0.985, 0.012, "PREVIEW - layout rendered in Python from the project data (not a Power BI screenshot)", ha="right", fontsize=7.5, color=GREY)
    return fig


def card(fig, x, y, w, h, label, value, note="", color=NAVY):
    ax = fig.add_axes([x, y, w, h]); ax.set_facecolor(CARD); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color("#DDE3EC")
    ax.add_patch(plt.Rectangle((0, 0), 0.012, 1, color=color, transform=ax.transAxes))
    ax.text(0.06, 0.74, label.upper(), fontsize=8.5, color=GREY, fontweight="bold", transform=ax.transAxes)
    ax.text(0.06, 0.30, value, fontsize=21, color=color, fontweight="bold", transform=ax.transAxes)
    if note: ax.text(0.06, 0.07, note, fontsize=7.5, color=GREY, transform=ax.transAxes)


def panel(fig, x, y, w, h, title):
    left_pad = 0.075  # room for category / state tick labels
    ax = fig.add_axes([x + left_pad, y, w - left_pad, h]); ax.set_facecolor(CARD); ax.set_title(title, loc="left", x=-left_pad / (1 - left_pad / w) * 0.0 - left_pad / (w - left_pad), fontsize=10.5, fontweight="bold", color=NAVY, pad=7)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.grid(color="#EEF1F5"); ax.tick_params(labelsize=8)
    return ax


def pct(v, _=None): return f"{v:.0%}"


def bubble_map(ax, geo: pd.DataFrame, value_col: str, color=NAVY, fmt=lambda v: f"{v:,.0f}"):
    ax.scatter(geo["lng"], geo["lat"], s=geo[value_col] / geo[value_col].max() * 1500 + 12, color=color, alpha=0.55, edgecolor="white")
    for r in geo.nlargest(6, value_col).itertuples():
        ax.annotate(r.state, (r.lng, r.lat), fontsize=8, fontweight="bold", ha="center", va="center", color="white" if r.state == "SP" else "#111")
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False); ax.set_aspect("equal", adjustable="datalim")
    for s in ax.spines.values(): s.set_visible(False)


def main():
    ensure_output_dirs(); viz.apply_theme(); plt.rcParams["axes.titlesize"] = 10.5
    k = json.loads((TABLES_DIR / "kpis.json").read_text()); kp, rp, dl = k["kpis"], k["repeat"], k["delivery"]
    monthly = tab("B_monthly_performance"); full = monthly[monthly["is_full_month"]]
    cat = tab("C_category_performance"); states = tab("D_state_performance")
    geo = pd.read_csv(POWERBI_DATA_DIR / "dim_geography.csv").merge(states, left_on="state", right_on="customer_state", how="left").fillna(0)

    # ------------------------------------------------------------------ page 1
    fig = page("Olist E-Commerce | Executive Overview", "Product revenue excludes freight; canceled/unavailable orders excluded. Trend uses complete months Jan-2017 to Aug-2018.", 1)
    cw = 0.2275
    card(fig, 0.015, 0.80, cw, 0.105, "Product revenue", f"R$ {kp['Product revenue (R$)']/1e6:.2f}M", f"+ freight R$ {kp['Freight revenue (R$)']/1e6:.2f}M")
    card(fig, 0.015 + (cw + 0.0117), 0.80, cw, 0.105, "Sale orders", f"{kp['Sale orders']:,.0f}", f"{kp['Cancellation rate']:.2%} cancelled", TEAL)
    card(fig, 0.015 + 2 * (cw + 0.0117), 0.80, cw, 0.105, "Avg order value", f"R$ {kp['Average order value - product only (R$)']:.2f}", "product only", AMBER)
    card(fig, 0.015 + 3 * (cw + 0.0117), 0.80, cw, 0.105, "Unique customers", f"{kp['Unique customers (customer_unique_id)']:,.0f}", "customer_unique_id", RED)
    ax = panel(fig, 0.015, 0.44, 0.45, 0.33, "Monthly product revenue (R$)")
    ax.bar(full["purchase_month"], full["product_revenue"], color=NAVY); ax.yaxis.set_major_formatter(FuncFormatter(viz.money_k)); plt.setp(ax.get_xticklabels(), rotation=60, ha="right", fontsize=7)
    ax = panel(fig, 0.50, 0.44, 0.485, 0.33, "Monthly orders")
    ax.plot(full["purchase_month"], full["orders"], color=TEAL, marker="o", ms=4); ax.fill_between(range(len(full)), full["orders"], color=TEAL, alpha=0.12); plt.setp(ax.get_xticklabels(), rotation=60, ha="right", fontsize=7); ax.set_ylim(0, None)
    ax = panel(fig, 0.015, 0.04, 0.45, 0.26, "Revenue by category (top 10)")
    d = cat.head(10).iloc[::-1]; ax.barh(d["category"], d["revenue"], color=NAVY); ax.xaxis.set_major_formatter(FuncFormatter(viz.money_k)); ax.grid(axis="y", visible=False)
    ax = panel(fig, 0.50, 0.04, 0.485, 0.26, "Revenue by customer state (bubble map; size = revenue)")
    bubble_map(ax, geo, "product_revenue")
    fig.savefig(POWERBI_PREVIEW_DIR / "page1_executive_overview.png", dpi=110); plt.close(fig)

    # ------------------------------------------------------------------ page 2
    fig = page("Olist E-Commerce | Product Performance", "Categories use the English translation table; 610 products without a category appear as 'unknown'.", 2)
    ax = panel(fig, 0.015, 0.47, 0.40, 0.43, "Category revenue - top 15")
    d = cat.head(15).iloc[::-1]; ax.barh(d["category"], d["revenue"], color=NAVY); ax.xaxis.set_major_formatter(FuncFormatter(viz.money_k)); ax.grid(axis="y", visible=False)
    for y, s in enumerate(d["revenue_share"]): ax.text(d["revenue"].iloc[y], y, f" {s:.1%}", va="center", fontsize=7.5)
    ax = panel(fig, 0.435, 0.47, 0.265, 0.43, "Items sold - top 10 by volume")
    d = cat.nlargest(10, "items").iloc[::-1]; ax.barh(d["category"], d["items"], color=TEAL); ax.grid(axis="y", visible=False)
    ax = panel(fig, 0.72, 0.47, 0.265, 0.43, "Average selling price (top 10 revenue)")
    d = cat.head(10).iloc[::-1]; ax.barh(d["category"], d["avg_price"], color=AMBER); ax.grid(axis="y", visible=False); ax.set_yticklabels([])
    ax = panel(fig, 0.015, 0.035, 0.30, 0.38, "Pareto: cumulative revenue share")
    ax.plot(range(1, len(cat) + 1), cat["cumulative_revenue_share"], color=NAVY, lw=2); ax.yaxis.set_major_formatter(FuncFormatter(pct)); ax.axhline(0.8, ls=":", color=AMBER)
    ax.text(20, 0.72, "18 of 74 categories = 80%", fontsize=8, color=AMBER)
    ax = panel(fig, 0.335, 0.035, 0.30, 0.38, "Price vs volume (bubble = revenue)")
    d = cat.head(25); ax.scatter(d["avg_price"], d["items"], s=d["revenue"] / d["revenue"].max() * 700 + 20, color=NAVY, alpha=0.55); ax.set_xscale("log"); ax.set_yscale("log")
    ax = fig.add_axes([0.655, 0.035, 0.33, 0.38]); ax.axis("off"); ax.set_title("Top categories table", loc="left", fontsize=10.5, fontweight="bold", color=NAVY)
    t = cat.head(8)[["category", "revenue", "revenue_share", "avg_price", "avg_review"]]
    cells = [[r.category, f"{r.revenue/1e3:,.0f}K", f"{r.revenue_share:.1%}", f"{r.avg_price:,.0f}", f"{r.avg_review:.2f}"] for r in t.itertuples()]
    tb = ax.table(cellText=cells, colLabels=["Category", "Revenue R$", "Share", "Avg price", "Review"], loc="upper center", cellLoc="left")
    tb.auto_set_font_size(False); tb.set_fontsize(8); tb.scale(1, 1.5)
    for (r, c), cell in tb.get_celld().items():
        cell.set_edgecolor("#E3E8F0"); cell.set_facecolor(NAVY if r == 0 else CARD)
        if r == 0: cell.set_text_props(color="white", fontweight="bold")
    fig.savefig(POWERBI_PREVIEW_DIR / "page2_product_performance.png", dpi=110); plt.close(fig)

    # ------------------------------------------------------------------ page 3
    freq = tab("D_purchase_frequency"); cohort = tab("D_cohort_retention"); wk = tab("B_seasonality_weekday")
    fig = page("Olist E-Commerce | Customer Analytics", "Customers are counted by customer_unique_id (customer_id is created per order). Repeat = 2+ non-cancelled orders within the data window.", 3)
    card(fig, 0.015, 0.80, cw, 0.105, "Unique customers", f"{rp['unique_customers']:,}", "customer_unique_id")
    card(fig, 0.015 + (cw + 0.0117), 0.80, cw, 0.105, "Repeat customer rate", f"{rp['repeat_rate']:.1%}", f"{rp['repeat_customers']:,} customers", RED)
    card(fig, 0.015 + 2 * (cw + 0.0117), 0.80, cw, 0.105, "Revenue from repeaters", f"{rp['revenue_from_repeat_customers_share']:.1%}", "of product revenue", AMBER)
    card(fig, 0.015 + 3 * (cw + 0.0117), 0.80, cw, 0.105, "Median days to 2nd order", f"{rp['median_days_between_first_and_second_order']:.0f}", f"{rp['repeat_customers_with_second_order_within_1_day']:,} within 1 day", TEAL)
    ax = panel(fig, 0.015, 0.44, 0.30, 0.33, "Purchase frequency (orders per customer)")
    ax.bar(freq["orders"].astype(str), freq["customers"], color=[NAVY] + [AMBER] * 4); ax.set_yscale("log"); ax.set_xlabel("orders", fontsize=8)
    ax = panel(fig, 0.34, 0.44, 0.31, 0.33, "Cohort retention (% reordering, +1..+6 months)")
    cols = [str(i) for i in range(1, 7)]; im = ax.imshow(cohort[cols].to_numpy() * 100, cmap="Blues", aspect="auto"); ax.set_yticks(range(len(cohort))); ax.set_yticklabels(cohort["cohort"], fontsize=7); ax.set_xticks(range(6)); ax.set_xticklabels([f"+{c}" for c in cols], fontsize=8); ax.grid(False)
    ax = panel(fig, 0.675, 0.44, 0.31, 0.33, "Customers by state (bubble map)")
    bubble_map(ax, geo, "customers", TEAL)
    ax = panel(fig, 0.015, 0.04, 0.30, 0.26, "Top 10 states by revenue")
    d = states.head(10).iloc[::-1]; ax.barh(d["customer_state"], d["revenue_share"], color=NAVY); ax.xaxis.set_major_formatter(FuncFormatter(pct)); ax.grid(axis="y", visible=False)
    ax = panel(fig, 0.34, 0.04, 0.31, 0.26, "Share of orders by weekday")
    ax.bar(wk["weekday"].str[:3], wk["share_of_orders"], color=TEAL); ax.yaxis.set_major_formatter(FuncFormatter(pct))
    ax = panel(fig, 0.675, 0.04, 0.31, 0.26, "Average order value by state (top 10 revenue)")
    d = states.head(10).iloc[::-1]; ax.barh(d["customer_state"], d["aov"], color=AMBER); ax.grid(axis="y", visible=False)
    fig.savefig(POWERBI_PREVIEW_DIR / "page3_customer_analytics.png", dpi=110); plt.close(fig)

    # ------------------------------------------------------------------ page 4
    t_ = a.load_tables(); of = a.build_order_facts(t_); dd = a.delivered_orders(of)
    dm = tab("E_delivery_by_month"); dm = dm[dm["is_full_month"]]; bd = tab("F_review_by_delay_bucket"); rd = tab("F_review_distribution"); ds = tab("E_delivery_by_state"); ds = ds[ds["meets_min_orders"]]
    fig = page("Olist E-Commerce | Delivery & Satisfaction", "Delivery KPIs: delivered orders with a customer-delivery timestamp. Late = delivered on a later calendar date than estimated. Reviews: latest per order.", 4)
    card(fig, 0.015, 0.80, cw, 0.105, "Avg delivery time", f"{dl['avg_delivery_days']:.1f} days", f"median {dl['median_delivery_days']:.1f} | p90 {dl['p90_delivery_days']:.1f}")
    card(fig, 0.015 + (cw + 0.0117), 0.80, cw, 0.105, "Avg estimated time", f"{dl['avg_estimated_days']:.1f} days", "promise shown to customers", AMBER)
    card(fig, 0.015 + 2 * (cw + 0.0117), 0.80, cw, 0.105, "Late delivery rate", f"{dl['late_delivery_rate']:.1%}", f"{dl['late_delivery_rate_strict_timestamp']:.1%} on strict timestamp", RED)
    card(fig, 0.015 + 3 * (cw + 0.0117), 0.80, cw, 0.105, "Avg review score", f"{kp['Average review score (1 review per order)']:.2f} / 5", f"{kp['Reviewed orders']:,.0f} reviewed orders", TEAL)
    ax = panel(fig, 0.015, 0.44, 0.31, 0.33, "Estimated vs actual delivery time (days)")
    ax.hist(dd["estimated_days"].clip(upper=60), bins=50, color=AMBER, alpha=0.6, label="Estimated"); ax.hist(dd["delivery_days"].clip(upper=60), bins=50, color=NAVY, alpha=0.8, label="Actual"); ax.legend(fontsize=8)
    ax = panel(fig, 0.34, 0.44, 0.31, 0.33, "Avg delivery days (line) and late rate (bars) by month")
    ax2 = ax.twinx(); ax2.bar(dm["purchase_month"], dm["late_rate"], color=RED, alpha=0.3); ax2.yaxis.set_major_formatter(FuncFormatter(pct)); ax2.grid(False)
    ax.plot(dm["purchase_month"], dm["avg_delivery_days"], color=NAVY, marker="o", ms=3); ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False); plt.setp(ax.get_xticklabels(), rotation=60, ha="right", fontsize=6.5)
    ax = panel(fig, 0.675, 0.44, 0.31, 0.33, "Review score distribution")
    ax.bar(rd["review_score"], rd["share_orders"], color=[RED, RED, AMBER, TEAL, TEAL]); ax.yaxis.set_major_formatter(FuncFormatter(pct))
    ax = panel(fig, 0.015, 0.04, 0.45, 0.26, "Review score by delivery vs estimate (delivery performance vs satisfaction)")
    ax.bar(bd["delay_bucket"], bd["avg_review"], color=[TEAL] * 3 + [AMBER] + [RED] * 3); ax.set_ylim(0, 5); plt.setp(ax.get_xticklabels(), rotation=18, fontsize=7.5)
    ax = panel(fig, 0.50, 0.04, 0.485, 0.26, "Late delivery rate by state (min. 100 delivered orders)")
    d = ds.sort_values("late_rate", ascending=False).head(14).iloc[::-1]; ax.barh(d["customer_state"], d["late_rate"], color=RED); ax.xaxis.set_major_formatter(FuncFormatter(pct)); ax.grid(axis="y", visible=False)
    fig.savefig(POWERBI_PREVIEW_DIR / "page4_delivery_satisfaction.png", dpi=110); plt.close(fig)
    print("Dashboard previews written to", POWERBI_PREVIEW_DIR)


if __name__ == "__main__":
    main()
