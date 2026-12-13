"""DAG: extract -> validate -> transform_load -> analyze."""

import os
from datetime import timedelta

import pendulum
from airflow.sdk import DAG, Param, get_current_context, task
from airflow.sdk.exceptions import AirflowFailException, AirflowSkipException

from pltu import alert, analyze, ingest, pipeline, warehouse

FIRST, LAST = "2025-01", "2025-12"


def target_month() -> str:
    """Parameter manual didahulukan; kalau kosong, pakai bulan dari logical_date."""
    context = get_current_context()
    month = context["params"].get("month")
    if not month:
        logical_date = context.get("logical_date")  # bisa kosong pada run manual
        if logical_date is None:
            raise AirflowFailException("Isi parameter month, contoh: 2025-03")
        month = logical_date.strftime("%Y-%m")
    if not FIRST <= month <= LAST:
        raise AirflowSkipException(f"Bulan {month} di luar jendela {FIRST}..{LAST}")
    return month


with DAG(
    dag_id="pltu_pipeline",
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    end_date=pendulum.datetime(2025, 12, 1, tz="UTC"),
    schedule="@monthly",
    catchup=True,  # default Airflow 3 adalah False
    max_active_runs=1,  # DuckDB hanya boleh satu penulis
    default_args={
        "retries": 1,
        "retry_delay": timedelta(minutes=1),
        "on_failure_callback": alert.on_failure,
    },
    params={
        "month": Param(None, type=["null", "string"], pattern=r"^2025-(0[1-9]|1[0-2])$"),
        "force": Param(False, type="boolean", description="Ambil ulang dari API"),
        "bad_key": Param(False, type="boolean", description="Demo gagal: pakai API key salah"),
    },
    tags=["final-project"],
):

    @task
    def extract() -> str:
        month = target_month()
        params = get_current_context()["params"]
        key = "KEY_SALAH_UNTUK_DEMO" if params["bad_key"] else os.environ["CAMPD_API_KEY"]
        force = params["force"] or params["bad_key"]
        try:
            print(ingest.extract_month(month, key, force=force))
        except ingest.AuthError as error:
            raise AirflowFailException(str(error)) from error  # gagal langsung, tanpa retry
        return month

    @task
    def validate(month: str) -> dict:
        return {"month": month, **pipeline.validate_month(month)}

    @task
    def transform_load(result: dict) -> str:
        run_id = get_current_context()["run_id"]
        print("baris di gudang:", pipeline.load_month(result["month"], run_id, result))
        return result["month"]

    @task(task_id="analyze")
    def analyze_task(month: str) -> None:
        con = warehouse.connect()
        months = con.execute("SELECT COUNT(DISTINCT month) FROM run_log").fetchone()[0]
        con.close()
        if months < analyze.EXPECTED_MONTHS:
            raise AirflowSkipException(f"Baru {months} dari 12 bulan")
        pipeline.rebuild_all(get_current_context()["run_id"])
        print(analyze.run())

    analyze_task(transform_load(validate(extract())))
