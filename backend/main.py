"""Start the Aivyn backend from the root of an ACLClouds deploy."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parent


def main() -> None:
    requirements = APP_ROOT / "requirements.txt"
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "-r", str(requirements)],
        check=True,
    )

    port = os.environ.get("SERVER_PORT") or os.environ.get("PORT") or "8765"
    os.chdir(APP_ROOT)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "gateway.main:app",
            "--app-dir",
            str(APP_ROOT),
            "--host",
            "0.0.0.0",
            "--port",
            port,
        ],
    )


if __name__ == "__main__":
    main()
