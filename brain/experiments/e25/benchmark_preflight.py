"""Repeat the E25 long-request Brain preflight without calling a reader model."""
from __future__ import annotations

import json
from pathlib import Path
import re
import statistics
import sys
import time

from braincore.encoder import FastEmbedEncoder
from braincore.graph import CognitiveGraph, ConceptPerceiver
from braincore.memory_scope import UniversalMemory
from braincore.pipeline import BrainGate
from braincore.team import BrainTeam
from experiments.e19_simulated_aivyn import CONCEPTS


def main() -> None:
    experiment_dir = Path(__file__).resolve().parent
    workspace = experiment_dir.parents[2]
    transcript = (experiment_dir / "transcript.md").read_text(encoding="utf-8")
    match = re.search(
        r"## Turno 11\n\n### Pedido enviado\n\n````text\n(.*?)\n````",
        transcript,
        flags=re.DOTALL,
    )
    if not match:
        raise RuntimeError("E25 turn 11 request not found in the transcript")
    request = match.group(1).rstrip("\n")

    personal = CognitiveGraph()
    universal_graph = CognitiveGraph()
    universal = UniversalMemory(
        universal_graph, workspace / "brain" / "data" / "universal" / "vyn.json",
    )
    encoder = FastEmbedEncoder(cache_dir=str(workspace / "local" / "cache" / "fastembed"))
    perceiver = ConceptPerceiver(encoder, CONCEPTS, min_score=0.45)
    team = BrainTeam(BrainGate(personal, perceiver, universal_memory=universal))

    latencies = []
    last_turn = None
    for index in range(5):
        started = time.perf_counter()
        last_turn = team.prepare(
            "user.e25.finalbench", request,
            f"2026-12-16T12:0{index}:00Z",
        )
        latencies.append((time.perf_counter() - started) * 1000)

    result = {
        "experiment": "E25 final Brain preflight only; no reader model call",
        "request_characters": len(request),
        "runs": len(latencies),
        "latency_ms": [round(value, 3) for value in latencies],
        "median_ms": round(statistics.median(latencies), 3),
        "mean_ms": round(statistics.mean(latencies), 3),
        "min_ms": round(min(latencies), 3),
        "max_ms": round(max(latencies), 3),
        "task_areas": list(last_turn.prepared.task_areas),
        "recall_gaps": [item.gap_id for item in last_turn.prepared.recall_gaps],
        "style_preferences": [item.value for item in last_turn.prepared.learned_style_preferences],
        "verified_roles": len(last_turn.reports),
        "team_verified": last_turn.verified,
        "token_counts": None,
        "historical_comparisons": {
            "pre_batch_single_run_ms": 2378.515,
            "pre_hardening_batch_runs_ms": [1787.682, 1735.648, 1734.183, 1748.072, 1825.740],
            "interpretation": "Sequential and not interleaved; exploratory only, not a causal speedup estimate.",
        },
        "measurement_excludes": [
            "encoder/model initialization", "reader generation", "network/tools", "tokenization",
        ],
    }
    output = experiment_dir / "preflight-batch-benchmark.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    personal.db.close()
    universal_graph.db.close()


if __name__ == "__main__":
    main()
