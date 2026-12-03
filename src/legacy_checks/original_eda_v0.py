from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)

DATA_DIR = ROOT / "data" / "processed"

files = {
    "customers": "customers.csv",
    "geolocation": "geolocation_zip.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "payments": "order_payments.csv",
    "reviews": "order_reviews.csv",
    "products": "products.csv",
    "sellers": "sellers.csv",
    "category_translation": "product_category_translation.csv"
}

data = {
    name: pd.read_csv(DATA_DIR / filename)
    for name, filename in files.items()
}

for name, df in data.items():
    print(f"{name}: {df.shape}")

orders = data["orders"]
order_items = data["order_items"]

total_revenue = order_items["price"].sum()
print("Total Revenue:", total_revenue)

total_orders = orders["order_id"].nunique()
total_items_sold = len(order_items)
average_order_value = total_revenue / total_orders

print("Total Orders:", total_orders)
print("Total Items Sold:", total_items_sold)
print("Average Order Value:", average_order_value)

monthly_sales = order_items.merge(
    orders[["order_id", "order_purchase_timestamp"]],
    on="order_id",
    how="left"
)

monthly_sales["month"] = pd.to_datetime(
    monthly_sales["order_purchase_timestamp"]
).dt.to_period("M")

monthly_revenue = monthly_sales.groupby("month")["price"].sum()

print("\nMONTHLY REVENUE:")
print(monthly_revenue)

monthly_revenue.plot(kind="line", figsize=(12, 5), marker="o")

plt.title("Olist Monthly Revenue Trend")
plt.xlabel("Month")
plt.ylabel("Revenue (R$)")
plt.xticks(rotation=45)
plt.grid(True)
plt.tight_layout()
plt.savefig(ROOT / "outputs" / "figures" / "legacy_monthly_revenue.png")

monthly_orders = orders.copy()

monthly_orders["month"] = pd.to_datetime(
    monthly_orders["order_purchase_timestamp"]
).dt.to_period("M")

monthly_order_count = monthly_orders.groupby("month")["order_id"].nunique()

print("\nMONTHLY ORDER VOLUME:")
print(monthly_order_count)