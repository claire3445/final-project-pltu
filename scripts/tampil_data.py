"""Tampilkan isi tiap lapisan data untuk demo: raw, validasi, transform, analitik."""

import os
import sys
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(os.environ.get("PLTU_DATA_DIR", "data"))
BULAN = "2025-03"
pd.set_option("display.width", 160)


def judul(teks: str) -> None:
    print(f"\n=== {teks} ===")


def tanya(con, sql: str) -> None:
    print(con.execute(sql).df().to_string(index=False))


def raw() -> None:
    berkas = sorted(DATA.glob(f"raw/facility_id=*/{BULAN}.parquet"))
    for path in berkas:
        frame = pd.read_parquet(path)
        judul(f"DATA MENTAH {path.parent.name}: {len(frame):,} baris, {frame.shape[1]} kolom")
        kolom = ["facilityName", "unitId", "date", "hour", "opTime", "grossLoad", "heatInput"]
        print(frame[kolom].head(5).to_string(index=False))


def validasi(con) -> None:
    judul("HASIL VALIDASI PER BULAN (run_log)")
    tanya(con, "select month, rows_raw, rows_valid, rows_quarantined from run_log order by month")
    judul("TOTAL")
    tanya(con, """select sum(rows_raw)::bigint as raw, sum(rows_valid)::bigint as lolos,
                  sum(rows_quarantined)::bigint as karantina from run_log""")


def transform(con) -> None:
    judul("JAM PER TAHAP OPERASI")
    tanya(con, """select operating_stage, count(*) as jam from fact_unit_hour
                  group by operating_stage order by jam desc""")
    judul(f"CONTOH BARIS HASIL TRANSFORMASI ({BULAN}, dua per tahap)")
    tanya(con, f"""
        select unit_key, hour_ts, gross_load, heat_input,
               round(load_frac, 3) as load_frac, round(heat_rate, 2) as heat_rate,
               operating_stage
        from fact_unit_hour where month = '{BULAN}'
        qualify row_number() over (partition by operating_stage order by unit_key, hour_ts) <= 2
        order by operating_stage, unit_key, hour_ts""")


def analitik(con) -> None:
    judul("TABEL ANALITIK (star schema)")
    for tabel in ["dim_unit", "dim_date", "fact_unit_hour", "fact_anomaly",
                  "mart_unit_daily", "run_log"]:
        jumlah = con.execute(f"select count(*) from {tabel}").fetchone()[0]
        print(f"{tabel:<16} {jumlah:>8,} baris")
    judul("DIMENSI UNIT")
    tanya(con, "select unit_key, facility_name, state_code from dim_unit order by unit_key")
    judul("ANOMALI PER UNIT")
    tanya(con, """select unit_key, count(*) as jam_anomali from fact_anomaly
                  group by unit_key order by jam_anomali desc""")
    judul("LIMA RESIDUAL TERTINGGI")
    tanya(con, """select unit_key, hour_ts, round(heat_rate, 2) as heat_rate,
                  round(expected_heat_rate, 2) as ekspektasi, is_substitute
                  from fact_anomaly order by residual desc limit 5""")


if __name__ == "__main__":
    menu = {"validasi": validasi, "transform": transform, "analitik": analitik}
    pilihan = sys.argv[1] if len(sys.argv) > 1 else ""
    if pilihan == "raw":
        raw()
    elif pilihan in menu:
        koneksi = duckdb.connect(str(DATA / "pltu.duckdb"), read_only=True)
        menu[pilihan](koneksi)
        koneksi.close()
    else:
        sys.exit("Pakai: tampil_data.py raw | validasi | transform | analitik")
