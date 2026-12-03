from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)

df = pd.read_csv(ROOT / "data" / "raw" / "olist_orders_dataset.csv")
df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
order_status=df["order_status"]
print("\n",order_status.value_counts())

print("Null values:",df['order_delivered_customer_date'].isnull().sum())
df["delivery_date_missing"] = df["order_delivered_customer_date"].isnull()
delivery_date_missing=df["delivery_date_missing"]
print(pd.crosstab(order_status,delivery_date_missing))

delivered_missing = df[
    (df["order_status"] == "delivered") &
    (df["order_delivered_customer_date"].isnull())
]

print(delivered_missing)
print("Total suspicious records:", len(delivered_missing))

print(delivered_missing[[
    "order_id",
    "order_status",
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date"
]].to_string(index=False))

print(
    "Missing carrier dates:",
    delivered_missing["order_delivered_carrier_date"].isnull().sum()
)

df["carrier_date_missing"] = df["order_delivered_carrier_date"].isnull()

print(pd.crosstab(order_status, df["carrier_date_missing"]))

delivered_missing_carrier = df[
    (df["order_status"] == "delivered") &
    (df["order_delivered_carrier_date"].isnull())
]

print(delivered_missing_carrier.to_string(index=False))

df["approval_date_missing"] = df["order_approved_at"].isnull()

print(pd.crosstab(order_status, df["approval_date_missing"]))

delivered_missing_approval = df[
    (df["order_status"] == "delivered") &
    (df["order_approved_at"].isnull())
]

print(delivered_missing_approval.to_string(index=False))

print(delivered_missing_approval["order_purchase_timestamp"].value_counts())

df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
print(delivered_missing_approval["order_purchase_timestamp"].dt.to_period("M").value_counts().sort_index())
print(delivered_missing_approval["order_purchase_timestamp"].dt.date.value_counts().sort_index())
feb_18_orders = df[
    df["order_purchase_timestamp"].dt.date == pd.Timestamp("2017-02-18").date()
]
print("Total orders on Feb 18:", len(feb_18_orders))
print("Missing approvals:", feb_18_orders["order_approved_at"].isnull().sum())
print(feb_18_orders["order_status"].value_counts())