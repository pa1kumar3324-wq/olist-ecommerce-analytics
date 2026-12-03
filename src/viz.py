"""Consistent chart theme + plotting helpers (matplotlib only, saved as PNG)."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from config import FIGURES_DIR

NAVY, TEAL, AMBER, RED, GREY, LIGHT = "#1F3A5F", "#2A9D8F", "#E9A23B", "#D1495B", "#8D99AE", "#E8ECF1"
PALETTE = [NAVY, TEAL, AMBER, RED, "#6C5B7B", GREY]


def apply_theme() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#B0B7C3",
        "axes.grid": True, "grid.color": LIGHT, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 13, "axes.titleweight": "bold",
        "axes.titlecolor": NAVY, "axes.labelcolor": "#44506A", "xtick.color": "#44506A", "ytick.color": "#44506A",
        "legend.frameon": False,
    })


def money_k(x, _=None):
    return f"R${x/1e6:.1f}M" if abs(x) >= 1e6 else f"R${x/1e3:.0f}K"


def save(fig, name: str):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / name, bbox_inches="tight")
    plt.close(fig)


def subtitle(ax, text: str):
    ax.set_title(ax.get_title(), pad=22)
    ax.text(0, 1.02, text, transform=ax.transAxes, fontsize=9, color=GREY, va="bottom")


def _continuous_months(m: pd.DataFrame) -> pd.DataFrame:
    """Insert months with no orders (e.g. 2016-11) so the time axis has no hidden gaps."""
    full = pd.period_range(m["purchase_month"].min(), m["purchase_month"].max(), freq="M").astype(str)
    out = m.set_index("purchase_month").reindex(full).rename_axis("purchase_month").reset_index()
    out["is_full_month"] = out["is_full_month"].fillna(False).astype(bool)
    return out.fillna({"product_revenue": 0, "orders": 0})


def monthly_revenue_orders(m: pd.DataFrame):
    m = _continuous_months(m)
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.5), sharex=True)
    colors = [NAVY if f else "#C3CAD6" for f in m["is_full_month"]]
    x = np.arange(len(m))
    axes[0].bar(x, m["product_revenue"], color=colors)
    axes[0].yaxis.set_major_formatter(FuncFormatter(money_k)); axes[0].set_title("Monthly product revenue")
    subtitle(axes[0], "Grey / missing bars = incomplete or empty months (Sep-Dec 2016 incl. no Nov-2016 orders; Sep-Oct 2018) - not business declines")
    axes[1].bar(x, m["orders"], color=[TEAL if f else "#C3CAD6" for f in m["is_full_month"]]); axes[1].set_title("Monthly orders")
    axes[1].set_xticks(x); axes[1].set_xticklabels(m["purchase_month"], rotation=60, ha="right")
    i = m.loc[m["product_revenue"].idxmax()]; j = m.index.get_loc(m["product_revenue"].idxmax())
    axes[0].annotate(f"Peak {i['purchase_month']}\n{money_k(i['product_revenue'])}", (j, i["product_revenue"]),
                     xytext=(j - 5, i["product_revenue"] * 0.97), arrowprops=dict(arrowstyle="->", color=RED), color=RED, fontsize=9)
    save(fig, "01_monthly_revenue_orders.png")


def monthly_aov(m: pd.DataFrame):
    f = m[m["is_full_month"]]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.plot(f["purchase_month"], f["aov"], marker="o", color=NAVY)
    ax.axhline(f["aov"].mean(), ls="--", color=GREY); ax.set_ylim(bottom=0)
    ax.set_title("Average order value (product revenue per order), full months only")
    ax.set_ylabel("R$ per order"); plt.setp(ax.get_xticklabels(), rotation=60, ha="right")
    save(fig, "02_monthly_aov.png")


def yoy(yoy_df: pd.DataFrame):
    d = yoy_df[yoy_df["month_num"] != "Jan-Aug total"]
    fig, ax = plt.subplots(figsize=(11, 4.5)); w = 0.38; x = np.arange(len(d))
    ax.bar(x - w / 2, d["revenue_2017"], w, label="2017", color="#9FB3CE"); ax.bar(x + w / 2, d["revenue_2018"], w, label="2018", color=NAVY)
    ax.set_xticks(x); ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"])
    ax.yaxis.set_major_formatter(FuncFormatter(money_k)); ax.legend()
    ax.set_title("Like-for-like revenue: Jan-Aug 2017 vs Jan-Aug 2018")
    save(fig, "03_yoy_like_for_like.png")


def seasonality(weekday: pd.DataFrame, hour: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
    axes[0].bar(weekday["weekday"].str[:3], weekday["share_of_orders"], color=NAVY)
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); axes[0].set_title("Share of orders by weekday")
    axes[1].bar(hour["hour"], hour["share_of_orders"], color=TEAL)
    axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); axes[1].set_title("Share of orders by hour of day")
    axes[1].set_xlabel("Hour (purchase timestamp)")
    save(fig, "04_weekday_hour_pattern.png")


def top_categories(cat: pd.DataFrame, n=15):
    d = cat.head(n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(d["category"], d["revenue"], color=NAVY)
    for y, (r, s) in enumerate(zip(d["revenue"], d["revenue_share"])):
        ax.text(r, y, f"  {money_k(r)}  ({s:.1%})", va="center", fontsize=8.5, color="#44506A")
    ax.xaxis.set_major_formatter(FuncFormatter(money_k)); ax.set_xlim(0, d["revenue"].max() * 1.22)
    ax.set_title(f"Top {n} categories by product revenue"); ax.grid(axis="y", visible=False)
    save(fig, "05_top_categories_revenue.png")


def category_pareto(cat: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 4.5)); x = np.arange(1, len(cat) + 1)
    ax.plot(x, cat["cumulative_revenue_share"], color=NAVY, lw=2)
    for thr, c in ((0.5, TEAL), (0.8, AMBER)):
        k = int((cat["cumulative_revenue_share"] < thr).sum() + 1)
        ax.axhline(thr, ls=":", color=c); ax.axvline(k, ls=":", color=c); ax.text(k + 0.5, thr - 0.07, f"{k} categories = {thr:.0%}", color=c, fontsize=9)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); ax.set_xlabel("Categories ranked by revenue"); ax.set_ylim(0, 1.02)
    ax.set_title("Category revenue concentration (cumulative share)")
    save(fig, "06_category_pareto.png")


def category_price_volume(cat: pd.DataFrame, n=25):
    d = cat.head(n)
    fig, ax = plt.subplots(figsize=(11, 6.5))
    sc = ax.scatter(d["avg_price"], d["items"], s=d["revenue"] / d["revenue"].max() * 1800 + 30, c=d["freight_to_price_ratio"], cmap="viridis_r", alpha=0.8, edgecolor="white")
    for _, r in d.iterrows():
        ax.annotate(r["category"], (r["avg_price"], r["items"]), fontsize=7.5, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("Average item price (R$)"); ax.set_ylabel("Items sold"); ax.set_xscale("log"); ax.set_yscale("log")
    plt.colorbar(sc, label="Freight / price ratio")
    ax.set_title("Top 25 categories: price vs volume (bubble = revenue)")
    save(fig, "07_category_price_vs_volume.png")


def category_growth(g: pd.DataFrame):
    d = g.sort_values("growth")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(d["category"], d["growth"], color=[TEAL if v >= 0 else RED for v in d["growth"]])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0%}")); ax.axvline(0, color="black", lw=0.8)
    ax.set_title("Revenue growth Jan-Aug 2018 vs Jan-Aug 2017 (15 largest categories)"); ax.grid(axis="y", visible=False)
    save(fig, "08_category_growth.png")


def customer_frequency(freq: pd.DataFrame, summary: dict):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(freq["orders"], freq["customers"], color=[NAVY] + [AMBER] * (len(freq) - 1))
    for i, (c, s) in enumerate(zip(freq["customers"], freq["share"])):
        ax.text(i, c, f"{c:,}\n{s:.1%}", ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, freq["customers"].max() * 1.18); ax.set_xlabel("Orders per customer (customer_unique_id)")
    ax.set_title(f"Purchase frequency - repeat rate {summary['repeat_rate']:.1%}")
    save(fig, "09_customer_frequency.png")


def state_revenue(states: pd.DataFrame, n=10):
    d = states.head(n).iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    axes[0].barh(d["customer_state"], d["product_revenue"], color=NAVY); axes[0].xaxis.set_major_formatter(FuncFormatter(money_k))
    axes[0].set_title("Revenue by customer state (top 10)"); axes[0].grid(axis="y", visible=False)
    for y, s in enumerate(d["revenue_share"]): axes[0].text(d["product_revenue"].iloc[y], y, f" {s:.1%}", va="center", fontsize=9)
    axes[1].barh(d["customer_state"], d["freight_to_price_ratio"], color=AMBER); axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[1].set_title("Freight as % of product revenue"); axes[1].grid(axis="y", visible=False)
    save(fig, "10_state_revenue_freight.png")


def cohort_heatmap(ret: pd.DataFrame):
    cols = [c for c in ret.columns if isinstance(c, (int, np.integer))]
    data = ret[cols].to_numpy() * 100
    fig, ax = plt.subplots(figsize=(8.5, 6))
    im = ax.imshow(data, cmap="Blues", vmin=0, vmax=np.nanmax(data))
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([f"+{c}m" for c in cols]); ax.set_yticks(range(len(ret))); ax.set_yticklabels(ret["cohort"])
    for i in range(data.shape[0]):
        for j in range(data.shape[1]): ax.text(j, i, f"{data[i, j]:.1f}", ha="center", va="center", fontsize=8)
    ax.grid(False); plt.colorbar(im, label="% of cohort ordering again")
    ax.set_title("Cohort retention: % of first-time buyers ordering again k months later", fontsize=11)
    save(fig, "11_cohort_retention.png")


def delivery_distribution(d: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    axes[0].hist(d["delivery_days"].clip(upper=60), bins=60, color=NAVY, alpha=0.85, label="Actual")
    axes[0].hist(d["estimated_days"].clip(upper=60), bins=60, color=AMBER, alpha=0.55, label="Estimated")
    axes[0].axvline(d["delivery_days"].median(), color=RED, ls="--"); axes[0].legend()
    axes[0].set_xlabel("Days from purchase (capped at 60)"); axes[0].set_title("Actual vs estimated delivery time")
    clipped = d["delay_days"].clip(-30, 30)
    axes[1].hist(clipped, bins=61, color=[TEAL][0]); axes[1].axvline(0.5, color=RED, ls="--")
    axes[1].set_xlabel("Days vs estimated date (negative = early, clipped +/-30)"); axes[1].set_title("Delivery vs promise")
    save(fig, "12_delivery_distribution.png")


def delivery_by_state(ds: pd.DataFrame):
    d = ds[ds["meets_min_orders"]].sort_values("avg_delivery_days")
    fig, axes = plt.subplots(1, 2, figsize=(13, 7), sharey=True)
    axes[0].barh(d["customer_state"], d["avg_delivery_days"], color=NAVY); axes[0].set_title("Average delivery days"); axes[0].grid(axis="y", visible=False)
    axes[1].barh(d["customer_state"], d["late_rate"], color=RED); axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[1].set_title("Late delivery rate"); axes[1].grid(axis="y", visible=False)
    save(fig, "13_delivery_by_state.png")


def delivery_trend(dm: pd.DataFrame):
    f = dm[dm["is_full_month"]]
    fig, ax = plt.subplots(figsize=(12, 4.5)); ax2 = ax.twinx()
    ax.plot(f["purchase_month"], f["avg_delivery_days"], color=NAVY, marker="o", label="Avg delivery days")
    ax2.bar(f["purchase_month"], f["late_rate"], color=RED, alpha=0.28, label="Late rate"); ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax2.grid(False); ax.set_ylim(0, None); ax.set_ylabel("Days"); plt.setp(ax.get_xticklabels(), rotation=60, ha="right")
    ax.set_title("Delivery time and late rate by purchase month"); ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
    save(fig, "14_delivery_trend.png")


def review_distribution(rd: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    ax.bar(rd["review_score"], rd["share_orders"], color=[RED, RED, AMBER, TEAL, TEAL])
    for s, v in zip(rd["review_score"], rd["share_orders"]): ax.text(s, v, f"{v:.1%}", ha="center", va="bottom")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); ax.set_ylim(0, rd["share_orders"].max() * 1.15)
    ax.set_xlabel("Review score (latest review per order)"); ax.set_title("Review score distribution")
    save(fig, "15_review_distribution.png")


def review_by_delay(sd: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.bar(sd["delay_bucket"].astype(str), sd["avg_review"], color=[TEAL] * 3 + [AMBER] + [RED] * 3)
    for i, (v, n) in enumerate(zip(sd["avg_review"], sd["orders"])): ax.text(i, v, f"{v:.2f}\n(n={n:,})", ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, 5.6); ax.set_ylabel("Average review score"); plt.setp(ax.get_xticklabels(), rotation=20)
    ax.set_title("Average review score by delivery vs estimated date"); subtitle(ax, "Association, not proof of causation")
    save(fig, "16_review_by_delay.png")


def review_by_category(cat: pd.DataFrame, n=10, min_reviews=300):
    d = cat[cat["reviewed_orders"] >= min_reviews].sort_values("avg_review")
    pick = pd.concat([d.head(n), d.tail(n)])
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(pick["category"], pick["avg_review"], color=[RED] * n + [TEAL] * n); ax.set_xlim(3, 4.6)
    ax.axvline(cat["avg_review"].mean(), ls="--", color=GREY)
    ax.set_title(f"Lowest and highest rated categories (>= {min_reviews} reviewed orders)"); ax.grid(axis="y", visible=False)
    save(fig, "17_review_by_category.png")


def review_by_state(ss: pd.DataFrame):
    d = ss[ss["meets_min_orders"]].sort_values("avg_review")
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(d["customer_state"], d["avg_review"], color=NAVY); ax.set_xlim(3.3, 4.4); ax.grid(axis="y", visible=False)
    ax.set_title("Average review score by customer state")
    save(fig, "18_review_by_state.png")


def payment_methods(pm: pd.DataFrame, inst: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    axes[0].bar(pm["payment_type"], pm["share_of_value"], color=PALETTE[: len(pm)]); axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    for i, v in enumerate(pm["share_of_value"]): axes[0].text(i, v, f"{v:.1%}", ha="center", va="bottom")
    axes[0].set_title("Share of payment value by method"); plt.setp(axes[0].get_xticklabels(), rotation=15)
    axes[1].bar(inst["installment_band"].astype(str), inst["share_of_card_payments"], color=NAVY); axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[1].set_title("Credit-card payments by number of instalments"); axes[1].set_xlabel("Instalments")
    save(fig, "19_payment_methods_installments.png")


def seller_concentration(sellers: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8.5, 4.5)); x = np.arange(1, len(sellers) + 1) / len(sellers)
    ax.plot(x, sellers["cumulative_revenue_share"], color=NAVY, lw=2)
    for frac in (0.01, 0.1):
        y = float(sellers["cumulative_revenue_share"].iloc[int(np.ceil(frac * len(sellers))) - 1])
        ax.scatter([frac], [y], color=RED, zorder=3); ax.text(frac + 0.02, y - 0.05, f"top {frac:.0%} of sellers = {y:.0%} of revenue", fontsize=9)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Sellers ranked by revenue"); ax.set_title("Seller revenue concentration")
    save(fig, "20_seller_concentration.png")
