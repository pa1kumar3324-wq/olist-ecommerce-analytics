"""Step 3 - Build the PostgreSQL analytical layer and run every SQL query.

  1. executes sql/01_schema.sql
  2. loads data using the \\copy lines in sql/02_load_data.sql (via COPY ... FROM STDIN,
     so the psql client is NOT required)
  3. executes sql/04_views.sql
  4. executes sql/03_data_validation.sql -> outputs/validation/sql_data_validation.csv
  5. executes every query in sql/05_*.sql ... sql/11_*.sql (blocks marked `-- @query ID: title`)
     -> outputs/sql_results/<ID>.csv

Connection settings come from the standard PG* environment variables
(PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD); nothing is hard-coded.
Windows PowerShell example:
    $env:PGHOST="localhost"; $env:PGDATABASE="olist"; $env:PGUSER="postgres"; $env:PGPASSWORD="..."
    python src/run_sql_pipeline.py
"""
import os
import re
import sys

import pandas as pd
import psycopg2

from config import PROJECT_ROOT, SQL_DIR, VALIDATION_DIR, ensure_output_dirs

SQL_RESULTS_DIR = PROJECT_ROOT / "outputs" / "sql_results"
COPY_PATTERN = re.compile(r"^\\copy\s+(\S+)\s*(\([^)]*\))?\s+FROM\s+'([^']+)'\s+WITH\s*\((.*)\)\s*$", re.IGNORECASE)
QUERY_PATTERN = re.compile(r"^--\s*@query\s+(\S+)\s*:\s*(.*)$", re.MULTILINE)


def connect():
    return psycopg2.connect(host=os.getenv("PGHOST", "localhost"), port=os.getenv("PGPORT", "5432"),
                            dbname=os.getenv("PGDATABASE", "olist"), user=os.getenv("PGUSER", "postgres"),
                            password=os.getenv("PGPASSWORD", ""))


def run_script(cur, path) -> None:
    cur.execute(path.read_text(encoding="utf-8"))
    print(f"  executed {path.name}")


def load_data(cur, path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        match = COPY_PATTERN.match(line.strip())
        if not match:
            continue
        table, columns, csv_path, options = match.groups()
        sql = f"COPY {table} {columns or ''} FROM STDIN WITH ({options})"
        with open(PROJECT_ROOT / csv_path, "r", encoding="utf-8", newline="") as handle:
            cur.copy_expert(sql, handle)
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"  loaded {table:<36} {cur.fetchone()[0]:>9,} rows")


def split_queries(path):
    text = path.read_text(encoding="utf-8")
    matches = list(QUERY_PATTERN.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield m.group(1), m.group(2).strip(), text[m.end():end].strip()


def run_query_to_csv(cur, query_id: str, sql: str) -> pd.DataFrame:
    cur.execute(sql)
    df = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])
    df.to_csv(SQL_RESULTS_DIR / f"{query_id}.csv", index=False)
    return df


def main() -> int:
    ensure_output_dirs(); SQL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    conn = connect(); conn.autocommit = True
    cur = conn.cursor()
    print("Building schema and loading data ...")
    run_script(cur, SQL_DIR / "01_schema.sql")
    load_data(cur, SQL_DIR / "02_load_data.sql")
    cur.execute("ANALYZE")
    print("Creating views ...")
    run_script(cur, SQL_DIR / "04_views.sql")
    print("Running data validation ...")
    for qid, title, sql in split_queries(SQL_DIR / "03_data_validation.sql"):
        df = run_query_to_csv(cur, qid, sql)
        df.to_csv(VALIDATION_DIR / "sql_data_validation.csv", index=False)
        print(f"  {qid}: {title} ({len(df)} checks; {(df['status'] == 'FAIL').sum()} FAIL)")
    print("Running business queries ...")
    failures = 0
    for path in sorted(SQL_DIR.glob("[0-9][0-9]_*.sql")):
        if int(path.name[:2]) < 5:
            continue
        for qid, title, sql in split_queries(path):
            try:
                df = run_query_to_csv(cur, qid, sql)
                print(f"  {qid:<8} {len(df):>6} rows  {title}")
            except Exception as exc:  # report and continue so one bad query is visible, not fatal
                failures += 1
                print(f"  {qid:<8} FAILED: {exc}")
    cur.close(); conn.close()
    print(f"Done. {failures} query failure(s). Results in {SQL_RESULTS_DIR}")
    return failures


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
