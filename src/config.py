"""Central configuration: paths and business rules shared by every script.

All paths are resolved relative to the project root, so the project runs
unchanged on Windows, macOS and Linux (no machine-specific absolute paths).
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
VALIDATION_DIR = PROJECT_ROOT / "outputs" / "validation"
POWERBI_DATA_DIR = PROJECT_ROOT / "powerbi" / "data"
POWERBI_PREVIEW_DIR = PROJECT_ROOT / "powerbi" / "previews"
SQL_DIR = PROJECT_ROOT / "sql"

RAW_FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

ORDER_DATETIME_COLUMNS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

# ---------------------------------------------------------------------------
# Business rules (documented in README / PROJECT_REPORT)
# ---------------------------------------------------------------------------
# Orders that never became a sale. Their items (if any) are excluded from
# revenue; they ARE counted in the cancellation / unavailability rates.
NON_SALE_STATUSES = ("canceled", "unavailable")

# Months with a complete order history. The dataset has 4 orders in Sep-2016,
# 324 in Oct-2016, 1 in Dec-2016, none in Nov-2016 and only 20 orders in
# Sep/Oct-2018 (extract truncated). These are NOT business declines.
FULL_MONTH_START = "2017-01"
FULL_MONTH_END = "2018-08"

# Minimum orders before a category / seller / state is ranked on an average.
MIN_ORDERS_FOR_RANKING = 100

# Categories present in products but missing from the supplied translation
# file. English names are added manually and flagged in the processed table.
MANUAL_CATEGORY_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
}

# Brazil bounding box used to flag impossible geolocation coordinates.
BRAZIL_LAT_RANGE = (-34.0, 5.5)
BRAZIL_LNG_RANGE = (-74.0, -34.0)


def ensure_output_dirs() -> None:
    for directory in (PROCESSED_DIR, FIGURES_DIR, TABLES_DIR, VALIDATION_DIR,
                      POWERBI_DATA_DIR, POWERBI_PREVIEW_DIR):
        directory.mkdir(parents=True, exist_ok=True)
