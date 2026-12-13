"""Kontrak data: skema, kolom wajib, rentang nilai. Baris gagal masuk karantina."""

import pandas as pd

# nama kolom API -> (nama di pipeline, tipe, kolom wajib ada)
SCHEMA = {
    "facilityId": ("facility_id", "int", True),
    "unitId": ("unit_id", "str", True),
    "facilityName": ("facility_name", "str", True),
    "stateCode": ("state_code", "str", True),
    "date": ("op_date", "date", True),
    "hour": ("op_hour", "int", True),
    "opTime": ("op_time", "float", True),
    "grossLoad": ("gross_load", "float", True),
    "heatInput": ("heat_input", "float", True),
    "co2Mass": ("co2_mass", "float", True),
    "heatInputMeasureFlg": ("heat_input_flag", "str", False),
    "co2MassMeasureFlg": ("co2_flag", "str", False),
    "primaryFuelInfo": ("primary_fuel", "str", False),
    "unitType": ("unit_type", "str", False),
}
KEY = ["facility_id", "unit_id", "op_date", "op_hour"]
# 1 MWh = 3,412 mmBtu. Heat rate di bawah ini berarti efisiensi > 100%: mustahil.
MIN_HEAT_RATE = 3.412


def apply_schema(raw: pd.DataFrame) -> pd.DataFrame:
    """Cek kolom wajib, ganti nama, dan paksa tipe data."""
    missing = [src for src, (_, _, req) in SCHEMA.items() if req and src not in raw.columns]
    if missing:
        raise ValueError(f"Skema berubah, kolom wajib hilang: {missing}")
    out = pd.DataFrame(index=raw.index)
    for source, (name, kind, _) in SCHEMA.items():
        column = raw[source] if source in raw.columns else pd.Series(None, index=raw.index)
        if kind in ("int", "float"):
            out[name] = pd.to_numeric(column, errors="coerce").astype(float)
        elif kind == "date":
            out[name] = pd.to_datetime(column, errors="coerce").dt.normalize()
        else:
            out[name] = column.astype("string")
    return out.reset_index(drop=True)


def validate(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Kembalikan (baris valid, baris ditolak beserta alasannya)."""
    frame = apply_schema(raw)
    reason = pd.Series("", index=frame.index)

    def reject(mask, text):
        reason.loc[mask.fillna(False) & (reason == "")] = text

    reject(frame[KEY].isna().any(axis=1), "kolom kunci kosong")
    reject(~frame["op_hour"].between(0, 23), "jam di luar 0-23")
    reject(frame["op_time"].notna() & ~frame["op_time"].between(0, 1), "op_time di luar 0-1")
    for column in ("gross_load", "heat_input", "co2_mass"):
        reject(frame[column] < 0, f"{column} negatif")
    full_hour = (frame["op_time"] == 1) & (frame["gross_load"] > 0) & (frame["heat_input"] > 0)
    reject(full_hour & (frame["heat_input"] / frame["gross_load"] < MIN_HEAT_RATE),
           "heat rate mustahil")
    reject(frame.duplicated(KEY, keep="last"), "duplikat unit-tanggal-jam")

    bad = reason != ""
    rejected = frame[bad].assign(reason=reason[bad])
    valid = frame[~bad].copy()
    for column in ("facility_id", "op_hour"):
        valid[column] = valid[column].astype(int)
    return valid, rejected
