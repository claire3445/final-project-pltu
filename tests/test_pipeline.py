"""Integrasi: ingest -> validasi -> gudang -> analisis, memakai API tiruan."""

from pltu import analyze, ingest, pipeline, warehouse


def run_month(month, key, run_id="test"):
    ingest.extract_month(month, key)
    counts = pipeline.validate_month(month)
    return counts, pipeline.load_month(month, run_id, counts)


def query(sql):
    con = warehouse.connect()
    try:
        return con.execute(sql).fetchone()
    finally:
        con.close()


def test_rerun_is_idempotent(env):
    _, first = run_month("2025-01", env)
    _, second = run_month("2025-01", env)
    assert first == second == 1488
    assert query("SELECT COUNT(*) FROM fact_unit_hour")[0] == 1488
    assert query("SELECT COUNT(*) FROM dim_unit")[0] == 2
    assert query("SELECT months_loaded FROM watermark")[0] == 1


def test_dirty_rows_are_quarantined(env):
    counts, loaded = run_month("2025-03", env)
    assert counts["quarantined"] == 2
    assert loaded == counts["valid"]


def test_analysis_waits_for_full_year_then_reports(env):
    run_month("2025-01", env)
    assert analyze.run() is None
    for month in range(2, 13):
        run_month(f"2025-{month:02d}", env)
    pipeline.rebuild_all("final")
    summary = analyze.run()
    assert set(summary) == {"1-1", "1-2"}
    for metrics in summary.values():
        assert metrics["mae_model"] < metrics["mae_baseline"]
        assert metrics["anomaly_hours"] > 0
    assert query("SELECT COUNT(*) FROM fact_anomaly")[0] > 0
