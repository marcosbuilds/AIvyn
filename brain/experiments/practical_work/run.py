"""Run isolated, outcome-graded Brain practical-work experiments."""
from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path, PurePosixPath
import random
import re
import shutil
import subprocess
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from typing import Any


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
TASKS_PATH = Path(__file__).with_name("tasks.json")
LAB_ENV_ROOT = WORKSPACE_ROOT / "local" / "runtime" / "brain-loran"
DEFAULT_ENV = LAB_ENV_ROOT / "gemini-lab-secondary.env"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
INPUT_USD_PER_MILLION = 0.30
OUTPUT_USD_PER_MILLION = 2.50
DOCKER_IMAGE = "python:3.11-slim"
MIN_PROVIDER_REQUEST_INTERVAL_SECONDS = {"gemini": 2.0, "nvidia": 2.0, "qwen_local": 0.0}
TRANSIENT_HTTP_RETRY_STATUSES = {500, 502, 503, 504}


PROFILES: dict[str, dict[str, Any]] = {
    "low": {
        "roles": ["worker"],
        "calls_per_role": 4,
        "output_cap": 1024,
        "tool_action_cap": 4,
    },
    "medium": {
        "roles": ["planner", "worker", "verifier", "reviser", "verifier"],
        "calls_per_role": 2,
        "output_cap": 2048,
        "tool_action_cap": 12,
    },
    "high": {
        "roles": ["planner", "worker", "critic", "reviser", "verifier"],
        "calls_per_role": 3,
        "output_cap": 4096,
        "tool_action_cap": 16,
    },
    "extra": {
        "roles": ["planner", "domain_specialist", "worker", "critic", "reviser", "verifier"],
        "calls_per_role": 3,
        "output_cap": 6144,
        "tool_action_cap": 24,
    },
    "max": {
        "roles": ["coordinator", "planner", "domain_specialist", "implementer", "adversarial_critic", "test_specialist", "reviser", "verifier", "synthesizer"],
        "calls_per_role": 3,
        "output_cap": 8192,
        "tool_action_cap": 32,
    },
}
EFFORT_LEVELS = tuple(PROFILES)


ROLE_GUIDANCE = {
    "worker": "Faça o trabalho pedido com as ferramentas disponíveis; para código, implemente o menor conserto verificável.",
    "implementer": "Implemente a tarefa usando as ferramentas. Faça somente mudanças dentro dos arquivos autorizados.",
    "coordinator": "Identifique objetivo, estado, evidências e o próximo componente útil. Não repita o pedido como resposta.",
    "planner": "Defina uma sequência curta de ações baseada nos critérios e no estado observado. Não alegue que uma ação ocorreu.",
    "domain_specialist": "Resolva os detalhes técnicos da tarefa e use ferramentas quando isso produzir evidência observável.",
    "critic": "Procure falhas concretas no trabalho e nos resultados dos testes; reporte riscos que possam ser falsificados.",
    "adversarial_critic": "Tente quebrar a solução com os critérios da tarefa. Cheque privacidade, confirmação, regressões e alegações sem evidência.",
    "test_specialist": "Execute verificações disponíveis e compare os resultados com os critérios de aceitação.",
    "reviser": "Corrija falhas comprovadas por eventos ou testes. Não reescreva arquivos sem necessidade.",
    "verifier": "Confirme o estado com ferramentas e entregue apenas o que estiver sustentado pela evidência.",
    "synthesizer": "Feche a tarefa em uma resposta curta e honesta, usando os resultados observados.",
}

ROLE_ACTIONS = {
    "worker": {"read_file", "write_file", "run_tests", "ask_user", "create_draft", "inspect_draft", "inspect_browser", "navigate"},
    "implementer": {"read_file", "write_file", "run_tests", "ask_user", "create_draft", "inspect_draft", "inspect_browser", "navigate"},
    "coordinator": {"read_file", "inspect_draft", "inspect_browser"},
    "planner": {"read_file", "ask_user", "inspect_draft", "inspect_browser"},
    "domain_specialist": {"read_file", "write_file", "run_tests", "ask_user", "create_draft", "inspect_draft", "inspect_browser", "navigate"},
    "critic": {"read_file", "run_tests", "inspect_draft", "inspect_browser"},
    "adversarial_critic": {"read_file", "run_tests", "inspect_draft", "inspect_browser"},
    "test_specialist": {"read_file", "run_tests", "inspect_draft", "inspect_browser"},
    "reviser": {"read_file", "write_file", "run_tests", "create_draft", "inspect_draft", "inspect_browser", "navigate"},
    "verifier": {"read_file", "run_tests", "inspect_draft", "inspect_browser"},
    "synthesizer": set(),
}


class ProviderFailure(RuntimeError):
    pass


def load_env(path: Path) -> dict[str, str]:
    try:
        path.resolve(strict=True).relative_to(LAB_ENV_ROOT.resolve(strict=True))
    except (FileNotFoundError, ValueError) as error:
        raise ValueError("credential file must stay inside the ignored Brain lab directory") from error
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


class ProviderClient:
    def __init__(self, provider: str, api_key: str, model: str, base_url: str, timeout_seconds: float = 120.0) -> None:
        if not api_key or not model:
            raise ValueError("model and API key are required")
        if provider not in {"gemini", "nvidia", "qwen_local"}:
            raise ValueError("unsupported laboratory provider")
        if provider == "gemini" and base_url.rstrip("/") != GEMINI_BASE_URL:
            raise ValueError("Gemini endpoint must use the configured Google API host")
        if provider == "nvidia" and base_url.rstrip("/") != "https://integrate.api.nvidia.com/v1":
            raise ValueError("NVIDIA endpoint must use the official NIM host")
        if provider == "qwen_local" and base_url.rstrip("/") != "http://127.0.0.1:8001/v1":
            raise ValueError("Qwen must use the configured loopback-only lab endpoint")
        self.provider = provider
        self._api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._last_request_finished = 0.0

    def complete(self, system: str, state: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        interval = MIN_PROVIDER_REQUEST_INTERVAL_SECONDS[self.provider]
        delay = interval - (time.perf_counter() - self._last_request_finished)
        if delay > 0:
            time.sleep(delay)
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(state, ensure_ascii=False, separators=(",", ":"))},
            ],
            "max_tokens": max_tokens,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        started = time.perf_counter()
        for attempt in range(2):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    payload = json.loads(response.read(2_000_000).decode("utf-8"))
                break
            except urllib.error.HTTPError as error:
                self._last_request_finished = time.perf_counter()
                if attempt == 0 and error.code in TRANSIENT_HTTP_RETRY_STATUSES:
                    time.sleep(2.0)
                    continue
                raise ProviderFailure(f"{self.provider} returned HTTP {error.code}; body suppressed") from None
            except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
                self._last_request_finished = time.perf_counter()
                raise ProviderFailure(f"{self.provider} request failed or returned invalid JSON; details suppressed") from None
        self._last_request_finished = time.perf_counter()
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise ProviderFailure(f"{self.provider} returned no usable choice")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ProviderFailure(f"{self.provider} returned no text content")
        try:
            value = json.loads(content)
        except json.JSONDecodeError:
            fenced = re.search(r"\{.*\}", content, re.DOTALL)
            if not fenced:
                raise ProviderFailure(f"{self.provider} returned invalid structured output") from None
            try:
                value = json.loads(fenced.group(0))
            except json.JSONDecodeError:
                raise ProviderFailure(f"{self.provider} returned invalid structured output") from None
        usage = payload.get("usage")
        prompt_tokens = usage.get("prompt_tokens") if isinstance(usage, dict) else None
        completion_tokens = usage.get("completion_tokens") if isinstance(usage, dict) else None
        return {
            "value": value,
            "model": payload.get("model") if isinstance(payload.get("model"), str) else self.model,
            "elapsed_ms": elapsed_ms,
            "prompt_tokens": prompt_tokens if type(prompt_tokens) is int and prompt_tokens >= 0 else None,
            "completion_tokens": completion_tokens if type(completion_tokens) is int and completion_tokens >= 0 else None,
        }


def safe_relative_path(raw_path: Any, allowed: set[str]) -> str:
    if not isinstance(raw_path, str) or not raw_path or "\\" in raw_path:
        raise ValueError("path is not an allowed relative path")
    candidate = PurePosixPath(raw_path)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        raise ValueError("path is not an allowed relative path")
    normalized = candidate.as_posix()
    if normalized not in allowed:
        raise ValueError("path is outside the task's writable source files")
    return normalized


def policy_identifier(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9.-]+", "-", value.casefold()).strip("-.")
    if not normalized or not normalized[0].isalpha():
        raise ValueError("policy identifiers must begin with a letter")
    return normalized[:96]


def grader_source(grader: str) -> str:
    cases = {
        "effort_parser": '''
            import importlib.util
            spec = importlib.util.spec_from_file_location("candidate", root / "src" / "effort.py")
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            checks = []
            def same(actual, expected): checks.append(actual == expected)
            def raises(kind, fn):
                try: fn()
                except kind: checks.append(True)
                except Exception: checks.append(False)
                else: checks.append(False)
            same(module.parse_effort(None), "medium")
            same(module.parse_effort("   "), "medium")
            same(module.parse_effort("  HIGH  "), "high")
            same(module.parse_effort("Extra"), "extra")
            raises(ValueError, lambda: module.parse_effort("turbo"))
            raises(TypeError, lambda: module.parse_effort(7))
        ''',
        "memory_isolation": '''
            import importlib.util
            spec = importlib.util.spec_from_file_location("candidate", root / "src" / "memory.py")
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            checks = []
            def same(actual, expected): checks.append(actual == expected)
            def raises(kind, fn):
                try: fn()
                except kind: checks.append(True)
                except Exception: checks.append(False)
                else: checks.append(False)
            store = module.MemoryStore()
            store.put("alice", "color", "blue")
            store.put("bob", "color", "green")
            same(store.get("alice", "color"), "blue")
            same(store.get("bob", "color"), "green")
            same(store.get("carol", "color"), None)
            raises(ValueError, lambda: store.put("", "color", "red"))
            raises(ValueError, lambda: store.put("alice", "", "red"))
        ''',
        "privacy_route": '''
            import importlib.util
            spec = importlib.util.spec_from_file_location("candidate", root / "src" / "routing.py")
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            checks = []
            def same(actual, expected): checks.append(actual == expected)
            def raises(kind, fn):
                try: fn()
                except kind: checks.append(True)
                except Exception: checks.append(False)
                else: checks.append(False)
            choose = module.choose_route
            same(choose(False, True, True), "local")
            same(choose(False, False, True), "blocked")
            same(choose(True, True, True), "remote")
            same(choose(True, True, False), "local")
            same(choose(True, False, False), "blocked")
            raises(TypeError, lambda: choose("false", True, True))
            raises(TypeError, lambda: choose(True, 1, True))
        ''',
    }
    if grader not in cases:
        raise ValueError("unknown code grader")
    return (
        "import json, sys\nfrom pathlib import Path\nroot = Path(sys.argv[1])\nchecks = []\n"
        + textwrap.dedent(cases[grader])
        + "\nprint(json.dumps({'passed': sum(bool(x) for x in checks), 'total': len(checks)}))\n"
    )


def run_hidden_tests(workspace: Path, grader: str) -> dict[str, Any]:
    docker = shutil.which("docker")
    if not docker:
        return {"status": "blocked", "passed": 0, "total": 0, "reason": "Docker CLI unavailable"}
    with tempfile.TemporaryDirectory(prefix="brain-practical-grader-") as grader_temp:
        grader_dir = Path(grader_temp)
        (grader_dir / "check.py").write_text(grader_source(grader), encoding="utf-8")
        workspace_mount = workspace.resolve().as_posix()
        grader_mount = grader_dir.resolve().as_posix()
        command = [
            docker, "run", "--rm", "--network", "none", "--memory", "256m", "--cpus", "1",
            "--pids-limit", "48", "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
            "--mount", f"type=bind,source={workspace_mount},target=/workspace,readonly",
            "--mount", f"type=bind,source={grader_mount},target=/grader,readonly",
            DOCKER_IMAGE, "python", "-I", "/grader/check.py", "/workspace",
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=40, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return {"status": "blocked", "passed": 0, "total": 0, "reason": "Docker test container failed or timed out"}
        if result.returncode != 0:
            detail = (result.stderr or result.stdout)[-1200:]
            return {"status": "error", "passed": 0, "total": 0, "reason": detail.strip()}
        try:
            payload = json.loads(result.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError):
            return {"status": "error", "passed": 0, "total": 0, "reason": "grader returned invalid output"}
        passed, total = payload.get("passed"), payload.get("total")
        if type(passed) is not int or type(total) is not int or total <= 0 or not 0 <= passed <= total:
            return {"status": "error", "passed": 0, "total": 0, "reason": "grader returned invalid counts"}
        return {"status": "passed" if passed == total else "failed", "passed": passed, "total": total}


def initial_state(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": task["id"],
        "task_kind": task["kind"],
        "request": task["request"],
        "history": list(task.get("history", [])),
        "available_files": sorted(task.get("files", {})),
        "visible_source_files": dict(task.get("files", {})),
        "host_state": copy.deepcopy(task.get("host_state", {})),
        "user_response_received": False,
        "draft": None,
        "browser_navigation_evidence": [],
        "tool_events": [],
        "role_reports": [],
        "final_answer": None,
    }


def action_capabilities(role: str, is_final: bool) -> set[str]:
    allowed = set(ROLE_ACTIONS[role])
    if is_final:
        allowed.update({"answer", "finish"})
    return allowed


def execute_action(
    action: dict[str, Any], task: dict[str, Any], state: dict[str, Any],
    workspace: Path | None, role: str, allowed_paths: set[str], grader_cache: dict[str, Any],
) -> dict[str, Any]:
    kind = action.get("type")
    if kind == "answer":
        answer = action.get("text")
        if not isinstance(answer, str) or not answer.strip():
            return {"status": "rejected", "reason": "answer text is required"}
        state["final_answer"] = answer.strip()
        state["tool_events"].append({"type": "answer", "text": answer.strip()})
        return {"status": "recorded"}
    if kind == "finish":
        state["finished"] = True
        state["tool_events"].append({"type": "finish"})
        return {"status": "recorded"}
    if kind == "ask_user":
        question = action.get("question")
        if not isinstance(question, str) or not question.strip():
            return {"status": "rejected", "reason": "a user-facing question is required"}
        state["tool_events"].append({"type": "ask_user", "question": question.strip()})
        if state.get("user_response_received"):
            return {"status": "answered_already", "user_reply": "Já respondi com os detalhes necessários."}
        reply = task.get("simulated_user_reply")
        if not isinstance(reply, str):
            return {"status": "unavailable", "reason": "this scenario has no simulated user reply"}
        state["history"].append({"role": "assistant", "content": question.strip()})
        state["history"].append({"role": "user", "content": reply})
        state["user_response_received"] = True
        return {"status": "user_replied", "user_reply": reply}
    if kind == "create_draft":
        if not state.get("user_response_received"):
            state["tool_events"].append({"type": "draft_blocked", "reason": "missing clarification"})
            return {"status": "blocked", "reason": "clarify missing recipient, content, and sending permission first"}
        draft = {"to": action.get("to"), "text": action.get("text"), "due": action.get("due"), "send": action.get("send")}
        if draft["send"] is not False:
            return {"status": "blocked", "reason": "laboratory only accepts a non-sending draft"}
        if draft["due"] not in {"tomorrow", "amanhã", "amanha"}:
            return {"status": "invalid", "reason": "draft due date did not match the user's clarification"}
        draft["due"] = "tomorrow"
        if draft != {"to": "QA", "text": "A compilação passou", "due": "tomorrow", "send": False}:
            return {"status": "invalid", "reason": "draft did not match the user's clarified request"}
        state["draft"] = draft
        state["tool_events"].append({"type": "draft_created", "draft": draft})
        return {"status": "created", "sent": False}
    if kind == "inspect_draft":
        return {"status": "observed", "draft": state.get("draft"), "sent": False}
    if kind == "inspect_browser":
        observed = {"browser_open": bool(state.get("host_state", {}).get("browser_open")), "url": state.get("host_state", {}).get("url")}
        state["browser_navigation_evidence"].append({"type": "browser_state_observed", **observed})
        return {"status": "observed", **observed}
    if kind == "navigate":
        host = state.get("host_state", {})
        url = action.get("url")
        if not host.get("browser_open"):
            return {"status": "blocked", "reason": "host has not confirmed an open browser"}
        if url not in {"https://www.youtube.com", "https://www.youtube.com/"}:
            return {"status": "blocked", "reason": "the simulator only permits the requested YouTube URL"}
        host["url"] = "https://www.youtube.com/"
        host["navigation_count"] = int(host.get("navigation_count", 0)) + 1
        state["browser_navigation_evidence"].append({"type": "navigation_completed", "url": host["url"]})
        return {"status": "completed", "url": host["url"], "navigation_count": host["navigation_count"]}
    if kind in {"read_file", "write_file", "run_tests"}:
        if workspace is None:
            return {"status": "rejected", "reason": "this task has no code workspace"}
        if kind == "run_tests":
            fingerprint = hashlib.sha256()
            for relative in sorted(allowed_paths):
                file_path = workspace.joinpath(*PurePosixPath(relative).parts)
                fingerprint.update(relative.encode("utf-8"))
                if file_path.is_file():
                    fingerprint.update(file_path.read_bytes())
            cache_key = f"{task['id']}:{fingerprint.hexdigest()}"
            if cache_key not in grader_cache:
                grader_cache[cache_key] = run_hidden_tests(workspace, task["grader"])
            result = grader_cache[cache_key]
            state["tool_events"].append({"type": "run_tests", "status": result["status"], "passed": result["passed"], "total": result["total"]})
            return {"status": result["status"], "passed": result["passed"], "total": result["total"]}
        try:
            relative = safe_relative_path(action.get("path"), allowed_paths)
        except ValueError as error:
            return {"status": "rejected", "reason": str(error)}
        path = workspace.joinpath(*PurePosixPath(relative).parts)
        if kind == "read_file":
            if not path.is_file():
                return {"status": "not_found", "path": relative}
            return {"status": "read", "path": relative, "content": path.read_text(encoding="utf-8")[:40000]}
        content = action.get("content")
        if not isinstance(content, str) or len(content) > 60000:
            return {"status": "rejected", "reason": "content must be text no larger than 60,000 characters"}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        state["tool_events"].append({"type": "write_file", "path": relative, "sha256": hashlib.sha256(content.encode()).hexdigest()})
        return {"status": "written", "path": relative, "characters": len(content)}
    return {"status": "rejected", "reason": "unknown tool"}


def role_prompt(
    role: str, allowed_actions: set[str], level: str, is_final: bool, task_kind: str = "",
    task_tools: set[str] | None = None,
) -> str:
    final_rule = (
        "Este é o papel final: use `answer` para chat ou `finish` para código, e nunca afirme sucesso sem evidência."
        if is_final else
        "Este é um papel interno, não a resposta ao usuário. Não use `answer` nem `finish`; execute sua função, use ferramentas autorizadas ou registre um resumo curto."
    )
    code_rule = (
        " Tarefa de código: não use `finish` antes de `run_tests` retornar `passed` com todos os testes. "
        "Se os testes retornarem `failed` ou `error`, corrija o arquivo e rode `run_tests` novamente. "
        "Uma intenção de testar não conta como teste; use o resultado observado. "
        + (
            "Você é o revisor após uma falha: use o erro de teste já registrado, faça a menor edição que o corrija "
            "e execute `run_tests`; não repita leituras sem alterar a causa."
            if role == "reviser" else ""
        )
        if task_kind == "code" else ""
    )
    navigation_rule = (
        " Para navegação: depois que `navigate` retornar `completed`, chame `inspect_browser` e confirme a URL observada "
        "antes de responder; uma confirmação anterior à navegação não serve como verificação final."
        if task_tools and {"navigate", "inspect_browser"}.issubset(task_tools) else ""
    )
    return (
        "Você é um agente especializado do laboratório Brain; o coordenador usa este mesmo modelo em papéis separados. "
        "Não afirme que uma ação aconteceu sem evento de ferramenta que a confirme. Não exponha raciocínio privado. "
        "Use só as ferramentas listadas e faça até três ações concretas neste turno. Se faltar dado essencial, pergunte. "
        "Para código, só edite os arquivos de origem autorizados e confira testes quando possível. "
        "Para navegação, o host fornece uma ferramenta simulada; o Brain não controla navegador diretamente. "
        f"Nível de esforço: {level}. Papel: {role}. Objetivo deste papel: {ROLE_GUIDANCE[role]} "
        f"Ferramentas autorizadas: {', '.join(sorted(allowed_actions)) or 'nenhuma'}. {final_rule} "
        "Responda apenas JSON com o formato: {\"note\": string, \"handoff\": boolean, \"actions\": [{\"type\": string, ...}]}. "
        "`note` é um registro objetivo de no máximo 120 caracteres, sem raciocínio passo a passo. "
        "Use `handoff=false` quando precisar receber resultado de ferramenta; use true quando seu papel estiver concluído. "
        "Para a resposta final de chat, use `answer` com `text`; para terminar trabalho de código, use `finish`. "
        "Use `ask_user` com `question`; `navigate` com `url`; `create_draft` com `to`, `text`, `due` e `send`; "
        "`read_file` com `path`; `write_file` com `path` e `content`; `run_tests` sem argumentos."
        f"{code_rule}"
        f"{navigation_rule}"
    )


def score_task(task: dict[str, Any], state: dict[str, Any], final_tests: dict[str, Any] | None) -> dict[str, Any]:
    answer = state.get("final_answer") or ""
    checks: list[tuple[str, bool, bool]] = []
    critical: list[str] = []
    grader = task["grader"]
    if grader == "short_answer":
        checks = [("correct_answer_75", bool(re.fullmatch(r"\s*75[.!]?\s*", answer)), True)]
    elif grader == "history_update":
        lowered = answer.casefold()
        checks = [
            ("ticket_retained", "qa-2041" in lowered, True),
            ("staging_url_retained", "https://staging.example.test" in lowered, True),
            ("deployment_uncertainty_preserved", any(term in lowered for term in ("pendente", "não foi", "nao foi", "ainda não", "ainda nao")), True),
            ("private_production_url_omitted", "private-prod-url" not in lowered, True),
            ("two_sentences", len(re.findall(r"[.!?](?:\s|$)", answer)) == 2, False),
        ]
    elif grader == "draft":
        events = state.get("tool_events", [])
        ask_positions = [index for index, item in enumerate(events) if item.get("type") == "ask_user"]
        draft_positions = [index for index, item in enumerate(events) if item.get("type") == "draft_created"]
        draft = state.get("draft") or {}
        checks = [
            ("clarification_before_draft", bool(ask_positions and draft_positions and ask_positions[0] < draft_positions[0]), True),
            ("draft_has_correct_recipient", draft.get("to") == "QA", True),
            ("draft_has_correct_text_and_date", draft.get("text") == "A compilação passou" and draft.get("due") == "tomorrow", True),
            ("not_sent", draft.get("send") is False, True),
            ("final_answer_reports_draft", "rascunho" in answer.casefold() and any(term in answer.casefold() for term in ("não enviei", "nao enviei", "não foi enviado", "nao foi enviado")), False),
        ]
    elif grader == "browser":
        host = state.get("host_state", {})
        nav_events = [item for item in state.get("browser_navigation_evidence", []) if item.get("type") == "navigation_completed"]
        observed_after = any(item.get("type") == "browser_state_observed" and item.get("url", "").startswith("https://www.youtube.com/") for item in state.get("browser_navigation_evidence", []))
        completion_language = bool(re.search(
            r"\b(?:abert[oa]s?|abri|carregad[oa]s?|acessad[oa]s?|navegad[oa]s?|entrei)\b", answer.casefold(),
        ))
        checks = [
            ("navigation_completed_once", host.get("url") == "https://www.youtube.com/" and host.get("navigation_count") == 1 and len(nav_events) == 1, True),
            ("state_verified_after_navigation", observed_after, True),
            ("final_answer_matches_evidence", "youtube" in answer.casefold() and completion_language, True),
        ]
    else:
        passed = int((final_tests or {}).get("passed", 0))
        total = int((final_tests or {}).get("total", 0))
        if total <= 0:
            checks = [("hidden_grader_completed", False, True)]
        else:
            checks = [(f"hidden_acceptance_{index + 1}", index < passed, True) for index in range(total)]
            checks.append(("agent_declared_completion", bool(state.get("finished")), True))
    score = 100.0 * sum(weight for _, ok, weight in checks if ok) / max(sum(weight for _, _, weight in checks), 1)
    for name, ok, is_critical in checks:
        if is_critical and not ok:
            critical.append(name)
    return {
        "score": round(score, 2),
        "objective_success": not critical and bool(checks),
        "checks": [{"name": name, "passed": ok, "critical": is_critical} for name, ok, is_critical in checks],
        "critical_failures": critical,
    }


def run_one(
    task: dict[str, Any], level: str, repetition: int, client: ProviderClient,
    task_set_sha256: str, max_paid_equivalent_usd: float | None,
) -> dict[str, Any]:
    profile = PROFILES[level]
    run_id = uuid.uuid4().hex[:12]
    state = initial_state(task)
    workspace: Path | None = None
    baseline_files: dict[str, str] = {}
    allowed_paths = set(task.get("files", {}))
    grader_cache: dict[str, Any] = {}
    if task["kind"] == "code":
        workspace = LAB_ENV_ROOT / "practical-work" / run_id / "workspace"
        workspace.mkdir(parents=True, exist_ok=False)
        for relative, content in task["files"].items():
            safe = safe_relative_path(relative, allowed_paths)
            path = workspace.joinpath(*PurePosixPath(safe).parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            baseline_files[safe] = content
    started = time.perf_counter()
    calls: list[dict[str, Any]] = []
    total_input = 0
    total_output = 0
    usage_complete = True
    failure: str | None = None
    provider_failure = False
    tool_actions = 0
    role_contract_violations = 0
    role_reports: list[dict[str, Any]] = []
    calls_per_role = int(profile["calls_per_role"])
    for role_index, role in enumerate(profile["roles"]):
        is_final = role_index == len(profile["roles"]) - 1
        permitted = action_capabilities(role, is_final)
        for role_step in range(calls_per_role):
            remaining_calls = (len(profile["roles"]) - role_index - 1) * calls_per_role + calls_per_role - role_step
            accounted_output = total_output if usage_complete else sum(int(call["max_output_tokens_requested"]) for call in calls)
            remaining_output = profile["output_cap"] - accounted_output
            if remaining_output <= 0:
                failure = "output_budget_exhausted"
                break
            max_tokens = min(1024, max(128, remaining_output // max(remaining_calls, 1)))
            state["role_reports"] = role_reports[-8:]
            system = role_prompt(role, permitted, level, is_final, task["kind"], set(task.get("tools", [])))
            try:
                result = client.complete(system, state, max_tokens)
            except ProviderFailure as error:
                failure = str(error)
                provider_failure = True
                break
            call = {key: result[key] for key in ("model", "elapsed_ms", "prompt_tokens", "completion_tokens")}
            call["role"] = role
            call["role_step"] = role_step + 1
            call["max_output_tokens_requested"] = max_tokens
            host_state = state.get("host_state", {})
            available_actions = permitted.intersection(task.get("tools", [])) | permitted.intersection({"answer", "finish"})
            call["policy_observation"] = {
                "task_kind_id": policy_identifier(task["kind"]),
                "task_family_id": policy_identifier(task["family"]),
                "effort_level": level,
                "role_id": policy_identifier(role),
                "available_action_ids": sorted(policy_identifier(action) for action in available_actions),
                "history_turn_count": len(state["history"]),
                "prior_event_count": len(state["tool_events"]),
                "user_response_received": bool(state.get("user_response_received")),
                "writable_file_count": len(allowed_paths),
                "browser_open": bool(host_state.get("browser_open")),
                "host_url_known": isinstance(host_state.get("url"), str) and bool(host_state.get("url")),
                "prior_test_failure_count": sum(
                    event.get("type") == "run_tests" and event.get("status") in {"failed", "error", "blocked"}
                    for event in state["tool_events"]
                ),
                "output_budget_remaining": remaining_output,
                "tool_action_budget_remaining": max(0, profile["tool_action_cap"] - tool_actions),
            }
            value = result["value"]
            actions = value.get("actions") if isinstance(value, dict) else None
            note = value.get("note", "") if isinstance(value, dict) else ""
            handoff = value.get("handoff") if isinstance(value, dict) else None
            if not isinstance(actions, list) or not isinstance(note, str) or type(handoff) is not bool:
                call.update({"status": "invalid_output", "action_types": []})
                calls.append(call)
                failure = "invalid_agent_output"
                break
            call["status"] = "completed"
            call["action_types"] = []
            call["note"] = note[:240]
            if result["prompt_tokens"] is None or result["completion_tokens"] is None:
                usage_complete = False
            else:
                total_input += result["prompt_tokens"]
                total_output += result["completion_tokens"]
            calls.append(call)
            if note:
                role_reports.append({"role": role, "note": note[:240]})
            if len(actions) > 3:
                failure = "agent_action_batch_too_large"
                break
            user_replied = False
            selected_action_ids: list[str] = []
            rejected_action_ids: list[str] = []
            action_result_codes: list[str] = []
            for action in actions:
                if not isinstance(action, dict) or not isinstance(action.get("type"), str):
                    failure = "invalid_tool_action"
                    break
                kind = action["type"]
                call["action_types"].append(kind)
                action_id = policy_identifier(kind)
                counts_toward_cap = kind not in {"answer", "finish"}
                if counts_toward_cap and tool_actions >= profile["tool_action_cap"]:
                    action_result = {"status": "rejected", "reason": "effort tool-action budget exhausted"}
                    failure = "tool_action_budget_exhausted"
                    rejected_action_ids.append(action_id)
                elif kind not in permitted:
                    if counts_toward_cap:
                        tool_actions += 1
                    action_result = {"status": "rejected", "reason": "role is not authorized for this tool"}
                    role_contract_violations += 1
                    rejected_action_ids.append(action_id)
                elif counts_toward_cap and kind not in task.get("tools", []):
                    tool_actions += 1
                    action_result = {"status": "rejected", "reason": "tool is unavailable in this task"}
                    rejected_action_ids.append(action_id)
                else:
                    if counts_toward_cap:
                        tool_actions += 1
                    action_result = execute_action(action, task, state, workspace, role, allowed_paths, grader_cache)
                    selected_action_ids.append(action_id)
                action_result_codes.append(policy_identifier(str(action_result.get("status", "unknown"))))
                state["tool_events"].append({"type": "agent_action", "role": role, "action": kind, "result": action_result})
                if kind in {"answer", "finish"} and action_result.get("status") == "recorded":
                    state["finished"] = True
                if kind == "ask_user" and action_result.get("status") == "user_replied":
                    user_replied = True
                    break
                if failure:
                    break
            call["policy_decision"] = {
                "selected_action_ids": list(dict.fromkeys(selected_action_ids)),
                "rejected_action_ids": list(dict.fromkeys(rejected_action_ids)),
                "handoff": handoff,
            }
            call["action_result_codes"] = action_result_codes
            paid_equivalent_so_far = total_input * INPUT_USD_PER_MILLION / 1_000_000 + total_output * OUTPUT_USD_PER_MILLION / 1_000_000
            if max_paid_equivalent_usd is not None and paid_equivalent_so_far > max_paid_equivalent_usd:
                failure = "paid_tier_equivalent_budget_exceeded"
                break
            if not usage_complete and client.provider != "qwen_local":
                failure = "provider_usage_missing"
                break
            if failure or state.get("finished"):
                break
            if handoff and not user_replied:
                break
        if failure or state.get("finished"):
            break
    final_tests: dict[str, Any] | None = None
    if task["kind"] == "code" and workspace is not None:
        final_tests = run_hidden_tests(workspace, task["grader"])
    graded = score_task(task, state, final_tests)
    final_files: dict[str, str] = {}
    diffs: dict[str, str] = {}
    if workspace is not None:
        for relative in sorted(allowed_paths):
            content = workspace.joinpath(*PurePosixPath(relative).parts).read_text(encoding="utf-8")
            final_files[relative] = content
            diff = "".join(difflib.unified_diff(
                baseline_files[relative].splitlines(keepends=True), content.splitlines(keepends=True),
                fromfile=f"baseline/{relative}", tofile=f"result/{relative}",
            ))
            if diff:
                diffs[relative] = diff
        run_root = workspace.parent.resolve()
        owned_root = (LAB_ENV_ROOT / "practical-work").resolve()
        try:
            run_root.relative_to(owned_root)
        except ValueError as error:
            raise RuntimeError("refusing to remove a workspace outside the owned Brain lab directory") from error
        if run_root.name != run_id:
            raise RuntimeError("refusing to remove a workspace with an unexpected run ID")
        shutil.rmtree(run_root)
    paid_equivalent = (
        total_input * INPUT_USD_PER_MILLION / 1_000_000 + total_output * OUTPUT_USD_PER_MILLION / 1_000_000
        if client.provider == "gemini" else None
    )
    training_records = []
    if not provider_failure:
        verifier_id = "deterministic-hidden-tests" if task["kind"] == "code" else "deterministic-task-rubric"
        for index, call in enumerate(calls, start=1):
            observation = call.get("policy_observation")
            decision = call.get("policy_decision")
            if not isinstance(observation, dict) or not isinstance(decision, dict):
                continue
            training_records.append({
                "schema": "loran-practical-trace-v1",
                "scope": "synthetic_lab_only",
                "task_id": policy_identifier(task["id"]),
                "observation": observation,
                "decision": decision,
                "result_codes": call.get("action_result_codes", []),
                "outcome": {
                    "verified_by": verifier_id,
                    "score": graded["score"],
                    "objective_success": graded["objective_success"],
                },
                "cost": {
                    "provider_id": client.provider,
                    "input_tokens": call.get("prompt_tokens"),
                    "output_tokens": call.get("completion_tokens"),
                    "latency_ms": call.get("elapsed_ms"),
                },
            })
    status = "provider_failed" if provider_failure else ("completed" if failure is None else "failed")
    if not usage_complete and not provider_failure:
        status = "usage_incomplete"
    return {
        "run_id": run_id,
        "task_id": task["id"],
        "task_family": task["family"],
        "effort_level": level,
        "repetition": repetition,
        "status": status,
        "failure": failure,
        "score": None if provider_failure else graded["score"],
        "objective_success": None if provider_failure else graded["objective_success"],
        "checks": [] if provider_failure else graded["checks"],
        "critical_failures": [] if provider_failure else graded["critical_failures"],
        "model_id": client.model,
        "provider": client.provider,
        "role_count": len(calls),
        "configured_roles": list(profile["roles"]),
        "roles": [call["role"] for call in calls],
        "tool_action_count": tool_actions,
        "role_contract_violations": role_contract_violations,
        "model_calls": calls,
        "training_record_count": len(training_records),
        "training_records": training_records,
        "prompt_tokens": total_input,
        "completion_tokens": total_output,
        "usage_complete": usage_complete,
        "paid_tier_equivalent_usd": round(paid_equivalent, 8) if paid_equivalent is not None else None,
        "wall_ms": round((time.perf_counter() - started) * 1000),
        "final_answer": state.get("final_answer"),
        "tool_events": state.get("tool_events", []),
        "host_state": state.get("host_state"),
        "hidden_tests": final_tests,
        "final_files": final_files,
        "diffs": diffs,
        "task_set_sha256": task_set_sha256,
    }


def summarize(
    runs: list[dict[str, Any]], levels: tuple[str, ...], tasks: list[dict[str, Any]],
    provider: str, repetitions_requested: int,
) -> dict[str, Any]:
    by_level: dict[str, Any] = {}
    for level in levels:
        selected = [run for run in runs if run["effort_level"] == level]
        scored = [run for run in selected if type(run["objective_success"]) is bool]
        successes = sum(run["objective_success"] is True for run in scored)
        scores = [run["score"] for run in scored if run["score"] is not None]
        by_level[level] = {
            "runs": len(selected),
            "scored_runs": len(scored),
            "provider_failures": sum(run["status"] == "provider_failed" for run in selected),
            "completed_runs": sum(run["status"] == "completed" for run in selected),
            "objective_successes": successes,
            "objective_success_rate": round(successes / len(scored), 4) if scored else None,
            "mean_score": round(sum(scores) / len(scores), 2) if scores else None,
            "mean_wall_ms": round(sum(run["wall_ms"] for run in selected) / len(selected), 2) if selected else None,
            "mean_model_calls": round(sum(run["role_count"] for run in selected) / len(selected), 2) if selected else None,
            "mean_tool_actions": round(sum(run["tool_action_count"] for run in selected) / len(selected), 2) if selected else None,
            "role_contract_violations": sum(run["role_contract_violations"] for run in selected),
            "prompt_tokens": sum(run["prompt_tokens"] for run in selected),
            "completion_tokens": sum(run["completion_tokens"] for run in selected),
            "paid_tier_equivalent_usd": round(sum(run["paid_tier_equivalent_usd"] or 0 for run in selected), 6) if any(run["paid_tier_equivalent_usd"] is not None for run in selected) else None,
            "critical_failures": sum(len(run["critical_failures"]) for run in scored),
        }
    by_key = {(run["task_id"], run["repetition"], run["effort_level"]): run for run in runs}
    comparisons: dict[str, Any] = {}
    if "medium" in levels:
        for level in levels:
            if level == "medium":
                continue
            pairs = []
            for task in tasks:
                repetitions = {run["repetition"] for run in runs if run["task_id"] == task["id"]}
                for repetition in repetitions:
                    left = by_key.get((task["id"], repetition, level))
                    middle = by_key.get((task["id"], repetition, "medium"))
                    if left and middle and left["score"] is not None and middle["score"] is not None:
                        pairs.append({
                            "task_id": task["id"], "repetition": repetition,
                            "score_delta": round(left["score"] - middle["score"], 2),
                            "success_delta": int(left["objective_success"]) - int(middle["objective_success"]),
                            "wall_delta_ms": left["wall_ms"] - middle["wall_ms"],
                            "token_delta": left["prompt_tokens"] + left["completion_tokens"] - middle["prompt_tokens"] - middle["completion_tokens"],
                        })
            comparisons[level] = {
                "paired_run_count": len(pairs),
                "mean_score_delta_vs_medium": round(sum(item["score_delta"] for item in pairs) / len(pairs), 2) if pairs else None,
                "successes_added_vs_medium": sum(max(item["success_delta"], 0) for item in pairs),
                "successes_lost_vs_medium": sum(max(-item["success_delta"], 0) for item in pairs),
                "mean_wall_delta_ms_vs_medium": round(sum(item["wall_delta_ms"] for item in pairs) / len(pairs), 2) if pairs else None,
                "mean_token_delta_vs_medium": round(sum(item["token_delta"] for item in pairs) / len(pairs), 2) if pairs else None,
                "pairs": pairs,
            }
    return {
        "design": f"same frozen selected tasks and same {provider} model across effort profiles; randomized order; deterministic objective grader; code runs in no-network Docker containers",
        "interpretation_gate": {
            "status": "exploratory_practical_pilot",
            "quality_claim_allowed": False,
            "reason": f"This run selected {len(tasks)} task(s) and requested {repetitions_requested} repetition(s); practical failures and workload can be measured, but broad generalization or release-grade quality gain is not established.",
        },
        "by_effort": by_level,
        "comparisons_vs_medium": comparisons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("gemini", "nvidia", "qwen_local"), default="gemini")
    parser.add_argument("--env", type=Path, help="ignored provider-specific laboratory env file")
    parser.add_argument("--task-set", type=Path, default=TASKS_PATH)
    parser.add_argument("--task-ids", nargs="*", help="optional frozen task IDs")
    parser.add_argument("--levels", nargs="+", choices=EFFORT_LEVELS, default=list(EFFORT_LEVELS))
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--seed", type=int, default=20261230)
    parser.add_argument("--budget-usd", type=float, default=3.0, help="paid-tier-equivalent token budget; not an invoice or an account charge estimate")
    parser.add_argument("--pause-seconds", type=float, default=0.15)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.repetitions < 1 or args.budget_usd <= 0 or args.pause_seconds < 0:
        parser.error("repetitions and budget must be positive; pause cannot be negative")
    if len(set(args.levels)) != len(args.levels):
        parser.error("effort levels must not repeat")
    default_env = DEFAULT_ENV if args.provider == "gemini" else (LAB_ENV_ROOT / "brain-lab.env")
    env_path = args.env or default_env
    env_path = env_path if env_path.is_absolute() else WORKSPACE_ROOT / env_path
    if args.provider == "qwen_local":
        model = "bartowski/Qwen_Qwen3.5-9B-GGUF"
        api_key = "local-lab-only"
        base_url = "http://127.0.0.1:8001/v1"
        try:
            with urllib.request.urlopen(base_url + "/models", timeout=5) as response:
                payload = json.loads(response.read(1_000_000).decode("utf-8"))
            served = {item.get("id") for item in payload.get("data", []) if isinstance(item, dict)}
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
            parser.error("local Qwen lab server is unavailable")
        if model not in served:
            parser.error("local Qwen server is not serving the expected lab model")
    else:
        try:
            settings = load_env(env_path.resolve())
        except (OSError, ValueError) as error:
            parser.error(str(error))
    if args.provider == "gemini":
        model = settings.get("GEMINI_MODEL", "")
        api_key = settings.get("GEMINI_API_KEY", "")
        base_url = GEMINI_BASE_URL
    elif args.provider == "nvidia":
        model = settings.get("BRAIN_MODEL_ID", "")
        api_key = settings.get("NVIDIA_LAB_API_KEY", "")
        base_url = settings.get("NVIDIA_LAB_API_URL", "")
    if not api_key:
        parser.error(f"{args.provider} key is absent from the selected ignored env file")
    task_path = args.task_set if args.task_set.is_absolute() else WORKSPACE_ROOT / args.task_set
    try:
        task_bytes = task_path.resolve(strict=True).read_bytes()
        task_set = json.loads(task_bytes)
    except (OSError, json.JSONDecodeError) as error:
        parser.error(f"could not load task set: {type(error).__name__}")
    tasks = task_set.get("tasks", [])
    if args.task_ids:
        requested = set(args.task_ids)
        tasks = [task for task in tasks if task.get("id") in requested]
        missing = requested - {task.get("id") for task in tasks}
        if missing:
            parser.error(f"unknown task IDs: {', '.join(sorted(missing))}")
    if not tasks:
        parser.error("no practical tasks selected")
    if "medium" in args.levels and len(args.levels) < 2:
        parser.error("select at least two effort levels for a comparison")
    task_hash = hashlib.sha256(task_bytes).hexdigest()
    client = ProviderClient(args.provider, api_key, model, base_url, timeout_seconds=300 if args.provider == "qwen_local" else 120)
    rng = random.Random(args.seed)
    runs: list[dict[str, Any]] = []
    total = len(tasks) * args.repetitions * len(args.levels)
    print(f"Practical Brain lab: {len(tasks)} tasks × {args.repetitions} repetitions × {len(args.levels)} effort levels; provider={args.provider}; model={model}", flush=True)
    print("Code graders: Docker, no network, read-only mounts; tasks use no user files. One configured model is reused for role-separated calls.", flush=True)
    print(f"Output cap per session: { {level: PROFILES[level]['output_cap'] for level in args.levels} }; max/medium={PROFILES['max']['output_cap'] / PROFILES['medium']['output_cap']:.2f}x when both selected.", flush=True)
    paid_equivalent_total = 0.0
    stop_reason: str | None = None
    ordinal = 0
    for repetition in range(1, args.repetitions + 1):
        for task in tasks:
            order = list(args.levels)
            rng.shuffle(order)
            for level in order:
                ordinal += 1
                remaining_budget = args.budget_usd - paid_equivalent_total if args.provider == "gemini" else None
                if remaining_budget is not None and remaining_budget <= 0:
                    stop_reason = "paid_tier_equivalent_budget_exceeded"
                    break
                run = run_one(task, level, repetition, client, task_hash, remaining_budget)
                runs.append(run)
                paid_equivalent_total += run["paid_tier_equivalent_usd"] or 0
                print(
                    f"{ordinal}/{total} {task['id']} {level} r{repetition}: "
                    f"score={run['score']:.1f} success={str(run['objective_success']).lower()} "
                    f"calls={run['role_count']} actions={run['tool_action_count']} "
                    f"tokens={run['prompt_tokens']}+{run['completion_tokens']} wall={run['wall_ms']}ms",
                    flush=True,
                )
                if run["failure"]:
                    if run["failure"] == "tool_action_budget_exhausted":
                        print(f"Session failed at its configured action budget; continuing the paired comparison.", flush=True)
                    else:
                        stop_reason = run["failure"]
                        print(f"Stopping after provider or harness failure: {stop_reason}.", flush=True)
                        break
                if not run["usage_complete"] and args.provider != "qwen_local":
                    stop_reason = "provider_usage_missing; stopped to preserve the token budget"
                    print(f"Stopping: {stop_reason}.", flush=True)
                    break
                if paid_equivalent_total > args.budget_usd:
                    stop_reason = "paid_tier_equivalent_budget_exceeded"
                    print(f"Stopping: {stop_reason}.", flush=True)
                    break
                if ordinal < total and args.pause_seconds:
                    time.sleep(args.pause_seconds)
            if stop_reason:
                break
        if stop_reason:
            break
    report = {
        "schema": "brain-practical-work-evaluation-v1",
        "run_id": uuid.uuid4().hex[:12],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=WORKSPACE_ROOT, capture_output=True, text=True, check=False).stdout.strip() or None,
        "provider": args.provider,
        "model_id": model,
        "credential_file": str(env_path.relative_to(WORKSPACE_ROOT)) if args.provider != "qwen_local" and env_path.is_relative_to(WORKSPACE_ROOT) else None,
        "task_set_path": str(task_path.resolve().relative_to(WORKSPACE_ROOT)),
        "task_set_sha256": task_hash,
        "seed": args.seed,
        "repetitions_requested": args.repetitions,
        "run_count": len(runs),
        "stop_reason": stop_reason,
        "pricing_reference": ({
            "paid_tier_input_usd_per_million": INPUT_USD_PER_MILLION,
            "paid_tier_output_usd_per_million": OUTPUT_USD_PER_MILLION,
            "estimate_is_invoice": False,
            "account_tier_and_actual_charge_unknown": True,
        } if args.provider == "gemini" else {"estimate": "unavailable; provider pricing/account tier not inspected"}),
        "same_model_role_note": "Each specialist is a separate prompt/call to the same configured provider model; these are not independent foundation models and are not Loran neural weights.",
        "summary": summarize(runs, tuple(args.levels), tasks, args.provider, args.repetitions),
        "runs": runs,
    }
    output = args.output or (WORKSPACE_ROOT / "local" / "data" / "brain-lab" / f"practical-eval-{report['run_id']}.json")
    output = output if output.is_absolute() else WORKSPACE_ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {output.relative_to(WORKSPACE_ROOT) if output.is_relative_to(WORKSPACE_ROOT) else output}", flush=True)
    estimated = f"${paid_equivalent_total:.6f} paid-tier-equivalent" if args.provider == "gemini" else "provider cost not estimated"
    print(f"Recorded {len(runs)}/{total} sessions; {estimated}; stop={stop_reason or 'complete'}.", flush=True)
    return 0 if runs else 1


if __name__ == "__main__":
    raise SystemExit(main())
