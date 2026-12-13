"""Transformasi: tahap operasi, heat rate, penanda data substitusi."""

import numpy as np
import pandas as pd

LOAD_THRESHOLD = 0.40  # ASUMSI: cek dengan histogram beban lalu sesuaikan
UNIT = ["facility_id", "unit_id"]


def capacity_proxy(frame: pd.DataFrame) -> pd.DataFrame:
    """P99 beban per unit sebagai pengganti kapasitas terpasang."""
    loaded = frame[frame["gross_load"] > 0]
    return loaded.groupby(UNIT)["gross_load"].quantile(0.99).rename("capacity_mw").reset_index()


def add_features(frame: pd.DataFrame, capacity: pd.DataFrame) -> pd.DataFrame:
    out = frame.merge(capacity, on=UNIT, how="left")  # join atribut unit
    # Kosong saat unit mati adalah informasi ("tidak beroperasi"), bukan data hilang.
    for column in ("op_time", "gross_load", "heat_input", "co2_mass"):
        out[column] = pd.to_numeric(out[column]).astype(float).fillna(0.0)
    out["load_frac"] = out["gross_load"] / out["capacity_mw"]
    offline = out["op_time"] == 0
    normal = (out["op_time"] == 1) & (out["load_frac"] >= LOAD_THRESHOLD) & (out["heat_input"] > 0)
    out["operating_stage"] = np.select([offline, normal], ["OFFLINE", "NORMAL"], "TRANSISI")
    # Heat rate hanya untuk jam penuh, jadi MW x 1 jam = MWh.
    out["heat_rate"] = (out["heat_input"] / out["gross_load"]).where(normal)
    flags = out["heat_input_flag"].fillna("") + " " + out["co2_flag"].fillna("")
    out["is_substitute"] = flags.str.contains("Substitute", case=False)
    out["hour_ts"] = out["op_date"] + pd.to_timedelta(out["op_hour"], unit="h")
    return out
