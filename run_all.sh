#!/usr/bin/env bash
# Run the whole pipeline on macOS/Linux. Run from the project root.
set -euo pipefail
cd "$(dirname "$0")"
python -m pip install -r requirements.txt
python src/prepare_data.py
python src/run_eda.py
python src/build_powerbi_data.py
python src/make_dashboard_previews.py
if [ -n "${PGUSER:-}" ]; then
  python src/run_sql_pipeline.py
  python src/validate_sql_vs_python.py
else
  echo "[skip] SQL step: export PGUSER/PGPASSWORD/PGDATABASE and re-run to build PostgreSQL + validation."
fi
echo "Pipeline complete."
