"""Cek cepat isi gudang data, dipakai sebelum dan sesudah demo gagal-pulih."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

DATA = Path(os.environ.get("PLTU_DATA_DIR", "data"))
WIB = timezone(timedelta(hours=7))

con = duckdb.connect(str(DATA / "pltu.duckdb"), read_only=True)
total, maret, duplikat = con.execute(
    """
    select count(*),
           count(*) filter (where month = '2025-03'),
           count(*) - count(distinct (unit_key, hour_ts))
    from fact_unit_hour
    """
).fetchone()
con.close()

print(f"Total baris fact_unit_hour : {total:,}")
print(f"Baris bulan 2025-03        : {maret:,}")
print(f"Baris duplikat             : {duplikat}")
for berkas in sorted(DATA.glob("raw/facility_id=*/2025-03.parquet")):
    diubah = datetime.fromtimestamp(berkas.stat().st_mtime, WIB)
    print(f"Raw {berkas.parent.name} terakhir ditulis: {diubah:%d-%m-%Y %H:%M:%S} WIB")
