# Legacy checks (original author's scripts, preserved)

These are the data-inspection scripts written before the project was completed. They are kept for provenance, with
**only their file paths fixed** (they now resolve from the project root, so they run from any working directory).
Their findings are folded into `PROJECT_AUDIT.md`; the production logic is in `src/prepare_data.py` and `src/analysis.py`.

| Script | Purpose | Status |
|---|---|---|
| `data_inspect.py` | Preview columns/dtypes of every raw CSV | works |
| `data_quality_check.py` | Rows, missing values, duplicates, unique counts | works (prints series inside f-strings) |
| `key_integrity_check.py` | PK uniqueness (customers, orders, items) | works |
| `foreign_key_check.py` | Orphan customers / products / sellers | works - 0 orphans |
| `order_status_check.py` | Delivered orders with missing timestamps (found 8 / 2 / 14) | works |
| `clean_orders.py` | Parsed order timestamps, wrote `orders_cleaned.csv` | superseded by `prepare_data.py`; now writes a demo file instead of overwriting data |
| `original_eda_v0.py` | First EDA draft (revenue, orders, AOV, monthly) | superseded by `analysis.py` / `run_eda.py`; note it used `price.sum()` over **all** statuses and divided by all orders |
