from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse


ROOT_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = ROOT_DIR.parent
_workspace_candidate = WORKSPACE_DIR.parent.parent
REPOSITORY_ROOT = (
    _workspace_candidate
    if (_workspace_candidate / "products").is_dir() and (_workspace_candidate / "research").is_dir()
    else WORKSPACE_DIR
)
LOCAL_DIR = Path(os.getenv("AIVYN_LOCAL_DIR", str(REPOSITORY_ROOT / "local"))).resolve()
DATA_DIR = Path(os.getenv("AIVYN_DATA_DIR", str(LOCAL_DIR / "data"))).resolve()
LOG_DIR = Path(os.getenv("AIVYN_LOG_DIR", str(LOCAL_DIR / "logs"))).resolve()
FRONTEND_DIR = Path(os.getenv("AIVYN_FRONTEND_DIR", str(WORKSPACE_DIR / "frontend")))
MODEL_DIR = Path(os.getenv("AIVYN_MODEL_DIR", str(LOCAL_DIR / "models"))).resolve()
RUNTIME_DIR = Path(os.getenv("AIVYN_RUNTIME_DIR", str(LOCAL_DIR / "runtime"))).resolve()

DB_PATH = Path(os.getenv("AIVYN_DB_PATH", str(DATA_DIR / "orbit.db"))).resolve()
AGENT_TOKEN_PATH = Path(os.getenv("AIVYN_AGENT_TOKEN_PATH", str(DATA_DIR / "agent-token"))).resolve()

PROTOCOL_VERSION = os.getenv("ORBIT_PROTOCOL_VERSION", "1")
HOST = os.getenv("ORBIT_HOST", "0.0.0.0")
PORT = int(os.getenv("ORBIT_PORT", "8765"))
PAIRING_TTL_SECONDS = int(os.getenv("ORBIT_PAIRING_TTL_SECONDS", "180"))
# A sessão tem uma validade fixa para limitar o impacto de um bearer token
# capturado. Reconexões não estendem o prazo; após a expiração, o dispositivo
# precisa fazer novo pareamento e aprovação.
SESSION_TTL_SECONDS = int(os.getenv("ORBIT_SESSION_TTL_SECONDS", "2592000"))
ACCOUNT_SESSION_TTL_SECONDS = int(os.getenv("AIVYN_ACCOUNT_SESSION_TTL_SECONDS", "2592000"))
AIVYN_TERMS_VERSION = os.getenv("AIVYN_TERMS_VERSION", "2026-12-14-draft").strip()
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
IDENTITY_OIDC_ISSUER = os.getenv("AIVYN_IDENTITY_OIDC_ISSUER", "").strip().rstrip("/")
IDENTITY_OIDC_CLIENT_ID = os.getenv("AIVYN_IDENTITY_OIDC_CLIENT_ID", "").strip()
IDENTITY_OIDC_CLIENT_SECRET = os.getenv("AIVYN_IDENTITY_OIDC_CLIENT_SECRET", "").strip()
IDENTITY_OIDC_CALLBACK_URI = os.getenv("AIVYN_IDENTITY_OIDC_CALLBACK_URI", "").strip()
IDENTITY_OIDC_SESSION_SECRET = os.getenv("AIVYN_IDENTITY_OIDC_SESSION_SECRET", "").strip()
IDENTITY_OIDC_APP_URL = os.getenv("AIVYN_IDENTITY_OIDC_APP_URL", "https://app.itsaivyn.com").strip().rstrip("/")
IDENTITY_OIDC_ENABLED = all(
    (
        IDENTITY_OIDC_ISSUER,
        IDENTITY_OIDC_CLIENT_ID,
        IDENTITY_OIDC_CLIENT_SECRET,
        IDENTITY_OIDC_CALLBACK_URI,
        IDENTITY_OIDC_SESSION_SECRET,
    )
)
LOCAL_AI_URL = os.getenv("ORBIT_LOCAL_AI_URL", "http://127.0.0.1:8000/v1").rstrip("/")
LOCAL_AI_MODEL = os.getenv(
    "ORBIT_LOCAL_AI_MODEL", "bartowski/Qwen_Qwen3.5-9B-GGUF"
)
NVIDIA_API_URL = os.getenv("ORBIT_NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
NVIDIA_MODEL = os.getenv("ORBIT_NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
FREE_PLAN_FIVE_HOUR_TOKEN_LIMIT = int(os.getenv("AIVYN_FREE_5H_TOKEN_LIMIT", "20000"))
FREE_PLAN_WEEKLY_TOKEN_LIMIT = int(os.getenv("AIVYN_FREE_WEEKLY_TOKEN_LIMIT", "100000"))


def allowed_origins() -> list[str]:
    raw = os.getenv(
        "AIVYN_ALLOWED_ORIGINS",
        "https://aivyn.netlify.app,https://itsaivyn.com,https://www.itsaivyn.com,https://app.itsaivyn.com,https://help.itsaivyn.com",
    )
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


def allowed_origin_regex() -> str:
    value = os.getenv("AIVYN_ALLOWED_ORIGIN_REGEX", r"^$").strip() or r"^$"
    if ENVIRONMENT != "development" and value != r"^$":
        raise RuntimeError(
            "AIVYN_ALLOWED_ORIGIN_REGEX must remain disabled outside development; list exact origins instead"
        )
    return value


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
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    AGENT_TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)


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

