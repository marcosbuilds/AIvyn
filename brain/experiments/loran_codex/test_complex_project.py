"""Protocol and safety checks for the complex frontend comparison."""
from __future__ import annotations

from experiments.loran_codex import complex_project as study
from experiments.loran_codex.run import canonical, inventory, sha


def test_protocol_freezes_balanced_arms_and_real_checkpoint(tmp_path):
    root = tmp_path / "complex-ui-01"
    protocol = study._protocol(root)

    assert protocol["repetitions"] == 2
    assert protocol["max_parallelism"] == 1
    assert len(protocol["schedule"]) == 6
    for rep in (1, 2):
        cells = [row for row in protocol["schedule"] if row["rep"] == rep]
        assert {row["arm"] for row in cells} == set(study.ARMS)
    assert protocol["provenance"]["model_sha256"] == sha(
        (study.WORKSPACE_ROOT / study.MODEL_RELATIVE).read_bytes()
    )
    assert protocol["loran_decision"]["strategy"] == "defensive_validation"
    assert protocol["loran_decision"]["frozen_before_any_build"] is True
    assert protocol["requires_final_answer_capture"] is True
    assert protocol["source_files"] == inventory(root / "baseline" / "frontend")
    assert protocol["provenance"]["source_sha256"] == sha(
        canonical(inventory(root / "baseline"))
    )
    assert protocol["provenance"]["scoring_sha256"] == sha(
        study.SCORING_PATH.read_bytes()
    )
    assert (root / "baseline" / "COMPLEX_PROJECT_SCORING.md").is_file()
    assert len({row["prompt_sha256"] for row in protocol["phase_prompts"]}) == 3


def test_scope_check_allows_product_files_and_rejects_other_changes(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "frontend").mkdir()
    (workspace / "frontend" / "app").mkdir()
    (workspace / "frontend" / "app" / "index.html").write_text("base", encoding="utf-8")
    before = inventory(workspace)

    page = workspace / "frontend" / "app" / "index.html"
    page.write_text("updated", encoding="utf-8")
    feature = workspace / "frontend" / "app" / "solver-lab"
    feature.mkdir()
    (feature / "index.html").write_text("feature", encoding="utf-8")
    (workspace / "PRODUCT_PLAN.md").write_text("plan", encoding="utf-8")
    assert study._find_edits(before, workspace, allow_plan=True)["valid"] is True

    (workspace / "frontend" / "app.js").write_text("out of scope", encoding="utf-8")
    result = study._find_edits(before, workspace, allow_plan=True)
    assert result["valid"] is False
    assert result["forbidden_files"] == ["frontend/app.js"]


def test_usage_totals_preserve_missing_values_as_unknown():
    phases = [
        {"gateway_result": {"usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}}},
        {"gateway_result": {"usage": {"input_tokens": 20, "output_tokens": 7, "total_tokens": 27}}},
    ]
    assert study._sum_usage(phases) == {
        "input_tokens": 30,
        "cached_input_tokens": None,
        "output_tokens": 12,
        "total_tokens": 42,
    }

