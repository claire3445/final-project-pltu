"""Daftar unit batu bara 2025, untuk dipilih ke config/units.json.

Pakai: python scripts/pilih_unit.py   (butuh CAMPD_API_KEY)
"""

import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pltu import ingest

session = ingest.make_session(os.environ["CAMPD_API_KEY"])
rows = ingest.get_all_pages(session, "/facilities-mgmt/facilities/attributes", {"year": 2025})
frame = pd.DataFrame(rows)
coal = frame[frame["primaryFuelInfo"].fillna("").str.contains("Coal", case=False)]
columns = ["facilityId", "facilityName", "stateCode", "unitId", "operatingStatus",
           "associatedGeneratorsAndNamePlateCapacity"]
coal = coal[[c for c in columns if c in coal.columns]]
per_facility = coal.groupby("facilityId")["unitId"].transform("count")
candidates = coal[per_facility >= 2].sort_values(["facilityId", "unitId"])
out = Path("data/sample/unit_batu_bara_2025.csv")
out.parent.mkdir(parents=True, exist_ok=True)
coal.to_csv(out, index=False)
print(candidates.head(60).to_string(index=False))
print(f"\n{len(coal)} unit batu bara. Daftar lengkap: {out}")
