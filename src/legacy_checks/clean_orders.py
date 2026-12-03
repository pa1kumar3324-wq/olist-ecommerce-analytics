import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)

orders_df = pd.read_csv(ROOT / "data" / "raw" / "olist_orders_dataset.csv")
print(orders_df.shape)

datetime_columns=["order_purchase_timestamp","order_approved_at","order_delivered_carrier_date","order_delivered_customer_date","order_estimated_delivery_date"]

for column in datetime_columns:
    orders_df[column]=pd.to_datetime(orders_df[column])
print(orders_df[datetime_columns].dtypes)
print(orders_df.isnull().sum())
print(pd.crosstab(orders_df["order_status"],orders_df["order_approved_at"].isnull()))
print("Duplicated ID's:",orders_df["order_id"].duplicated().sum())

output_dir = ROOT / "outputs" / "validation"  # demo only: the real step is src/prepare_data.py
output_dir.mkdir(parents=True,exist_ok=True)
orders_df.to_csv(output_dir / "legacy_orders_demo.csv", index=False)