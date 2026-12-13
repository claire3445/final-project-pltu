"""Ingestion dari CAM API (EPA): pagination, timeout, retry, watermark, raw Parquet."""

import calendar
import os

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from pltu import settings

HOURLY = "/emissions-mgmt/emissions/apportioned/hourly"
PER_PAGE = 500  # batas maksimum API
TIMEOUT = 30


class AuthError(RuntimeError):
    """API key salah atau tidak diizinkan. Tidak ada gunanya di-retry."""


def make_session(api_key: str, backoff: float = 2.0) -> requests.Session:
    retry = Retry(
        total=5,
        backoff_factor=backoff,  # jeda makin lama di tiap percobaan
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers["x-api-key"] = api_key  # di header supaya key tidak muncul di URL/log
    return session


def get_all_pages(session: requests.Session, path: str, params: dict) -> list[dict]:
    rows, page = [], 1
    while True:
        response = session.get(
            settings.api_base() + path,
            params={**params, "page": page, "perPage": PER_PAGE},
            timeout=TIMEOUT,
        )
        if response.status_code in (401, 403):
            raise AuthError(f"API menolak key (HTTP {response.status_code})")
        response.raise_for_status()
        body = response.json()
        batch = body["items"] if isinstance(body, dict) else body
        rows.extend(batch)
        if len(batch) < PER_PAGE:
            return rows
        page += 1


def month_range(month: str) -> tuple[str, str]:
    year, mon = map(int, month.split("-"))
    return f"{month}-01", f"{month}-{calendar.monthrange(year, mon)[1]:02d}"


def raw_path(facility_id: int, month: str):
    return settings.data_dir() / "raw" / f"facility_id={facility_id}" / f"{month}.parquet"


def write_parquet_atomic(frame: pd.DataFrame, path) -> None:
    """Tulis ke file sementara lalu rename: proses yang mati tidak meninggalkan file rusak."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    frame.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def extract_month(month: str, api_key: str, force: bool = False) -> dict:
    """Ambil satu bulan. Partisi yang sudah ada dilewati (watermark), kecuali force."""
    session = make_session(api_key)
    begin, end = month_range(month)
    result = {}
    for unit in settings.load_units():
        facility = unit["facility_id"]
        path = raw_path(facility, month)
        if path.exists() and not force:
            result[str(facility)] = "skip (sudah ada)"
            continue
        rows = get_all_pages(
            session, HOURLY, {"facilityId": facility, "beginDate": begin, "endDate": end}
        )
        if not rows:
            raise RuntimeError(f"Tidak ada data untuk facility {facility} bulan {month}")
        frame = pd.DataFrame(rows)
        frame["unitId"] = frame["unitId"].astype(str)
        frame = frame[frame["unitId"].isin(unit["unit_ids"])]
        if frame.empty:
            raise RuntimeError(f"unit_ids {unit['unit_ids']} tidak ada di facility {facility}")
        frame["extracted_at"] = pd.Timestamp.now(tz="UTC").isoformat()
        write_parquet_atomic(frame, path)
        result[str(facility)] = f"{len(frame)} baris"
    return result
