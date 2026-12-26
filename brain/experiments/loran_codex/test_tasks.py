from pathlib import Path
import shutil

import pytest

from experiments.loran_codex.tasks import TASKS, BRAIN_ROOT, apply_reference_repair, build_snapshot, grade


@pytest.mark.parametrize("task", TASKS, ids=lambda task: task["id"])
def test_snapshot_is_actual_source_and_never_contains_hidden_grader(tmp_path: Path, task):
    snapshot = tmp_path / "snapshot"
    build_snapshot(task["id"], snapshot, BRAIN_ROOT)
    for relative in task["allowed_files"]:
        assert (snapshot / relative).read_bytes() == (BRAIN_ROOT / relative).read_bytes()
    assert sorted(path.name for path in (snapshot / "tests").iterdir()) == task["public_tests"]
    assert not (snapshot / "test_regression.py").exists()


@pytest.mark.parametrize("task", TASKS, ids=lambda task: task["id"])
def test_real_defect_is_red_and_reference_control_is_green(tmp_path: Path, task):
    if shutil.which("docker") is None:
        pytest.skip("Docker is required for independent grader qualification")
    snapshot = tmp_path / "snapshot"
    build_snapshot(task["id"], snapshot, BRAIN_ROOT)
    red = grade(task["id"], snapshot, tmp_path / "red")
    assert red["status"] == "failed", red
    assert red["original_success"] is True, red
    assert red["regression_success"] is False, red
    apply_reference_repair(task["id"], snapshot)
    green = grade(task["id"], snapshot, tmp_path / "green")
    assert green["status"] == "passed", green
    assert green["checks_passed"] == green["checks_total"]
