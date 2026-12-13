"""Langkah pipeline sebagai fungsi biasa, supaya bisa diuji tanpa Airflow."""

import pandas as pd

from pltu import alert, ingest, quality, settings, transform, warehouse


def _partition(kind: str, month: str):
    return settings.data_dir() / kind / f"{month}.parquet"


def validate_month(month: str) -> dict:
    paths = [ingest.raw_path(u["facility_id"], month) for u in settings.load_units()]
    raw = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    valid, rejected = quality.validate(raw)
    ingest.write_parquet_atomic(valid, _partition("staging", month))
    ingest.write_parquet_atomic(rejected, _partition("quarantine", month))
    if len(rejected):
        top = rejected["reason"].value_counts().to_dict()
        alert.notify(f"{len(rejected)} baris dikarantina pada {month}: {top}")
    if valid.empty:
        raise RuntimeError(f"Semua baris bulan {month} ditolak")
    return {"raw": len(raw), "valid": len(valid), "quarantined": len(rejected)}


def load_month(month: str, run_id: str, counts: dict) -> int:
    valid = pd.read_parquet(_partition("staging", month))
    # Kapasitas dihitung dari semua bulan yang sudah lolos, agar stabil.
    history = pd.concat(
        [pd.read_parquet(p, columns=["facility_id", "unit_id", "gross_load"])
         for p in (settings.data_dir() / "staging").glob("*.parquet")],
        ignore_index=True,
    )
    features = transform.add_features(valid, transform.capacity_proxy(history))
    return warehouse.load_month(features, month, run_id, counts)


def rebuild_all(run_id: str) -> None:
    """Muat ulang semua bulan dengan kapasitas yang sama sebelum analisis."""
    con = warehouse.connect()
    log = con.execute("SELECT month, rows_raw, rows_valid, rows_quarantined FROM run_log").fetchall()
    con.close()
    for month, raw, valid, quarantined in log:
        load_month(month, run_id, {"raw": raw, "valid": valid, "quarantined": quarantined})
