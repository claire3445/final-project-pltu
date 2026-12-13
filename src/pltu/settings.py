"""Semua path dan konfigurasi dikumpulkan di sini."""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return Path(os.getenv("PLTU_DATA_DIR", ROOT / "data"))


def reports_dir() -> Path:
    return Path(os.getenv("PLTU_REPORTS_DIR", ROOT / "reports"))


def db_path() -> Path:
    return data_dir() / "pltu.duckdb"


def api_base() -> str:
    return os.getenv("CAMPD_BASE_URL", "https://api.epa.gov/easey")


def load_units() -> list[dict]:
    path = Path(os.getenv("PLTU_UNITS_FILE", ROOT / "config" / "units.json"))
    units = json.loads(path.read_text())
    if any(u["facility_id"] == 0 for u in units):
        raise ValueError(f"Isi dulu {path} dengan hasil scripts/pilih_unit.py")
    return units
