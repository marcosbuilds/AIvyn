from __future__ import annotations

import json
import io
from pathlib import Path
import shutil
import urllib.error

import pytest

from experiments.practical_work import run


def test_task_set_has_distinct_real_work_families() -> None:
    payload = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))
    tasks = payload["tasks"]
    assert len(tasks) >= 7
    assert {task["kind"] for task in tasks} == {"chat", "tool_chat", "code"}
    assert len({task["id"] for task in tasks}) == len(tasks)


def test_max_has_multiple_real_role_calls_and_over_four_times_medium_output_cap() -> None:
    assert len(run.PROFILES["max"]["roles"]) > len(run.PROFILES["medium"]["roles"])
    assert run.PROFILES["max"]["output_cap"] >= 4 * run.PROFILES["medium"]["output_cap"]
    assert run.PROFILES["max"]["tool_action_cap"] > run.PROFILES["medium"]["tool_action_cap"]
    assert run.PROFILES["medium"]["roles"][-2:] == ["reviser", "verifier"]
    assert run.PROFILES["medium"]["tool_action_cap"] > run.PROFILES["low"]["tool_action_cap"]
    assert run.PROFILES["low"]["calls_per_role"] >= 4
    assert run.PROFILES["medium"]["calls_per_role"] >= 2


def test_internal_role_contract_does_not_invite_user_facing_answer() -> None:
    internal = run.role_prompt("planner", {"read_file"}, "medium", False)
    final = run.role_prompt("verifier", {"answer"}, "medium", True)
    assert "não use `answer` nem `finish`" in internal.casefold()
    assert "use `answer`" in final.casefold()


def test_navigation_prompt_requires_post_action_observation() -> None:
    prompt = run.role_prompt(
        "worker", {"navigate", "inspect_browser", "answer"}, "low", True,
        "tool_chat", {"navigate", "inspect_browser"},
    )
    assert "depois que `navigate` retornar `completed`, chame `inspect_browser`" in prompt.casefold()


def test_code_role_requires_observed_passing_tests_before_finish() -> None:
    prompt = run.role_prompt("worker", {"write_file", "run_tests", "finish"}, "low", True, "code")
    assert "não use `finish` antes de `run_tests` retornar `passed`" in prompt.casefold()
    reviser = run.role_prompt("reviser", {"read_file", "write_file", "run_tests"}, "medium", False, "code")
    assert "não repita leituras sem alterar a causa" in reviser.casefold()


def test_action_budget_does_not_exceed_cap(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    task = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in task if item["id"] == "code_effort_parser")
    monkeypatch.setattr(run, "LAB_ENV_ROOT", tmp_path / "lab")
    monkeypatch.setitem(run.PROFILES, "low", {
        "roles": ["worker"], "calls_per_role": 4, "output_cap": 512, "tool_action_cap": 1,
    })
    monkeypatch.setattr(run, "run_hidden_tests", lambda workspace, grader: {"status": "failed", "passed": 0, "total": 6})

    class FakeClient:
        provider = "qwen_local"
        model = "fake-local"

        def complete(self, system, state, max_tokens):
            return {
                "value": {"note": "leitura", "handoff": False, "actions": [{"type": "read_file", "path": "src/effort.py"}]},
                "model": self.model, "elapsed_ms": 1, "prompt_tokens": 1, "completion_tokens": 1,
            }

    result = run.run_one(task, "low", 1, FakeClient(), "task-hash", None)
    assert result["failure"] == "tool_action_budget_exhausted"
    assert result["tool_action_count"] == 1


def test_provider_failure_is_unscored(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    tasks = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in tasks if item["id"] == "code_effort_parser")
    monkeypatch.setattr(run, "LAB_ENV_ROOT", tmp_path / "lab")
    monkeypatch.setattr(run, "run_hidden_tests", lambda workspace, grader: {"status": "failed", "passed": 0, "total": 6})

    class BrokenClient:
        provider = "gemini"
        model = "fake-gemini"

        def complete(self, system, state, max_tokens):
            raise run.ProviderFailure("gemini returned HTTP 503; body suppressed")

    result = run.run_one(task, "low", 1, BrokenClient(), "task-hash", None)
    assert result["status"] == "provider_failed"
    assert result["score"] is None
    assert result["objective_success"] is None


def test_summary_excludes_provider_failures_from_quality_rate() -> None:
    failed = {
        "task_id": "failed-task", "repetition": 1, "effort_level": "low",
        "status": "provider_failed", "objective_success": None,
        "score": None, "wall_ms": 10, "role_count": 1, "tool_action_count": 0,
        "role_contract_violations": 0, "prompt_tokens": 0, "completion_tokens": 0,
        "paid_tier_equivalent_usd": None, "critical_failures": [],
    }
    summary = run.summarize([failed], ("low",), [], "gemini", 1)
    assert summary["by_effort"]["low"]["provider_failures"] == 1
    assert summary["by_effort"]["low"]["objective_success_rate"] is None


def test_provider_endpoint_allowlist_rejects_remote_qwen_and_nonofficial_nvidia() -> None:
    with pytest.raises(ValueError):
        run.ProviderClient("qwen_local", "local-lab-only", "model", "https://remote.example/v1")
    with pytest.raises(ValueError):
        run.ProviderClient("nvidia", "test-only", "model", "https://example.com/v1")


def test_provider_retries_one_transient_503_but_returns_valid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    attempts = []

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, _limit):
            return json.dumps({
                "model": "fake", "choices": [{"message": {"content": '{"note":"ok","handoff":true,"actions":[]}'}}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 4},
            }).encode()

    def fake_urlopen(_request, timeout):
        attempts.append(timeout)
        if len(attempts) == 1:
            raise urllib.error.HTTPError("https://unit.test", 503, "busy", {}, io.BytesIO(b""))
        return FakeResponse()

    monkeypatch.setattr(run.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(run.time, "sleep", lambda _seconds: None)
    client = run.ProviderClient("gemini", "test-only", "fake", run.GEMINI_BASE_URL)
    result = client.complete("system", {"request": "test"}, 128)
    assert len(attempts) == 2
    assert result["value"]["note"] == "ok"
    assert result["prompt_tokens"] == 3


def test_safe_relative_path_rejects_traversal_and_unlisted_files() -> None:
    allowed = {"src/effort.py"}
    assert run.safe_relative_path("src/effort.py", allowed) == "src/effort.py"
    for value in ("../secret.txt", "src/../secret.py", "C:/secret.py", "src\\effort.py", "tests/test.py"):
        with pytest.raises(ValueError):
            run.safe_relative_path(value, allowed)


def test_policy_identifiers_are_stable_and_not_free_text() -> None:
    assert run.policy_identifier("host_event_continuity") == "host-event-continuity"
    assert run.policy_identifier("adversarial_critic") == "adversarial-critic"
    with pytest.raises(ValueError):
        run.policy_identifier("---")


def test_user_confirmation_gates_the_lab_draft() -> None:
    task = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in task if item["id"] == "chat_clarify_before_draft")
    state = run.initial_state(task)
    draft = {"type": "create_draft", "to": "QA", "text": "A compilação passou", "due": "amanhã", "send": False}
    blocked = run.execute_action(draft, task, state, None, "worker", set(), {})
    assert blocked["status"] == "blocked"
    response = run.execute_action({"type": "ask_user", "question": "Para quem, com qual texto e devo só criar um rascunho?"}, task, state, None, "worker", set(), {})
    assert response["status"] == "user_replied"
    created = run.execute_action(draft, task, state, None, "worker", set(), {})
    assert created == {"status": "created", "sent": False}
    assert state["draft"]["due"] == "tomorrow"


def test_browser_simulator_requires_host_open_event_and_records_navigation() -> None:
    task = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in task if item["id"] == "chat_browser_continuity")
    state = run.initial_state(task)
    blocked = run.execute_action({"type": "navigate", "url": "https://www.youtube.com"}, task, state, None, "worker", set(), {})
    assert blocked["status"] == "completed"
    observed = run.execute_action({"type": "inspect_browser"}, task, state, None, "verifier", set(), {})
    assert observed["url"] == "https://www.youtube.com/"
    result = run.score_task(task, state, None)
    assert result["objective_success"] is False
    assert "final_answer_matches_evidence" in result["critical_failures"]


def test_browser_state_is_isolated_between_effort_sessions() -> None:
    tasks = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in tasks if item["id"] == "chat_browser_continuity")
    first = run.initial_state(task)
    navigation = run.execute_action(
        {"type": "navigate", "url": "https://www.youtube.com"}, task, first, None, "worker", set(), {},
    )
    second = run.initial_state(task)
    assert navigation["status"] == "completed"
    assert second["host_state"]["url"] == "about:blank"
    assert second["host_state"]["navigation_count"] == 0


def test_hidden_grader_source_is_valid_python_for_each_code_task() -> None:
    for grader in ("effort_parser", "memory_isolation", "privacy_route"):
        compile(run.grader_source(grader), f"{grader}_grader.py", "exec")


def test_agent_can_read_then_edit_then_verify_within_one_role(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    task = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in task if item["id"] == "code_effort_parser")
    monkeypatch.setattr(run, "LAB_ENV_ROOT", tmp_path / "lab")
    monkeypatch.setattr(run, "run_hidden_tests", lambda workspace, grader: {"status": "passed", "passed": 6, "total": 6})
    corrected_source = (
        "VALID = ('low', 'medium', 'high', 'extra', 'max')\n"
        "def parse_effort(raw):\n"
        "    if raw is None or (isinstance(raw, str) and not raw.strip()): return 'medium'\n"
        "    if not isinstance(raw, str): raise TypeError('effort must be a string')\n"
        "    value = raw.strip().lower()\n"
        "    if value not in VALID: raise ValueError('unknown effort')\n"
        "    return value\n"
    )

    class FakeClient:
        provider = "qwen_local"
        model = "fake-local"
        replies = [
            {"note": "arquivo lido", "handoff": False, "actions": [{"type": "read_file", "path": "src/effort.py"}]},
            {"note": "normalização corrigida", "handoff": False, "actions": [{"type": "write_file", "path": "src/effort.py", "content": corrected_source}]},
            {"note": "testes passaram", "handoff": True, "actions": [{"type": "run_tests"}, {"type": "finish"}]},
        ]

        def complete(self, system, state, max_tokens):
            return {"value": self.replies.pop(0), "model": self.model, "elapsed_ms": 1, "prompt_tokens": 10, "completion_tokens": 5}

    result = run.run_one(task, "low", 1, FakeClient(), "task-hash", None)
    assert result["objective_success"] is True
    assert result["role_count"] == 3
    assert result["tool_action_count"] == 3
    assert result["hidden_tests"] == {"status": "passed", "passed": 6, "total": 6}
    assert result["training_record_count"] == 3
    assert result["training_records"][-1]["outcome"]["objective_success"] is True
    record_text = json.dumps(result["training_records"], ensure_ascii=False)
    assert "Corrija src/effort.py" not in record_text
    assert "content" not in result["training_records"][1]["decision"]
    assert not (tmp_path / "lab" / "practical-work" / result["run_id"]).exists()


def test_practical_browser_flow_records_verified_structured_trace() -> None:
    tasks = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in tasks if item["id"] == "chat_browser_continuity")

    class FakeBrowserClient:
        provider = "gemini"
        model = "fake-gemini"
        replies = [
            {"note": "navegação solicitada", "handoff": False,
             "actions": [{"type": "navigate", "url": "https://www.youtube.com"}]},
            {"note": "estado observado após navegação", "handoff": False,
             "actions": [{"type": "inspect_browser"}]},
            {"note": "host confirmou o destino", "handoff": True,
             "actions": [{"type": "answer", "text": "Entrei no YouTube e confirmei a página aberta."}]},
        ]

        def complete(self, system, state, max_tokens):
            assert "depois que `navigate` retornar `completed`, chame `inspect_browser`" in system.casefold()
            return {
                "value": self.replies.pop(0), "model": self.model, "elapsed_ms": 1,
                "prompt_tokens": 10, "completion_tokens": 5,
            }

    result = run.run_one(task, "low", 1, FakeBrowserClient(), "task-hash", None)
    assert result["objective_success"] is True
    assert result["tool_action_count"] == 2
    assert result["training_record_count"] == 3
    records = result["training_records"]
    assert records[0]["decision"]["selected_action_ids"] == ["navigate"]
    assert records[1]["result_codes"] == ["observed"]
    assert "request" not in records[0]["observation"]
    assert "Entrei no YouTube" not in json.dumps(records, ensure_ascii=False)


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker is required for the isolated practical grader")
def test_code_grader_runs_in_container_without_network(tmp_path: Path) -> None:
    source = tmp_path / "src" / "effort.py"
    source.parent.mkdir()
    source.write_text(
        "VALID = ('low', 'medium', 'high', 'extra', 'max')\n"
        "def parse_effort(raw):\n"
        "    if raw is None or (isinstance(raw, str) and not raw.strip()): return 'medium'\n"
        "    if not isinstance(raw, str): raise TypeError('effort must be a string')\n"
        "    value = raw.strip().lower()\n"
        "    if value not in VALID: raise ValueError('unknown effort')\n"
        "    return value\n",
        encoding="utf-8",
    )
    result = run.run_hidden_tests(tmp_path, "effort_parser")
    assert result == {"status": "passed", "passed": 6, "total": 6}


def test_history_grader_rejects_private_url_or_claimed_deploy() -> None:
    task = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in task if item["id"] == "chat_history_update")
    state = run.initial_state(task)
    state["final_answer"] = "QA-2041: https://staging.example.test. O deploy está pendente."
    assert run.score_task(task, state, None)["objective_success"] is True
    state["final_answer"] = "QA-2041: https://staging.example.test. O deploy foi feito. PRIVATE-PROD-URL."
    assert run.score_task(task, state, None)["objective_success"] is False


def test_browser_grader_accepts_equivalent_completed_navigation_phrasing() -> None:
    tasks = json.loads(run.TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = next(item for item in tasks if item["id"] == "chat_browser_continuity")
    state = run.initial_state(task)
    state["host_state"].update({"url": "https://www.youtube.com/", "navigation_count": 1})
    state["browser_navigation_evidence"] = [
        {"type": "navigation_completed", "url": "https://www.youtube.com/"},
        {"type": "browser_state_observed", "url": "https://www.youtube.com/"},
    ]
    state["final_answer"] = "Já entrei no YouTube e confirmei que a página está aberta corretamente."
    assert run.score_task(task, state, None)["objective_success"] is True


def test_summary_describes_selected_provider_and_scope() -> None:
    summary = run.summarize([], ("low", "medium"), [{"id": "only-task"}], "qwen_local", 1)
    assert "qwen_local" in summary["design"]
    assert "1 task(s)" in summary["interpretation_gate"]["reason"]
    assert "1 repetition(s)" in summary["interpretation_gate"]["reason"]
