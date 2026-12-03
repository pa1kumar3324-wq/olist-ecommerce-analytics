@echo off
REM Run the whole pipeline on Windows. Run from the project root.
REM Optional SQL step: set PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD first, e.g.
REM   set PGUSER=postgres & set PGPASSWORD=yourpassword & set PGDATABASE=olist
cd /d "%~dp0"
python -m pip install -r requirements.txt || goto :error
python src\prepare_data.py || goto :error
python src\run_eda.py || goto :error
python src\build_powerbi_data.py || goto :error
python src\make_dashboard_previews.py || goto :error
if defined PGUSER (
    python src\run_sql_pipeline.py || goto :error
    python src\validate_sql_vs_python.py || goto :error
) else (
    echo.
    echo [skip] SQL step: set PGUSER/PGPASSWORD/PGDATABASE and re-run to build PostgreSQL + validation.
)
echo Pipeline complete.
exit /b 0
:error
echo Pipeline failed.
exit /b 1
