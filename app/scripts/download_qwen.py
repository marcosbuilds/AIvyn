from __future__ import annotations

import hashlib
import os
from pathlib import Path

from huggingface_hub import hf_hub_download


APP_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = APP_ROOT.parent
_workspace_candidate = WORKSPACE.parents[1]
REPOSITORY_ROOT = (
    _workspace_candidate
    if (_workspace_candidate / "products").is_dir() and (_workspace_candidate / "research").is_dir()
    else WORKSPACE
)
LOCAL_ROOT = Path(os.getenv("AIVYN_LOCAL_DIR", str(REPOSITORY_ROOT / "local"))).resolve()
MODEL_DIR = LOCAL_ROOT / "models" / "Qwen3.5-9B-Q4_K_M"
CACHE_DIR = LOCAL_ROOT / "cache" / "huggingface"
FILENAME = "Qwen_Qwen3.5-9B-Q4_K_M.gguf"


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = hf_hub_download(
        repo_id="bartowski/Qwen_Qwen3.5-9B-GGUF",
        filename=FILENAME,
        cache_dir=CACHE_DIR,
        local_dir=MODEL_DIR,
        token=False,
    )
    model_path = Path(path)
    digest = hashlib.sha256()
    with model_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    (MODEL_DIR / (FILENAME + ".sha256")).write_text(digest.hexdigest() + "  " + FILENAME + "\n", encoding="utf-8")
    print(f"model={model_path}")
    print(f"bytes={model_path.stat().st_size}")
    print(f"sha256={digest.hexdigest()}")


if __name__ == "__main__":
    main()

