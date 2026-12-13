import pandas as pd
import pytest
from mock_api import FACILITY, Handler

from pltu import ingest


def test_pagination_collects_all_rows(env):
    ingest.extract_month("2025-01", env)
    frame = pd.read_parquet(ingest.raw_path(FACILITY, "2025-01"))
    assert len(frame) == 2 * 31 * 24  # lebih dari 500, jadi butuh beberapa halaman
    assert Handler.calls == 3


def test_retry_after_server_error(env):
    Handler.fail_next = 1
    ingest.extract_month("2025-01", env)
    assert Handler.calls == 4  # 1 gagal + 3 halaman


def test_wrong_key_fails_without_retry(env):
    with pytest.raises(ingest.AuthError):
        ingest.extract_month("2025-01", "salah")
    assert Handler.calls == 1
    assert not ingest.raw_path(FACILITY, "2025-01").exists()


def test_watermark_skips_loaded_month(env):
    ingest.extract_month("2025-01", env)
    result = ingest.extract_month("2025-01", env)
    assert Handler.calls == 3
    assert "skip" in result[str(FACILITY)]


def test_month_range_handles_february():
    assert ingest.month_range("2025-02") == ("2025-02-01", "2025-02-28")
