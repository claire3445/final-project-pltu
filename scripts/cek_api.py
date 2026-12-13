"""Cek asumsi pada data ASLI untuk 1 facility 1 bulan sebelum backfill.

Pakai: python scripts/cek_api.py FACILITY_ID 2025-01   (butuh CAMPD_API_KEY)
"""

import os
import sys
from pathlib import Path

import matplotlib
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pltu import ingest, quality

matplotlib.use("Agg")
import matplotlib.pyplot as plt

facility, month = int(sys.argv[1]), sys.argv[2]
year, mon = map(int, month.split("-"))
session = ingest.make_session(os.environ["CAMPD_API_KEY"])
begin, end = ingest.month_range(month)
raw = pd.DataFrame(ingest.get_all_pages(
    session, ingest.HOURLY, {"facilityId": facility, "beginDate": begin, "endDate": end}))
print("1) Jumlah baris:", len(raw))
missing = [name for name in quality.SCHEMA if name not in raw.columns]
print("2) Kolom kontrak yang tidak ada:", missing or "tidak ada, aman")
for column in ("heatInputMeasureFlg", "co2MassMeasureFlg"):
    if column in raw:
        print(f"3) Nilai {column}:", raw[column].value_counts(dropna=False).to_dict())
valid, rejected = quality.validate(raw)
print("4) Ditolak kontrak:", rejected["reason"].value_counts().to_dict() or "0")

valid = valid.assign(unit_id=valid["unit_id"].astype(str),
                     weighted=valid["gross_load"] * valid["op_time"])
ours = valid.groupby("unit_id")[["gross_load", "weighted"]].sum()
monthly = pd.DataFrame(ingest.get_all_pages(
    session, "/emissions-mgmt/emissions/apportioned/monthly",
    {"facilityId": facility, "year": year, "month": mon}))
official = monthly.assign(unitId=monthly["unitId"].astype(str)).groupby("unitId")["grossLoad"].sum()
print("5) Total beban sebulan per unit (MWh):")
print(ours.assign(resmi_campd=official).round(1).to_string())
print("   resmi mendekati 'weighted'  -> energi = gross_load x op_time")
print("   resmi mendekati 'gross_load' -> energi = gross_load saja")

p99 = valid[valid["gross_load"] > 0].groupby("unit_id")["gross_load"].quantile(0.99)
share = (valid["gross_load"] / valid["unit_id"].map(p99))[valid["op_time"] == 1]
share.plot.hist(bins=50)
plt.axvline(0.40, color="red")
plt.xlabel("beban jam penuh (fraksi P99); garis merah = ambang 40%")
out = Path("reports/histogram_beban.png")
out.parent.mkdir(exist_ok=True)
plt.savefig(out, dpi=120)
print("6) Histogram beban:", out)
