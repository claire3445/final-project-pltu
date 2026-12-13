import pandas as pd
import pytest

from pltu import quality

GOOD = {"facilityId": 1, "unitId": "1", "facilityName": "A", "stateCode": "XX",
        "date": "2025-01-01", "hour": 0, "opTime": 1.0, "grossLoad": 500.0,
        "heatInput": 5000.0, "co2Mass": 500.0}


def run(*changes):
    rows = [{**GOOD, "hour": i, **change} for i, change in enumerate(changes)]
    return quality.validate(pd.DataFrame(rows))


def test_good_row_passes():
    valid, rejected = run({})
    assert len(valid) == 1 and rejected.empty


@pytest.mark.parametrize("change, reason", [
    ({"grossLoad": -1.0}, "gross_load negatif"),
    ({"opTime": 1.5}, "op_time di luar 0-1"),
    ({"hour": 24}, "jam di luar 0-23"),
    ({"date": "bukan-tanggal"}, "kolom kunci kosong"),
    ({"heatInput": 100.0}, "heat rate mustahil"),
])
def test_bad_row_is_quarantined_with_reason(change, reason):
    valid, rejected = run(change)
    assert valid.empty
    assert rejected["reason"].tolist() == [reason]


def test_duplicate_key_keeps_one():
    valid, rejected = run({"hour": 3}, {"hour": 3})
    assert len(valid) == 1 and len(rejected) == 1


def test_offline_row_with_empty_values_is_valid():
    valid, _ = run({"opTime": 0.0, "grossLoad": None, "heatInput": None, "co2Mass": None})
    assert len(valid) == 1


def test_missing_required_column_stops_pipeline():
    with pytest.raises(ValueError, match="heatInput"):
        quality.validate(pd.DataFrame([GOOD]).drop(columns="heatInput"))
