from itertools import pairwise
from pathlib import Path

import pytest

pytest.importorskip("airflow")
from airflow.dag_processing.dagbag import DagBag

DAGS = Path(__file__).resolve().parents[1] / "dags"


@pytest.fixture(scope="module")
def dag():
    bag = DagBag(dag_folder=str(DAGS))
    assert bag.import_errors == {}
    return bag.dags["pltu_pipeline"]


def test_task_order(dag):
    chain = ["extract", "validate", "transform_load", "analyze"]
    assert sorted(dag.task_ids) == sorted(chain)
    for before, after in pairwise(chain):
        assert after in dag.get_task(before).downstream_task_ids


def test_safety_settings(dag):
    assert dag.max_active_runs == 1
    assert dag.catchup is True
    assert dag.get_task("extract").on_failure_callback


def test_schedule_covers_only_2025(dag):
    assert (dag.start_date.year, dag.start_date.month) == (2025, 1)
    assert (dag.end_date.year, dag.end_date.month) == (2025, 12)
