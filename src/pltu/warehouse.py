"""Star schema di DuckDB. Muat ulang satu bulan = hapus lalu isi (idempotent)."""

import duckdb
import pandas as pd

from pltu import settings

DDL = """
CREATE TABLE IF NOT EXISTS dim_unit (
    unit_key VARCHAR PRIMARY KEY, facility_id INTEGER, unit_id VARCHAR,
    facility_name VARCHAR, state_code VARCHAR, primary_fuel VARCHAR, unit_type VARCHAR);
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY, full_date DATE, year INTEGER, month INTEGER,
    day INTEGER, day_of_week INTEGER);
CREATE TABLE IF NOT EXISTS fact_unit_hour (
    unit_key VARCHAR, date_key INTEGER, op_hour INTEGER, hour_ts TIMESTAMP, month VARCHAR,
    op_time DOUBLE, gross_load DOUBLE, heat_input DOUBLE, co2_mass DOUBLE,
    load_frac DOUBLE, heat_rate DOUBLE, operating_stage VARCHAR, is_substitute BOOLEAN,
    run_id VARCHAR, loaded_at TIMESTAMP,
    PRIMARY KEY (unit_key, date_key, op_hour));
CREATE TABLE IF NOT EXISTS run_log (
    run_id VARCHAR, month VARCHAR, rows_raw INTEGER, rows_valid INTEGER,
    rows_quarantined INTEGER, loaded_at TIMESTAMP);
CREATE OR REPLACE VIEW mart_unit_daily AS
SELECT unit_key, date_key, COUNT(*) FILTER (WHERE operating_stage = 'NORMAL') AS normal_hours,
       SUM(gross_load * op_time) AS gross_mwh_approx, SUM(heat_input) AS heat_input_mmbtu,
       SUM(co2_mass) AS co2_short_tons, MEDIAN(heat_rate) AS median_heat_rate
FROM fact_unit_hour GROUP BY unit_key, date_key;
CREATE OR REPLACE VIEW watermark AS
SELECT MAX(month) AS last_loaded_month, COUNT(*) AS months_loaded FROM run_log;
"""


def connect() -> duckdb.DuckDBPyConnection:
    settings.data_dir().mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.db_path()))
    con.execute(DDL)
    return con


def load_month(features: pd.DataFrame, month: str, run_id: str, counts: dict) -> int:
    frame = features.copy()
    frame["unit_key"] = frame["facility_id"].astype(str) + "-" + frame["unit_id"].astype(str)
    frame["date_key"] = frame["op_date"].dt.strftime("%Y%m%d").astype(int)
    frame["month"] = month
    frame["run_id"] = run_id
    units = frame[["unit_key", "facility_id", "unit_id", "facility_name", "state_code",
                   "primary_fuel", "unit_type"]].drop_duplicates("unit_key")
    dates = frame[["date_key", "op_date"]].drop_duplicates("date_key")
    con = connect()
    try:
        con.register("units", units)
        con.register("dates", dates)
        con.register("facts", frame)
        con.execute("BEGIN")  # semua berhasil atau semua batal
        con.execute("INSERT OR REPLACE INTO dim_unit SELECT * FROM units")
        con.execute("""INSERT OR REPLACE INTO dim_date
            SELECT date_key, CAST(op_date AS DATE), year(op_date), month(op_date),
                   day(op_date), isodow(op_date) FROM dates""")
        con.execute("DELETE FROM fact_unit_hour WHERE month = ?", [month])
        con.execute("""INSERT INTO fact_unit_hour
            SELECT unit_key, date_key, op_hour, hour_ts, month, op_time, gross_load, heat_input,
                   co2_mass, load_frac, heat_rate, operating_stage, is_substitute, run_id,
                   now() FROM facts""")
        con.execute("DELETE FROM run_log WHERE month = ?", [month])
        con.execute("INSERT INTO run_log VALUES (?, ?, ?, ?, ?, now())",
                    [run_id, month, counts["raw"], counts["valid"], counts["quarantined"]])
        con.execute("COMMIT")
        return con.execute("SELECT COUNT(*) FROM fact_unit_hour WHERE month = ?",
                           [month]).fetchone()[0]
    finally:
        con.close()
