import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)
DATA_DIR=ROOT / "data" / "raw"
for file in sorted(DATA_DIR.glob("*.csv")):
    print("\n"+"*"*100)
    print(f"File Name:{file.name}")
    df=pd.read_csv(file)
    if file.name in ("olist_customers_dataset.csv","olist_orders_dataset.csv","olist_order_items_dataset.csv"):
        if file.name == "olist_customers_dataset.csv":
            print(f"Customer ID Unique:{df['customer_id'].is_unique}")
            print(f"Customer unique ID Duplicate Sum:{df['customer_unique_id'].duplicated().sum()}")
        elif file.name == "olist_orders_dataset.csv":
            print(f"Order ID Unique:{df['order_id'].is_unique}")
        else:
            print(f"order Unique ID Duplicates:{df.duplicated(subset=['order_id', 'order_item_id']).sum()}")        