# Loran 0.1.2

Loran is the first named Brain memory model line: a compiled Rust runtime for local semantic and lexical memory retrieval. It uses a frozen multilingual MiniLM encoder, HNSW and cached BM25 statistics per memory scope, and SQLite persistence. Semantic and lexical candidate ranks are fused with reciprocal rank fusion (constant 60). It does not generate language or include a custom-trained Loran weight set.

The general namespace is shared only inside one environment. Personal memory is additionally scoped to an owner. Remote retrieval filters local-only records before lexical ranking and expands its HNSW search when local-only items crowd out allowed memories. The host must authenticate the owner before calling this runtime.

The language model is one host-configured binding per process. Set `BRAIN_MODEL_PROVIDER`, `BRAIN_MODEL_ID`, and `BRAIN_MODEL_API_KEY`; `BRAIN_MODEL_DEVELOPER` is an optional host declaration. The key is read only from the process environment. The system prompt keeps the API provider, model identifier, and declared developer distinct.

This is an isolated experiment; `brain/vynbrain/` remains the canonical runtime and no production service imports this package. A live NVIDIA API smoke evaluation was run with synthetic Portuguese identity questions. It evaluates the prompt and provider binding; it is not evidence that Loran's frozen encoder was trained or that general Portuguese retrieval is solved. Original source resolution and a labeled Portuguese retrieval set remain open.

From the repository root, inspect the compiled model with:

```powershell
local\runtime\brain-loran\build\release\brain.exe model
```

To chat with the last compiled build, configure the provider in the process environment, then start one chat session:

```powershell
$env:BRAIN_MODEL_PROVIDER = "nvidia"
$env:BRAIN_MODEL_ID = "nvidia/nemotron-3-ultra-550b-a55b"
$env:BRAIN_MODEL_DEVELOPER = "NVIDIA Corporation"
$env:BRAIN_MODEL_API_KEY = "<chave configurada localmente>"
$env:BRAIN_PRIVACY_MODE = "remote_allowed"
local\runtime\brain-loran\build\release\brain.exe chat local owner
```

The key is not saved by the runtime; clear the process variable after the test. The model encoder must exist at the pinned path shown by `brain doctor`; the binary does not download model weights at runtime.

From the repository root, the disjoint held-out slice used for Loran 0.1.2 can be reproduced with `cargo run --manifest-path brain/runtime/Cargo.toml --release --bin loran_retrieval_eval -- --sample-modulus 5 --sample-remainder 2 --output local/runtime/brain-loran/loran-v012-longmemeval-r2.json`. It runs the production hybrid retrieval path against the same encoder and exact-ranking, BM25, and rank-fusion baselines; records the dataset SHA-256, paired bootstrap intervals, and hybrid exact-search fallback rate; and prints aggregate metrics. Remove the sample flags to evaluate the full local LongMemEval-S file. The run never sends benchmark text to NVIDIA.

`src/bin/research_ranker.rs` is a separate research utility that fits a small query-level ranking head. Loran does not load it, and no learned Loran weights are included in this version.
