import json

import pytest
from mock_api import FACILITY, KEY, UNITS, Handler, start


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Lingkungan terisolasi: folder data sementara + API tiruan lokal."""
    server = start()
    Handler.fail_next = 0
    Handler.calls = 0
    units = tmp_path / "units.json"
    units.write_text(json.dumps([{"facility_id": FACILITY, "unit_ids": list(UNITS)}]))
    monkeypatch.setenv("PLTU_UNITS_FILE", str(units))
    monkeypatch.setenv("PLTU_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PLTU_REPORTS_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("CAMPD_BASE_URL", f"http://127.0.0.1:{server.server_address[1]}/easey")
    monkeypatch.delenv("WEBHOOK_URL", raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    yield KEY
    server.shutdown()
