# Brain experiments

This directory contains versioned research code, protocols and small fixtures.
Keep generated runs, model weights, downloaded datasets, temporary workspaces
and execution logs under the repository's ignored `local/` tree.

## Current groups

| Area | Purpose | Entry point |
|---|---|---|
| `baselines/v04/` | Preserved textual baseline for historical comparison | [Baseline runner](baselines/v04/experiments/run.py) |
| `practical_work/` | Synthetic tasks and traces for effort-policy evaluation | [Brain overview](../README.md) |
| `effort_levels/` | Effort-level task fixtures and benchmark | [Benchmark](effort_levels/test_effort_benchmark.py) |
| `memory_attribution/` | Narrow MSC memory attribution study | [Protocol](memory_attribution/README.md) |
| `loran_model/` | Loran policy features, training and inference experiments | [Plan](loran_model/PLAN.md) |
| `loran_codex/` | Codex gateway and practical Loran evaluation protocols | [Protocol](loran_codex/PROTOCOL.md) |
| `codex_gateway/` | Isolated gateway support for Codex study runs | [Gateway](codex_gateway/gateway.py) |
| `e25/`, `e26/`, `e27/` | Dated research packets and preflight records | See each folder's `protocol.md` |
| `e*.py` | Earlier research probes, retained for provenance | See [research index](../docs/research/results.md) |

## Placement rules

- Keep reusable runtime behavior in `brain/braincore/`, not in this directory.
- Keep runnable experiment code, frozen task definitions, protocols and
  interpretation in a named experiment folder.
- Keep generated outputs in `local/experiments/<study>/` or a more specific
  `local/` category. Do not commit real personal data, provider traces, caches,
  downloaded models or build output.
- Preserve completed studies with their original identifiers. A new index or
  category must not imply that an experiment has been validated or is active.
