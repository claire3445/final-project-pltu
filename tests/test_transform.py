import pandas as pd

from pltu import transform


def frame(op_time, load, heat, flag="Measured"):
    return pd.DataFrame({
        "facility_id": [1], "unit_id": ["1"], "op_date": [pd.Timestamp("2025-01-01")],
        "op_hour": [5], "op_time": [op_time], "gross_load": [load], "heat_input": [heat],
        "co2_mass": [1.0], "heat_input_flag": [flag], "co2_flag": [None]})


CAPACITY = pd.DataFrame({"facility_id": [1], "unit_id": ["1"], "capacity_mw": [500.0]})


def features(*args):
    return transform.add_features(frame(*args), CAPACITY).iloc[0]


def test_normal_hour_gets_heat_rate():
    row = features(1.0, 400.0, 4000.0)
    assert row["operating_stage"] == "NORMAL" and row["heat_rate"] == 10.0


def test_partial_or_low_load_hour_is_transition_without_heat_rate():
    for args in [(0.5, 400.0, 2000.0), (1.0, 100.0, 1500.0)]:
        row = features(*args)
        assert row["operating_stage"] == "TRANSISI" and pd.isna(row["heat_rate"])


def test_offline_hour():
    assert features(0.0, None, None)["operating_stage"] == "OFFLINE"


def test_substitute_flag_is_marked():
    assert features(1.0, 400.0, 4000.0, "Substitute")["is_substitute"]
    assert not features(1.0, 400.0, 4000.0)["is_substitute"]
