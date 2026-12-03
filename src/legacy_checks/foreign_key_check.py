from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]  # project root (was a fragile relative path)

file1=ROOT / "data" / "raw" / "olist_customers_dataset.csv"
file2=ROOT / "data" / "raw" / "olist_orders_dataset.csv"

customer_df=pd.read_csv(file1)
orders_df=pd.read_csv(file2)
products_df=pd.read_csv(ROOT / "data" / "raw" / "olist_products_dataset.csv")
order_item_df=pd.read_csv(ROOT / "data" / "raw" / "olist_order_items_dataset.csv")
sellers_df=pd.read_csv(ROOT / "data" / "raw" / "olist_sellers_dataset.csv")

customer_ids=customer_df["customer_id"]
orders_customer_ids=orders_df["customer_id"]
product_id=products_df["product_id"]
order_item_product_id=order_item_df["product_id"]
sellers_id=sellers_df["seller_id"]
itemSeller_id=order_item_df["seller_id"]

invalid_customers=~(orders_customer_ids.isin(customer_ids))
invalid_products=~(order_item_product_id.isin(product_id))
invalid_sellers=~(itemSeller_id.isin(sellers_id))

print(f"invalid customers count:{invalid_customers.sum()}")
print(f"invalid product count:{invalid_products.sum()}")
print(f"invalid sellers count:{invalid_sellers.sum()}")
