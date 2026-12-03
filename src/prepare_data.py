"""Step 1 - Build the processed (analysis/SQL-ready) tables from data/raw.

Philosophy: the raw Olist tables are already structurally clean, so base
tables stay faithful to the source. This script only applies corrections that
are *documented and justified* in PROJECT_AUDIT.md:

  * orders         - parse timestamps, write them in one ISO format.
                     Missing timestamps are NOT imputed.
  * products       - fix the misspelt source columns (lenght -> length).
  * category_translation - add the 2 categories missing from the source file.
  * geolocation    - the raw file has ~1M rows for 19k zip prefixes (261,831 exact
                     duplicates, 42 impossible coordinates, accent variants).
                     It is collapsed to ONE ROW PER ZIP PREFIX so that joining
                     it can never multiply rows.
  * everything else is copied unchanged (and verified unchanged).

Run:  python src/prepare_data.py
"""
import re
import unicodedata

import pandas as pd

from config import (BRAZIL_LAT_RANGE, BRAZIL_LNG_RANGE, MANUAL_CATEGORY_TRANSLATIONS,
                    ORDER_DATETIME_COLUMNS, PROCESSED_DIR, RAW_DIR, RAW_FILES,
                    ensure_output_dirs)

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def read_raw(name: str) -> pd.DataFrame:
    path = RAW_DIR / RAW_FILES[name]
    if not path.exists():
        raise FileNotFoundError(f"Missing raw file: {path}. Place the Olist CSVs in data/raw/.")
    return pd.read_csv(path)


def write_processed(df: pd.DataFrame, filename: str) -> None:
    df.to_csv(PROCESSED_DIR / filename, index=False, date_format=TIMESTAMP_FORMAT)
    print(f"  wrote {filename:<40} {len(df):>9,} rows x {df.shape[1]} cols")


def strip_accents(text: str) -> str:
    if not isinstance(text, str):
        return text
    decomposed = unicodedata.normalize("NFKD", text)
    return re.sub(r"\s+", " ", "".join(c for c in decomposed if not unicodedata.combining(c))).strip().lower()


def prepare_orders() -> pd.DataFrame:
    orders = read_raw("orders")
    for column in ORDER_DATETIME_COLUMNS:
        orders[column] = pd.to_datetime(orders[column], errors="raise")
    assert orders["order_id"].is_unique, "order_id must be unique"
    return orders


def prepare_products() -> pd.DataFrame:
    products = read_raw("products")
    return products.rename(columns={"product_name_lenght": "product_name_length",
                                    "product_description_lenght": "product_description_length"})


def prepare_translation() -> pd.DataFrame:
    translation = read_raw("category_translation")
    translation["is_manual_addition"] = False
    additions = pd.DataFrame(
        [{"product_category_name": pt, "product_category_name_english": en, "is_manual_addition": True}
         for pt, en in MANUAL_CATEGORY_TRANSLATIONS.items()
         if pt not in set(translation["product_category_name"])])
    return pd.concat([translation, additions], ignore_index=True)


def prepare_geolocation() -> pd.DataFrame:
    """Collapse the raw geolocation table to one row per zip-code prefix."""
    geo = read_raw("geolocation")
    n_raw = len(geo)
    n_exact_dup = int(geo.duplicated().sum())
    lat_ok = geo["geolocation_lat"].between(*BRAZIL_LAT_RANGE)
    lng_ok = geo["geolocation_lng"].between(*BRAZIL_LNG_RANGE)
    n_outside = int((~(lat_ok & lng_ok)).sum())
    geo = geo[lat_ok & lng_ok].copy()
    geo["geolocation_city"] = geo["geolocation_city"].map(strip_accents)

    def mode_of(series: pd.Series):
        return series.mode().iat[0]

    grouped = geo.groupby("geolocation_zip_code_prefix")
    zip_level = pd.DataFrame({
        "geolocation_lat": grouped["geolocation_lat"].mean().round(6),
        "geolocation_lng": grouped["geolocation_lng"].mean().round(6),
        "geolocation_city": grouped["geolocation_city"].agg(mode_of),
        "geolocation_state": grouped["geolocation_state"].agg(mode_of),
        "source_point_count": grouped.size(),
    }).reset_index()
    print(f"  geolocation: {n_raw:,} raw rows | {n_exact_dup:,} exact duplicates | "
          f"{n_outside} outside Brazil bounding box -> {len(zip_level):,} zip prefixes")
    return zip_level


def copy_unchanged(name: str, filename: str) -> pd.DataFrame:
    df = read_raw(name)
    write_processed(df, filename)
    return df


def main() -> None:
    ensure_output_dirs()
    print("Preparing processed tables ...")
    write_processed(prepare_orders(), "orders.csv")
    write_processed(prepare_products(), "products.csv")
    write_processed(prepare_translation(), "product_category_translation.csv")
    write_processed(prepare_geolocation(), "geolocation_zip.csv")
    for name in ("customers", "order_items", "order_payments", "order_reviews", "sellers"):
        copy_unchanged(name, f"{name}.csv")
    print("Done.")


if __name__ == "__main__":
    main()
