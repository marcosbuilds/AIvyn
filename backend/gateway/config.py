from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
LOG_DIR = ROOT_DIR / "logs"
FRONTEND_DIR = Path(os.getenv("AIVYN_FRONTEND_DIR", str(ROOT_DIR.parent / "frontend")))
MODEL_DIR = ROOT_DIR / "models"
RUNTIME_DIR = ROOT_DIR / "runtime"

DB_PATH = DATA_DIR / "orbit.db"
AGENT_TOKEN_PATH = DATA_DIR / "agent-token"

PROTOCOL_VERSION = os.getenv("ORBIT_PROTOCOL_VERSION", "1")
HOST = os.getenv("ORBIT_HOST", "0.0.0.0")
PORT = int(os.getenv("ORBIT_PORT", "8765"))
PAIRING_TTL_SECONDS = int(os.getenv("ORBIT_PAIRING_TTL_SECONDS", "180"))
# A sessão tem uma validade fixa para limitar o impacto de um bearer token
# capturado. Reconexões não estendem o prazo; após a expiração, o dispositivo
# precisa fazer novo pareamento e aprovação.
SESSION_TTL_SECONDS = int(os.getenv("ORBIT_SESSION_TTL_SECONDS", "2592000"))
ACCOUNT_SESSION_TTL_SECONDS = int(os.getenv("AIVYN_ACCOUNT_SESSION_TTL_SECONDS", "2592000"))
DESKTOP_AUTH_CODE_TTL_SECONDS = int(os.getenv("AIVYN_DESKTOP_AUTH_CODE_TTL_SECONDS", "300"))
DESKTOP_AUTH_MAX_PENDING_CODES = int(os.getenv("AIVYN_DESKTOP_AUTH_MAX_PENDING_CODES", "4"))
# Turnstile may only be bypassed when both switches explicitly identify a local
# development environment. A missing secret is therefore fail-closed elsewhere.
ENVIRONMENT = os.getenv("AIVYN_ENV", "production").strip().lower()
ALLOW_INSECURE_TURNSTILE = os.getenv("AIVYN_ALLOW_INSECURE_TURNSTILE", "").strip().lower() in {
    "1",
    "true",
    "yes",
}
# Limita tentativas de autenticação por origem observada diretamente pelo
# servidor. O proxy pode adicionar X-Forwarded-For, mas esse cabeçalho não é
# usado para a proteção contra brute force.
LOGIN_MAX_ATTEMPTS = int(os.getenv("AIVYN_LOGIN_MAX_ATTEMPTS", "8"))
LOGIN_RATE_WINDOW_SECONDS = int(os.getenv("AIVYN_LOGIN_RATE_WINDOW_SECONDS", "600"))
TURNSTILE_SECRET_KEY = os.getenv("AIVYN_TURNSTILE_SECRET_KEY", "").strip()
LOCAL_AI_URL = os.getenv("ORBIT_LOCAL_AI_URL", "http://127.0.0.1:8000/v1").rstrip("/")
LOCAL_AI_MODEL = os.getenv(
    "ORBIT_LOCAL_AI_MODEL", "bartowski/Qwen_Qwen3.5-9B-GGUF"
)
NVIDIA_API_URL = os.getenv("ORBIT_NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
NVIDIA_MODEL = os.getenv("ORBIT_NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")


def allowed_origins() -> list[str]:
    raw = os.getenv(
        "AIVYN_ALLOWED_ORIGINS",
        "https://aivyn.netlify.app,https://itsaivyn.com,https://www.itsaivyn.com,https://app.itsaivyn.com,https://account.itsaivyn.com,https://help.itsaivyn.com",
    )
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


def allowed_origin_regex() -> str:
    return os.getenv("AIVYN_ALLOWED_ORIGIN_REGEX", r"^https://[a-z0-9-]+\.netlify\.app$")


def nvidia_api_key_path() -> Path:
    return DATA_DIR / "nvidia-api-key"


def read_nvidia_api_key() -> str:
    env_value = os.getenv("ORBIT_NVIDIA_API_KEY", "").strip()
    if env_value:
        return env_value
    path = nvidia_api_key_path()
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def validate_local_ai_url(url: str = LOCAL_AI_URL) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError("ORBIT_LOCAL_AI_URL must remain an HTTP loopback URL")
    return url.rstrip("/")


def ensure_directories() -> None:
    for path in (DATA_DIR, LOG_DIR, MODEL_DIR, RUNTIME_DIR):
        path.mkdir(parents=True, exist_ok=True)


def ensure_agent_token() -> str:
    """Create the desktop-agent secret once, keeping it only on the local disk."""
    ensure_directories()
    if AGENT_TOKEN_PATH.exists():
        return AGENT_TOKEN_PATH.read_text(encoding="utf-8").strip()

    import secrets

    token = secrets.token_urlsafe(32)
    AGENT_TOKEN_PATH.write_text(token + "\n", encoding="utf-8")
    try:
        AGENT_TOKEN_PATH.chmod(0o600)
    except OSError:
        # Windows ACLs remain the operating-system boundary on Windows.
        pass
    return token


def read_agent_token() -> str:
    if not AGENT_TOKEN_PATH.exists():
        return ensure_agent_token()
    return AGENT_TOKEN_PATH.read_text(encoding="utf-8").strip()

