from __future__ import annotations

import asyncio
import json
import logging
import re
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
from authlib.integrations.starlette_client import OAuth
from fastapi import FastAPI, Header, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders
from starlette.middleware.sessions import SessionMiddleware
from http.cookies import SimpleCookie

from integrations.local_ai.client import LocalAIUnavailable
from integrations.ai.router import UnifiedAI
from integrations.memory.store import OrbitMemoryStore, redact, seed_project_memory

from . import config, conversations, db, usage
from .auth import hash_password, normalize_email, validate_password, verify_password
from .desktop_commands import parse_desktop_command
from .system import KNOWN_APPS, snapshot as system_snapshot
from .protocol import (
    AIChatRequest,
    AccountLoginRequest,
    AccountSignupRequest,
    AgentActionResult,
    AgentDecision,
    AgentHeartbeat,
    AgentHello,
    AgentTelemetry,
    DesktopActionRequest,
    DesktopAuthCodeRequest,
    DesktopAuthExchangeRequest,
    MobileHello,
    MobileHeartbeat,
    MobilePairingResponse,
    MemoryFromConversationRequest,
)
from .security import (
    canonical_pairing_payload,
    constant_time_equal,
    device_id_from_public_key,
    normalize_public_key,
    public_key_json,
    verify_signature,
)
from .pairing_code import pairing_code_matches_hash
from .tls import certificate_fingerprint, ensure_certificate


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("aivyn.gateway")

ACCOUNT_SESSION_COOKIE = "aivyn_account_session"
OIDC_TICKET_COOKIE = "aivyn_oidc_ticket"

app = FastAPI(title="Aivyn Gateway", version="0.1.0", docs_url=None, redoc_url=None)
identity_oauth = OAuth()
if config.IDENTITY_OIDC_ENABLED:
    if config.ENVIRONMENT != "development" and not config.IDENTITY_OIDC_ISSUER.startswith("https://"):
        raise RuntimeError("AIVYN_IDENTITY_OIDC_ISSUER must use HTTPS outside development")
    if len(config.IDENTITY_OIDC_SESSION_SECRET) < 32:
        raise RuntimeError("AIVYN_IDENTITY_OIDC_SESSION_SECRET must contain at least 32 characters")
    app.add_middleware(
        SessionMiddleware,
        secret_key=config.IDENTITY_OIDC_SESSION_SECRET,
        session_cookie="aivyn_oidc_transaction",
        max_age=600,
        same_site="lax",
        https_only=config.ENVIRONMENT != "development",
    )
    identity_oauth.register(
        name="itsaivyn",
        client_id=config.IDENTITY_OIDC_CLIENT_ID,
        client_secret=config.IDENTITY_OIDC_CLIENT_SECRET,
        server_metadata_url=f"{config.IDENTITY_OIDC_ISSUER}/.well-known/openid-configuration",
        token_endpoint_auth_method="client_secret_basic",
        client_kwargs={
            "scope": "openid email profile",
            "code_challenge_method": "S256",
        },
    )
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.allowed_origins(),
    allow_origin_regex=config.allowed_origin_regex(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Aivyn-Device"],
)


@app.middleware("http")
async def bridge_account_session_cookie(request: Request, call_next):
    """Keep the legacy header contract while making browser sessions HttpOnly.

    Browser JavaScript cannot read the cookie.  Existing non-browser clients may
    continue sending an explicit bearer header, while browser requests inherit
    the cookie as an internal header only when no header was supplied.
    """
    cookie_token = request.cookies.get(ACCOUNT_SESSION_COOKIE)
    if cookie_token and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin", "").rstrip("/")
        if origin:
            allowed = origin.lower() in {item.lower() for item in config.allowed_origins()}
            if not allowed:
                try:
                    allowed = bool(re.fullmatch(config.allowed_origin_regex(), origin))
                except re.error:
                    allowed = False
            if not allowed:
                return JSONResponse(status_code=403, content={"detail": "origem não autorizada"})
    if cookie_token and not request.headers.get("authorization"):
        headers = MutableHeaders(scope=request.scope)
        headers["authorization"] = f"Bearer {cookie_token}"
    return await call_next(request)


ERROR_CODES = {
    400: "invalid_request",
    401: "authentication_required",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    422: "validation_error",
    429: "rate_limited",
    500: "server_error",
    503: "service_unavailable",
}
INTERNAL_DETAILS = {
    "active Aivyn account session required": "Faça login para continuar.",
    "authorized Aivyn session required": "Conecte um dispositivo autorizado para continuar.",
    "authorized ORBIT session required": "Conecte um dispositivo autorizado para continuar.",
    "account no longer exists": "Essa conta não está disponível.",
}


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or secrets.token_hex(8)


def _public_detail(status_code: int, detail: Any) -> str:
    if status_code >= 500:
        return "O serviço está temporariamente indisponível. Tente novamente em instantes."
    if isinstance(detail, str) and detail in INTERNAL_DETAILS:
        return INTERNAL_DETAILS[detail]
    return detail if isinstance(detail, str) else "Revise os dados enviados."


async def _verify_turnstile(token: str | None) -> None:
    """Validate Turnstile, allowing an explicit local-development bypass only."""
    secret = config.TURNSTILE_SECRET_KEY
    if not secret:
        if config.ENVIRONMENT == "development" and config.ALLOW_INSECURE_TURNSTILE:
            logger.warning("turnstile verification bypassed in explicit development mode")
            return
        raise HTTPException(status_code=503, detail="A verificação humana não está disponível agora.")
    if not token:
        raise HTTPException(status_code=400, detail="Conclua a verificação antes de continuar.")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": secret, "response": token},
            )
            if response.status_code >= 400:
                raise httpx.HTTPError(f"Turnstile returned HTTP {response.status_code}")
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("turnstile verification unavailable: %s", exc.__class__.__name__)
        raise HTTPException(status_code=503, detail="Não foi possível verificar agora. Tente novamente.") from exc

    if not payload.get("success"):
        raise HTTPException(status_code=400, detail="A verificação expirou ou não foi concluída. Tente novamente.")


def _error_response(request: Request, status_code: int, message: str, *, code: str | None = None, fields: list[dict[str, str]] | None = None) -> JSONResponse:
    request_id = _request_id(request)
    payload: dict[str, Any] = {
        "detail": message,
        "error": {"code": code or ERROR_CODES.get(status_code, "request_failed"), "message": message},
        "request_id": request_id,
    }
    if fields:
        payload["error"]["fields"] = fields
    response = JSONResponse(status_code=status_code, content=payload)
    response.headers["X-Request-ID"] = request_id
    return response


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    candidate = request.headers.get("x-request-id", "").strip()[:80]
    request.state.request_id = candidate if re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", candidate) else secrets.token_hex(8)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    if request.url.path.startswith("/api/"):
        route_name = getattr(request.scope.get("route"), "name", "unmatched")
        method = request.method if re.fullmatch(r"[A-Z]{1,12}", request.method) else "UNKNOWN"
        outcome = "completed" if response.status_code < 400 else "rejected"
        logger.info(
            "security api_access route=%s method=%s status=%s outcome=%s request_id=%s",
            route_name,
            method,
            response.status_code,
            outcome,
            request.state.request_id,
        )
    return response


@app.exception_handler(RequestValidationError)
async def request_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = []
    for item in exc.errors():
        location = ".".join(str(part) for part in item.get("loc", []) if part != "body") or "body"
        fields.append({"field": location, "message": "valor inválido"})
    return _error_response(request, 422, "Revise os dados enviados.", code="validation_error", fields=fields)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    status_code = int(exc.status_code)
    return _error_response(request, status_code, _public_detail(status_code, exc.detail))


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled request error request_id=%s error=%s", _request_id(request), exc.__class__.__name__)
    return _error_response(request, 500, "O serviço está temporariamente indisponível. Tente novamente em instantes.", code="server_error")
mobile_connections: dict[str, WebSocket] = {}
request_connections: dict[str, WebSocket] = {}
agent_connections: list[WebSocket] = []
agent_authenticated: set[int] = set()
agent_pairing_code_hashes: dict[int, str] = {}
agent_pairing_codes: dict[int, str] = {}
agent_client_ips: dict[int, str | None] = {}
agent_telemetry: dict[int, tuple[dict[str, Any], float]] = {}
agent_device_bindings: dict[int, set[str]] = {}
device_agent_bindings: dict[str, int] = {}
pairing_agent_bindings: dict[str, int] = {}
pending_agent_connections: set[int] = set()
pairing_code_failures: dict[str, tuple[int, float]] = {}
login_failures: dict[str, tuple[int, float]] = {}
mobile_sockets: set[int] = set()
action_waiters: dict[str, asyncio.Future[dict[str, Any]]] = {}
MAX_FRAME_BYTES = 64 * 1024
MAX_MOBILE_SOCKETS = 16
MAX_AGENT_SOCKETS = 2
MAX_PENDING_AGENT_SOCKETS = 4
MAX_PAIRING_CODE_FAILURES = 6
PAIRING_CODE_FAILURE_WINDOW_SECONDS = 600
AI_SEMAPHORE = asyncio.Semaphore(1)
_conversation_locks: dict[tuple[str, str], asyncio.Lock] = {}
_conversation_lock_users: dict[tuple[str, str], int] = {}
memory_stores: dict[str, OrbitMemoryStore] = {}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@asynccontextmanager
async def _serialize_conversation(user_id: str, conversation_id: str):
    key = (user_id, conversation_id)
    lock = _conversation_locks.setdefault(key, asyncio.Lock())
    _conversation_lock_users[key] = _conversation_lock_users.get(key, 0) + 1
    try:
        async with lock:
            yield
    finally:
        remaining = _conversation_lock_users.get(key, 1) - 1
        if remaining <= 0:
            _conversation_lock_users.pop(key, None)
            _conversation_locks.pop(key, None)
        else:
            _conversation_lock_users[key] = remaining


def _expires_at() -> str:
    return (_utc_now() + timedelta(seconds=config.PAIRING_TTL_SECONDS)).isoformat()


def _client_ip(websocket: WebSocket) -> str | None:
    return websocket.client.host if websocket.client else None


def _request_ip(request: Request) -> str | None:
    """Return the peer address; forwarded headers are never trusted for pairing."""
    return _direct_request_ip(request)


def _direct_request_ip(request: Request) -> str:
    """Return only the peer address; forwarded headers are not trusted here."""
    return request.client.host if request.client and request.client.host else "unknown"


def _validate_desktop_return_uri(return_uri: str, state: str) -> str:
    """Accept only the exact IPv4 loopback callback created by the Windows app."""
    if not state or len(state) < 16 or len(state) > 128:
        raise ValueError("invalid desktop callback state")
    if any(character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for character in state):
        raise ValueError("invalid desktop callback state")
    try:
        parsed = urlsplit(return_uri)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("invalid desktop callback URI") from exc
    query = parse_qs(parsed.query, keep_blank_values=True)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or not port
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or parsed.path != "/auth/callback/"
        or set(query) != {"state"}
        or query.get("state") != [state]
    ):
        raise ValueError("invalid desktop callback URI")
    return return_uri


def _login_rate_key(request: Request) -> str:
    return _direct_request_ip(request)


def _login_allowed(request: Request) -> bool:
    key = _login_rate_key(request)
    now = time.monotonic()
    failures, reset_at = login_failures.get(key, (0, now + config.LOGIN_RATE_WINDOW_SECONDS))
    if now >= reset_at:
        login_failures.pop(key, None)
        return True
    return failures < config.LOGIN_MAX_ATTEMPTS


def _record_login_failure(request: Request) -> None:
    key = _login_rate_key(request)
    now = time.monotonic()
    failures, reset_at = login_failures.get(key, (0, now + config.LOGIN_RATE_WINDOW_SECONDS))
    if now >= reset_at:
        failures, reset_at = 0, now + config.LOGIN_RATE_WINDOW_SECONDS
    login_failures[key] = (failures + 1, reset_at)


def _clear_login_failures(request: Request) -> None:
    login_failures.pop(_login_rate_key(request), None)


def _same_network(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return False
    if left == right:
        return True
    left_parts, right_parts = left.split("."), right.split(".")
    return len(left_parts) == len(right_parts) == 4 and left_parts[:3] == right_parts[:3]


def _latest_agent_snapshot(device_id: str | None = None) -> dict[str, Any] | None:
    now = time.monotonic()
    if device_id:
        agent_id = device_agent_bindings.get(device_id)
        if agent_id is None:
            return None
        item = agent_telemetry.get(agent_id)
        return item[0] if item and now - item[1] <= 15 else None
    fresh = [item for item in agent_telemetry.values() if now - item[1] <= 15]
    if not fresh:
        return None
    return max(fresh, key=lambda item: item[1])[0]


def _pairing_code_allowed(ip_address: str | None, code_hash: str | None) -> bool:
    """Check the user-facing PC code hash without persisting the code."""
    key = ip_address or "unknown"
    now = time.monotonic()
    failures, reset_at = pairing_code_failures.get(key, (0, now + PAIRING_CODE_FAILURE_WINDOW_SECONDS))
    if now >= reset_at:
        failures, reset_at = 0, now + PAIRING_CODE_FAILURE_WINDOW_SECONDS
    if failures >= MAX_PAIRING_CODE_FAILURES:
        return False
    accepted = any(pairing_code_matches_hash(code_hash or "", expected) for expected in agent_pairing_code_hashes.values())
    if accepted:
        pairing_code_failures.pop(key, None)
        return True
    pairing_code_failures[key] = (failures + 1, reset_at)
    return False


async def _send(websocket: WebSocket, payload: dict[str, Any]) -> bool:
    try:
        await websocket.send_json(payload)
        return True
    except (RuntimeError, WebSocketDisconnect):
        return False


async def _error(websocket: WebSocket, code: str, message: str) -> None:
    await _send(websocket, {"type": "error", "code": code, "message": message})


async def _broadcast_agent(payload: dict[str, Any]) -> None:
    dead: list[WebSocket] = []
    for websocket in list(agent_connections):
        if id(websocket) not in agent_authenticated:
            continue
        if not await _send(websocket, payload):
            dead.append(websocket)
    for websocket in dead:
        if websocket in agent_connections:
            agent_connections.remove(websocket)
        agent_authenticated.discard(id(websocket))


def _session_from_header(authorization: str | None) -> dict[str, Any] | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return db.refresh_session(authorization[7:].strip())


def _account_session_from_header(authorization: str | None) -> dict[str, Any] | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return db.validate_account_session(authorization[7:].strip())


def _set_account_session_cookie(response: Response, token: str, *, max_age: int | None = None) -> None:
    response.set_cookie(
        ACCOUNT_SESSION_COOKIE,
        token,
        max_age=max_age or config.ACCOUNT_SESSION_TTL_SECONDS,
        httponly=True,
        secure=config.ENVIRONMENT != "development",
        samesite="lax",
        path="/",
    )


def _delete_account_session_cookie(response: Response) -> None:
    response.delete_cookie(
        ACCOUNT_SESSION_COOKIE,
        secure=config.ENVIRONMENT != "development",
        httponly=True,
        samesite="lax",
        path="/",
    )


def _cookie_from_header(header: str | None, name: str) -> str:
    if not header:
        return ""
    cookies = SimpleCookie()
    try:
        cookies.load(header)
    except Exception:
        return ""
    morsel = cookies.get(name)
    return morsel.value if morsel is not None else ""


def _owned_user_id(principal: dict[str, Any] | None) -> str:
    user_id = principal.get("user_id") if principal else None
    if not user_id or db.get_user(user_id) is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    return str(user_id)


def _memory_preference(user_id: str) -> str:
    user = db.get_user(user_id)
    try:
        profile = json.loads((user or {}).get("profile_json") or "{}")
    except (TypeError, json.JSONDecodeError):
        profile = {}
    value = profile.get("memory_preference")
    return value if value in {"ask", "automatic", "never"} else "ask"


def _principal_from_header(
    authorization: str | None,
    requested_device_id: str | None = None,
) -> dict[str, Any] | None:
    device_session = _session_from_header(authorization)
    if device_session:
        return {"kind": "device", **device_session}
    account_session = _account_session_from_header(authorization)
    if account_session:
        principal = {"kind": "account", **account_session}
        if requested_device_id:
            device = db.get_device(requested_device_id)
            if (
                device is None
                or device.get("user_id") != account_session.get("user_id")
                or device.get("revoked_at")
            ):
                return None
            principal["device_id"] = requested_device_id
        return principal
    return None


async def _dispatch_desktop_action(*, action: str, device_id: str, process: str | None = None) -> dict[str, Any]:
    agent_id = device_agent_bindings.get(device_id)
    agent = next(
        (socket for socket in agent_connections if id(socket) == agent_id and id(socket) in agent_authenticated),
        None,
    )
    if agent is None:
        return {"ok": False, "state": "failed", "message": "O agente Windows não está conectado."}
    request_id = str(uuid.uuid4())
    loop = asyncio.get_running_loop()
    waiter: asyncio.Future[dict[str, Any]] = loop.create_future()
    action_waiters[request_id] = waiter
    try:
        sent = await _send(
            agent,
            {"type": "desktop_action", "request_id": request_id, "action": action, "process": process},
        )
        if not sent:
            return {"ok": False, "state": "failed", "message": "O agente Windows perdeu o canal."}
        try:
            return await asyncio.wait_for(waiter, timeout=8)
        except asyncio.TimeoutError:
            return {"ok": False, "state": "unknown", "message": "O agente Windows não respondeu a tempo."}
    finally:
        action_waiters.pop(request_id, None)


def _memory_store(user_id: str | None = None) -> OrbitMemoryStore:
    key = user_id or "legacy"
    expected_path = config.DATA_DIR / "orbit-memory.db"
    store = memory_stores.get(key)
    if store is None or store.path != expected_path:
        store = OrbitMemoryStore(expected_path)
        store.init()
        if key == "legacy":
            seed_project_memory(store)
        memory_stores[key] = store
    return store


def _origin_allowed(websocket: WebSocket, *, required: bool) -> bool:
    origin = websocket.headers.get("origin")
    if not origin:
        return not required
    host_header = websocket.headers.get("host", "")
    expected_hostname = host_header.rsplit(":", 1)[0].strip("[]").lower()
    parsed = urlsplit(origin)
    configured_origins = {origin.lower() for origin in config.allowed_origins()}
    configured = origin.rstrip("/").lower() in configured_origins
    netlify_origin = bool(parsed.hostname and parsed.hostname.lower().endswith(".netlify.app"))
    same_host = parsed.scheme.lower() == "https" and parsed.hostname and parsed.hostname.lower() == expected_hostname
    allowed = configured or (netlify_origin and parsed.scheme.lower() == "https") or same_host
    if not allowed:
        logger.warning("websocket origin rejected: origin=%s host=%s client=%s", origin, host_header, _client_ip(websocket))
    return bool(allowed)


async def _receive_json(websocket: WebSocket, *, timeout: float | None = None) -> dict[str, Any]:
    receiver = websocket.receive_text()
    raw = await asyncio.wait_for(receiver, timeout) if timeout else await receiver
    if len(raw.encode("utf-8")) > MAX_FRAME_BYTES:
        raise ValueError("message too large")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


@app.on_event("startup")
async def startup() -> None:
    config.ensure_directories()
    db.init_db()
    conversations.init_db()
    _memory_store()
    db.expire_old_pairings()
    config.ensure_agent_token()
    config.validate_local_ai_url()
    certificate, _ = ensure_certificate()
    logger.info(
        "Aivyn gateway ready on %s:%s; TLS SHA-256 %s",
        config.HOST,
        config.PORT,
        certificate_fingerprint(certificate),
    )


@app.get("/api/health")
async def health() -> dict[str, Any]:
    certificate, _ = ensure_certificate()
    return {
        "status": "ok",
        "service": "aivyn-gateway",
        "protocol": config.PROTOCOL_VERSION,
        "transport": "https+wss",
        "pairing_ttl_seconds": config.PAIRING_TTL_SECONDS,
        "tls_sha256_fingerprint": certificate_fingerprint(certificate),
    }


def _public_account(user: dict[str, Any]) -> dict[str, Any]:
    try:
        profile = json.loads(user.get("profile_json") or "{}")
    except (TypeError, json.JSONDecodeError):
        profile = {}
    return {
        "user_id": user["user_id"],
        "email": user["email"],
        "display_name": user["display_name"],
        "created_at": user["created_at"],
        "profile": profile,
    }


@app.post("/api/auth/signup")
async def account_signup(
    request: AccountSignupRequest,
    http_request: Request,
    response: Response,
) -> dict[str, Any]:
    logger.info("security account_signup outcome=attempt request_id=%s", _request_id(http_request))
    if config.ENVIRONMENT != "development":
        logger.warning("security account_signup outcome=unavailable request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=503, detail="A criação de contas AIvyn está indisponível até a confirmação de e-mail ser ativada.")
    if not request.terms_accepted:
        raise HTTPException(status_code=422, detail="Leia e aceite os termos do AIvyn antes de criar sua conta.")
    await _verify_turnstile(request.captcha_token)
    try:
        email = normalize_email(request.email)
        password = validate_password(request.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    first_name = " ".join((request.first_name or "").strip().split())
    last_name = " ".join((request.last_name or "").strip().split())
    display_name = " ".join(filter(None, (first_name, last_name))) or " ".join(request.display_name.strip().split())
    if not display_name:
        raise HTTPException(status_code=422, detail="Informe como a Vyn deve chamar você.")
    if not first_name:
        first_name = display_name.split(" ", 1)[0]
    profile: dict[str, Any] = {
        "first_name": first_name,
        "last_name": last_name or None,
        "locale": request.locale,
        "memory_preference": request.memory_preference,
        "account_terms_version": config.AIVYN_TERMS_VERSION,
        "account_terms_accepted_at": _utc_now().isoformat(),
    }
    if request.memory_preference not in {"ask", "automatic", "never"}:
        raise HTTPException(status_code=422, detail="Escolha uma preferência de memória válida.")
    if db.get_user_by_email(email):
        raise HTTPException(status_code=400, detail="Não foi possível criar essa conta com esse endereço.")
    user_id = f"usr_{secrets.token_urlsafe(18)}"
    try:
        user = db.create_user(
            user_id=user_id,
            email=email,
            display_name=display_name[:80],
            password_hash=hash_password(password),
            profile=profile,
        )
    except Exception as exc:
        logger.warning("security account_signup outcome=rejected error=%s request_id=%s", exc.__class__.__name__, _request_id(http_request))
        logger.warning("account creation rejected: %s", exc.__class__.__name__)
        raise HTTPException(status_code=400, detail="Não foi possível criar essa conta agora.") from exc
    token = db.issue_account_session(user_id=user_id, user_agent=http_request.headers.get("user-agent"))
    db.mark_audit_event(user_id=user_id, event="account_created")
    logger.info("security account_signup outcome=accepted request_id=%s", _request_id(http_request))
    _set_account_session_cookie(response, token)
    response.headers["Cache-Control"] = "no-store"
    payload = {"status": "created", "account": _public_account(user)}
    # The local fixture keeps the old response shape for existing integration
    # tests and non-browser clients. Production browser sessions use only the
    # HttpOnly cookie and never receive the bearer in JSON.
    if config.ENVIRONMENT == "development":
        payload["session_token"] = token
    return payload


@app.post("/api/auth/login")
async def account_login(
    request: AccountLoginRequest,
    http_request: Request,
    response: Response,
) -> dict[str, Any]:
    logger.info("security account_login outcome=attempt request_id=%s", _request_id(http_request))
    if not _login_allowed(http_request):
        logger.warning("security account_login outcome=rate_limited request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=429, detail="Muitas tentativas. Tente novamente em alguns minutos.")
    try:
        await _verify_turnstile(request.captcha_token)
    except HTTPException as exc:
        logger.warning("security account_login outcome=verification_rejected status=%s request_id=%s", exc.status_code, _request_id(http_request))
        raise
    try:
        email = normalize_email(request.email)
    except ValueError as exc:
        _record_login_failure(http_request)
        logger.warning("security account_login outcome=credentials_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.") from exc
    user = db.get_user_by_email(email)
    if not user or user.get("status") != "active" or not verify_password(request.password, user["password_hash"]):
        _record_login_failure(http_request)
        logger.warning("security account_login outcome=credentials_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
    _clear_login_failures(http_request)
    db.touch_user_login(user["user_id"])
    db.mark_audit_event(user_id=user["user_id"], event="account_login")
    logger.info("security account_login outcome=accepted request_id=%s", _request_id(http_request))
    token = db.issue_account_session(user_id=user["user_id"], user_agent=http_request.headers.get("user-agent"))
    _set_account_session_cookie(response, token)
    response.headers["Cache-Control"] = "no-store"
    payload = {"status": "ok", "account": _public_account(user)}
    if config.ENVIRONMENT == "development":
        payload["session_token"] = token
    return payload


def _identity_ui_redirect(
    error_code: str | None = None,
    desktop_flow: dict[str, str] | None = None,
    popup_state: str | None = None,
    popup_origin: str | None = None,
) -> RedirectResponse:
    if popup_state:
        origin = popup_origin if popup_origin in config.allowed_origins() else config.IDENTITY_OIDC_APP_URL
        target = f"{origin}/app/auth-popup.html"
        query = {"state": popup_state, "result": "error" if error_code else "complete"}
        if error_code:
            query["reason"] = error_code
        response = RedirectResponse(f"{target}?{urlencode(query)}", status_code=303)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
    target = f"{config.IDENTITY_OIDC_APP_URL}/app/"
    query: dict[str, str] = {}
    if error_code:
        query["auth_error"] = error_code
    if desktop_flow:
        query["desktop"] = "1"
        query["return_uri"] = desktop_flow["return_uri"]
    if query:
        target += "?" + urlencode(query)
    response = RedirectResponse(target, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/api/auth/itsaivyn/start")
async def start_itsaivyn_login(request: Request):
    logger.info("security identity_login outcome=attempt request_id=%s", _request_id(request))
    desktop_flow = None
    popup_state = None
    if request.query_params.get("desktop") == "1":
        try:
            return_uri = _validate_desktop_return_uri(
                request.query_params.get("return_uri", ""),
                request.query_params.get("state", ""),
            )
        except ValueError as exc:
            logger.warning("security identity_login outcome=invalid_desktop_return request_id=%s", _request_id(request))
            raise HTTPException(status_code=400, detail="retorno do app inválido") from exc
        desktop_flow = {
            "return_uri": return_uri,
            "state": request.query_params["state"],
        }
    elif request.query_params.get("popup") == "1":
        candidate = request.query_params.get("popup_state", "")
        popup_origin = request.query_params.get("popup_origin", "").rstrip("/")
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,96}", candidate) or popup_origin not in config.allowed_origins():
            raise HTTPException(status_code=400, detail="fluxo de entrada inválido")
        popup_state = candidate
        request.session["aivyn_popup_flow_state"] = popup_state
        request.session["aivyn_popup_origin"] = popup_origin

    if not config.IDENTITY_OIDC_ENABLED:
        logger.warning("security identity_login outcome=identity_unavailable request_id=%s", _request_id(request))
        return _identity_ui_redirect("unavailable", desktop_flow, popup_state, popup_origin if popup_state else None)
    if desktop_flow:
        request.session["aivyn_desktop_flow"] = desktop_flow
    try:
        return await identity_oauth.itsaivyn.authorize_redirect(
            request,
            config.IDENTITY_OIDC_CALLBACK_URI,
            **({"ui_mode": "popup"} if popup_state else {}),
        )
    except Exception as exc:
        logger.warning("security identity_login outcome=start_failed error=%s request_id=%s", exc.__class__.__name__, _request_id(request))
        logger.warning("identity authorization could not start: %s", exc.__class__.__name__)
        return _identity_ui_redirect("unavailable", desktop_flow, popup_state, popup_origin if popup_state else None)


@app.get("/api/auth/itsaivyn/callback")
async def finish_itsaivyn_login(request: Request):
    if not config.IDENTITY_OIDC_ENABLED:
        return _identity_ui_redirect("unavailable", desktop_flow, popup_state, popup_origin)
    desktop_flow = request.session.pop("aivyn_desktop_flow", None)
    popup_state = request.session.pop("aivyn_popup_flow_state", None)
    popup_origin = request.session.pop("aivyn_popup_origin", None)
    try:
        token = await identity_oauth.itsaivyn.authorize_access_token(request)
        claims = token.get("userinfo")
        if not claims:
            raise ValueError("validated identity claims missing")
        subject = claims.get("sub")
        issuer_claim = claims.get("iss")
        if (
            not isinstance(subject, str)
            or not subject
            or len(subject) > 255
            or issuer_claim != config.IDENTITY_OIDC_ISSUER
            or claims.get("email_verified") is not True
        ):
            raise ValueError("validated identity claims invalid")
        email = normalize_email(str(claims.get("email") or ""))
        display_name = " ".join(str(claims.get("name") or "").split())[:80]
        if not display_name:
            display_name = email.split("@", 1)[0]
        result = db.get_or_create_identity_user(
            issuer=config.IDENTITY_OIDC_ISSUER,
            subject=subject,
            email=email,
            display_name=display_name,
            password_hash=hash_password(secrets.token_urlsafe(64)),
            profile={
                "login_method": "itsaivyn_oidc",
                "memory_preference": "ask",
                "identity_email_verified": bool(claims.get("email_verified")),
            },
            allow_local_fixture_link=config.ENVIRONMENT == "development",
        )
        if result.get("status") == "email_conflict":
            return _identity_ui_redirect("account_conflict", desktop_flow, popup_state, popup_origin)
        if result.get("status") not in {"created", "existing", "linked_fixture"}:
            return _identity_ui_redirect("account_unavailable", desktop_flow, popup_state, popup_origin)
        user = result["user"]
        ticket = db.issue_oidc_login_ticket(user_id=user["user_id"])
        db.mark_audit_event(
            user_id=user["user_id"],
            event="itsaivyn_sso_login",
            metadata={"issuer": config.IDENTITY_OIDC_ISSUER, "created": result["status"] == "created", "local_fixture_link": result["status"] == "linked_fixture"},
        )
        response = _identity_ui_redirect(
            desktop_flow=desktop_flow,
            popup_state=popup_state,
            popup_origin=popup_origin,
        )
        response.set_cookie(
            OIDC_TICKET_COOKIE,
            ticket,
            max_age=90,
            httponly=True,
            secure=config.ENVIRONMENT != "development",
            samesite="lax",
            path="/api/auth/itsaivyn/session",
        )
        return response
    except Exception as exc:
        # The identity library validates state, nonce, issuer, audience,
        # expiration and the signed ID token. Never echo provider details.
        logger.warning("security identity_callback outcome=rejected error=%s request_id=%s", exc.__class__.__name__, _request_id(request))
        logger.warning("identity callback rejected: %s", exc.__class__.__name__)
        return _identity_ui_redirect("sign_in_failed", desktop_flow, popup_state, popup_origin)


@app.get("/api/auth/itsaivyn/session")
async def exchange_itsaivyn_login_ticket(request: Request):
    ticket = request.cookies.get("aivyn_oidc_ticket", "")
    exchanged = db.consume_oidc_login_ticket(
        ticket=ticket,
        user_agent=request.headers.get("user-agent"),
    )
    response = JSONResponse(
        status_code=200 if exchanged else 401,
        content=(
            {
                "status": "ok",
                "account": _public_account(exchanged["user"]),
            }
            if exchanged
            else {"detail": "Não foi possível concluir o acesso. Tente novamente."}
        ),
    )
    if exchanged:
        logger.info("security identity_ticket_exchange outcome=accepted request_id=%s", _request_id(request))
        _set_account_session_cookie(response, exchanged["session_token"])
    else:
        logger.warning("security identity_ticket_exchange outcome=rejected request_id=%s", _request_id(request))
    response.delete_cookie(
        OIDC_TICKET_COOKIE,
        path="/api/auth/itsaivyn/session",
        secure=config.ENVIRONMENT != "development",
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return response


@app.post("/api/auth/desktop/code")
async def issue_desktop_auth_code(
    request: DesktopAuthCodeRequest,
    http_request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    logger.info("security desktop_code_issue outcome=attempt request_id=%s", _request_id(http_request))
    session = _account_session_from_header(authorization)
    if session is None:
        logger.warning("security desktop_code_issue outcome=session_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    try:
        return_uri = _validate_desktop_return_uri(request.return_uri, request.state)
    except ValueError as exc:
        logger.warning("security desktop_code_issue outcome=return_uri_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=400, detail="retorno do app inválido") from exc
    issued = db.issue_desktop_auth_code(
        user_id=session["user_id"],
        account_session_hash=session["token_hash"],
        return_uri=return_uri,
        state=request.state,
    )
    if issued is None:
        logger.warning("security desktop_code_issue outcome=rate_limited request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=429, detail="Muitas tentativas de conectar o app. Tente novamente em instantes.")
    code, expires_at = issued
    db.mark_audit_event(user_id=session["user_id"], event="desktop_auth_code_issued")
    logger.info("security desktop_code_issue outcome=issued request_id=%s", _request_id(http_request))
    return {
        "status": "issued",
        "code": code,
        "expires_at": expires_at,
        "return_uri": return_uri,
    }


@app.post("/api/auth/desktop/exchange")
async def exchange_desktop_auth_code(
    request: DesktopAuthExchangeRequest,
    http_request: Request,
) -> dict[str, Any]:
    logger.info("security desktop_code_exchange outcome=attempt request_id=%s", _request_id(http_request))
    try:
        return_uri = _validate_desktop_return_uri(request.return_uri, request.state)
    except ValueError as exc:
        logger.warning("security desktop_code_exchange outcome=return_uri_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=400, detail="retorno do app inválido") from exc
    exchanged = db.exchange_desktop_auth_code(
        code=request.code,
        return_uri=return_uri,
        state=request.state,
        user_agent=http_request.headers.get("user-agent"),
    )
    if exchanged is None:
        logger.warning("security desktop_code_exchange outcome=code_rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="código de login do app inválido ou expirado")
    user = exchanged["user"]
    db.mark_audit_event(user_id=user["user_id"], event="desktop_auth_code_exchanged")
    logger.info("security desktop_code_exchange outcome=accepted request_id=%s", _request_id(http_request))
    return {
        "status": "ok",
        "account": _public_account(user),
        "session_token": exchanged["session_token"],
        "expires_at": exchanged["expires_at"],
    }


@app.get("/api/auth/me")
async def account_me(
    response: Response,
    http_request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    session = _account_session_from_header(authorization)
    if session is None:
        logger.warning("security account_session_check outcome=rejected request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    user = db.get_user(session["user_id"])
    if user is None:
        logger.warning("security account_session_check outcome=account_missing request_id=%s", _request_id(http_request))
        raise HTTPException(status_code=401, detail="account no longer exists")
    if response is not None:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return {"account": _public_account(user), "expires_at": session["expires_at"]}


@app.post("/api/auth/logout")
async def account_logout(
    response: Response,
    http_request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    logger.info("security account_logout outcome=attempt request_id=%s", _request_id(http_request))
    token = authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else ""
    session = db.validate_account_session(token) if token else None
    if token:
        db.revoke_account_session(token)
    if session:
        db.mark_audit_event(user_id=session["user_id"], event="account_logout")
        logger.info("security account_logout outcome=revoked request_id=%s", _request_id(http_request))
    else:
        logger.warning("security account_logout outcome=session_not_active request_id=%s", _request_id(http_request))
    if response is not None:
        _delete_account_session_cookie(response)
        response.headers["Cache-Control"] = "no-store"
    return {"status": "logged_out"}


@app.get("/api/devices")
async def user_devices(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    account = _account_session_from_header(authorization)
    if account is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    return {"devices": db.list_user_devices(account["user_id"])}


@app.get("/api/pairing/discover")
async def discover_pairing_code(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Return a live PC code to an authenticated account on the same network."""
    if _account_session_from_header(authorization) is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    requester_ip = _request_ip(request)
    for agent_id, pairing_code in list(agent_pairing_codes.items()):
        if _same_network(requester_ip, agent_client_ips.get(agent_id)):
            return {
                "available": True,
                "same_network": True,
                "pairing_code": pairing_code,
                "expires_in_seconds": config.PAIRING_TTL_SECONDS,
            }
    return {
        "available": False,
        "same_network": False,
        "message": "Nenhum Aivyn aberto foi encontrado nesta rede.",
    }


@app.get("/api/ai/status")
async def ai_status(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    return await asyncio.to_thread(
        UnifiedAI(_memory_store(user_id), user_id).status
    )


@app.get("/api/ai/usage")
async def ai_usage(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    return await asyncio.to_thread(usage.snapshot, user_id)


def _reserve_token_bound(messages: list[dict[str, str]], max_tokens: int) -> int:
    # Byte count is a conservative bound for byte-level tokenizers. Add space
    # for message framing and the server-owned system instruction.
    prompt_bound = sum(len(str(message.get("content") or "").encode("utf-8")) + 24 for message in messages)
    return max(1, prompt_bound + 512 + max_tokens)


def _reported_token_total(result: dict[str, Any], fallback: int) -> tuple[int, bool]:
    reported = result.get("usage")
    if isinstance(reported, dict):
        total = reported.get("total_tokens")
        prompt = reported.get("prompt_tokens", reported.get("input_tokens"))
        completion = reported.get("completion_tokens", reported.get("output_tokens"))
        if isinstance(total, int) and not isinstance(total, bool) and total >= 0:
            return total, False
        if all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in (prompt, completion)):
            return prompt + completion, False
    return fallback, True


async def _process_ai_chat(request: AIChatRequest, principal: dict[str, Any], user_id: str) -> dict[str, Any]:
    safe_message = redact(request.message).strip()
    safe_attachments = [
        {
            "name": item.name,
            "media_type": item.media_type,
            "size_bytes": item.size_bytes,
        }
        for item in request.attachments
    ]
    try:
        conversation_id, server_messages = conversations.begin_turn(
            user_id=user_id,
            conversation_id=request.conversation_id,
            message_id=request.message_id,
            content=safe_message,
            attachments=safe_attachments,
            local_context_approved=request.local_context_approved,
        )
    except conversations.TurnAlreadyExists as exc:
        if exc.response is not None:
            return exc.response
        raise HTTPException(status_code=409, detail="Esta mensagem já está em processamento ou não foi concluída. Ela não será repetida automaticamente.") from exc
    except conversations.ConversationNotFound as exc:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.") from exc

    latest_user = safe_message
    desktop_command = parse_desktop_command(latest_user)
    preference = _memory_preference(user_id)
    memory = _memory_store(user_id)
    if desktop_command:
        if not principal.get("device_id"):
            conversations.fail_turn(user_id=user_id, message_id=request.message_id)
            raise HTTPException(status_code=409, detail="Conecte um PC antes de pedir uma ação local.")
        try:
            result = await _dispatch_desktop_action(device_id=principal["device_id"], **desktop_command)
        except Exception:
            conversations.fail_turn(user_id=user_id, message_id=request.message_id)
            raise
        content = result.get("message", "Ação não confirmada pelo computador.")
        if not result.get("ok"):
            content = f"Ainda não tenho confirmação de que a ação foi concluída: {content}"
        response = {
            "status": "ok",
            "conversation_id": conversation_id,
            "message_id": request.message_id,
            "content": content,
            "provider": "orbit-action",
            "action": desktop_command["action"],
            "action_ok": bool(result.get("ok")),
            "delivery_state": result.get("state", "complete"),
            "device_id": principal.get("device_id"),
        }
        if not conversations.complete_turn(
            user_id=user_id,
            conversation_id=conversation_id,
            message_id=request.message_id,
            assistant_content=content,
            response=response,
            message_state=result.get("state", "complete"),
        ):
            raise HTTPException(status_code=409, detail="A conversa foi apagada antes de concluir a resposta.")
        return response
    reservation_id = ""
    reserved_tokens = _reserve_token_bound(server_messages, request.max_tokens)
    try:
        reservation_id = await asyncio.to_thread(usage.reserve, user_id, reserved_tokens)
        async with AI_SEMAPHORE:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    UnifiedAI(memory, user_id).chat,
                    server_messages,
                    request.max_tokens,
                    preference != "never",
                ),
                timeout=125,
            )
        actual_tokens, estimated = _reported_token_total(result, reserved_tokens)
        await asyncio.to_thread(usage.settle, reservation_id, actual_tokens, estimated=estimated)
        reservation_id = ""
    except usage.QuotaExceeded as exc:
        conversations.fail_turn(user_id=user_id, message_id=request.message_id)
        raise HTTPException(status_code=429, detail=exc.as_detail()) from exc
    except LocalAIUnavailable as exc:
        if reservation_id:
            await asyncio.to_thread(usage.release, reservation_id)
        conversations.fail_turn(user_id=user_id, message_id=request.message_id)
        raise HTTPException(status_code=503, detail=f"local Qwen server unavailable: {exc}") from exc
    except Exception:
        if reservation_id:
            await asyncio.to_thread(usage.release, reservation_id)
        conversations.fail_turn(user_id=user_id, message_id=request.message_id)
        raise
    content = redact(str(result.get("content") or "Vyn não retornou uma resposta."))
    response = {
        "status": "ok",
        "conversation_id": conversation_id,
        "message_id": request.message_id,
        "content": content,
        "provider": result.get("provider"),
        "fallback": bool(result.get("fallback")),
        "memory_used": bool(result.get("memory_used")) and preference != "never",
        "token_usage": {"total_tokens": actual_tokens, "estimated": estimated},
        "device_id": principal.get("device_id"),
    }
    if not conversations.complete_turn(
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=request.message_id,
        assistant_content=content,
        response=response,
    ):
        raise HTTPException(status_code=409, detail="A conversa foi apagada antes de concluir a resposta.")
    return response


@app.post("/api/ai/chat")
async def ai_chat(
    request: AIChatRequest,
    authorization: str | None = Header(default=None),
    requested_device_id: str | None = Header(default=None, alias="X-Aivyn-Device"),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization, requested_device_id)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    if request.conversation_id is None:
        return await _process_ai_chat(request, principal, user_id)
    async with _serialize_conversation(user_id, request.conversation_id):
        return await _process_ai_chat(request, principal, user_id)


@app.get("/api/conversations")
async def conversations_list(
    limit: int = Query(default=50, ge=1, le=100),
    before_updated_at: str | None = Query(default=None, min_length=1, max_length=64),
    before_conversation_id: str | None = Query(default=None, min_length=36, max_length=36),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    if bool(before_updated_at) != bool(before_conversation_id):
        raise HTTPException(status_code=422, detail="Cursor do histórico incompleto.")
    try:
        normalized_before_id = str(uuid.UUID(before_conversation_id)) if before_conversation_id else None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Cursor do histórico inválido.") from exc
    entries, has_more = await asyncio.to_thread(
        conversations.list_conversations,
        user_id=user_id,
        limit=limit,
        before_updated_at=before_updated_at,
        before_conversation_id=normalized_before_id,
    )
    return {"conversations": entries, "has_more": has_more}


@app.get("/api/conversations/by-message/{message_id}")
async def conversation_message_status(
    message_id: str,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    try:
        normalized_id = str(uuid.UUID(message_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.") from exc
    result = await asyncio.to_thread(conversations.find_message, user_id=user_id, message_id=normalized_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    return result


@app.post("/api/conversations/{conversation_id}/branch")
async def conversation_branch(
    conversation_id: str,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    try:
        normalized_id = str(uuid.UUID(conversation_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.") from exc
    async with _serialize_conversation(user_id, normalized_id):
        result = await asyncio.to_thread(
            conversations.create_branch,
            user_id=user_id,
            conversation_id=normalized_id,
        )
    if result is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return result


@app.get("/api/conversations/{conversation_id}")
async def conversation_detail(
    conversation_id: str,
    before: str | None = Query(default=None, min_length=36, max_length=36),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    try:
        normalized_id = str(uuid.UUID(conversation_id))
        normalized_before = str(uuid.UUID(before)) if before else None
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.") from exc
    result = await asyncio.to_thread(conversations.get_conversation, user_id=user_id, conversation_id=normalized_id, before_message_id=normalized_before)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return result


@app.delete("/api/conversations/{conversation_id}")
async def conversation_delete(
    conversation_id: str,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    try:
        normalized_id = str(uuid.UUID(conversation_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.") from exc
    deleted = await asyncio.to_thread(conversations.delete_conversation, user_id=user_id, conversation_id=normalized_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return {"status": "deleted", "conversation_id": normalized_id}


@app.get("/api/memory/status")
async def memory_status(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    return await asyncio.to_thread(_memory_store(user_id).status, user_id)


@app.get("/api/memory")
async def memory_list(
    limit: int = Query(default=50, ge=1, le=100),
    before_id: int | None = Query(default=None, ge=1),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    store = _memory_store(user_id)
    rows = await asyncio.to_thread(store.list_entries, user_id, limit=limit + 1, before_id=before_id)
    has_more = len(rows) > limit
    entries = rows[:limit]
    status = await asyncio.to_thread(store.status, user_id)
    return {"entries": entries, "has_more": has_more, "pending_entries": status["pending_entries"], "confirmed_entries": status["confirmed_entries"], "preference": _memory_preference(user_id)}


@app.post("/api/memory/from-conversation")
async def memory_from_conversation(
    request: MemoryFromConversationRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    if _memory_preference(user_id) == "never":
        raise HTTPException(status_code=409, detail="A preferência desta conta não permite salvar memórias pessoais.")
    try:
        conversation_id = str(uuid.UUID(request.conversation_id))
        message_id = str(uuid.UUID(request.message_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Revise os dados enviados.") from exc
    message = await asyncio.to_thread(
        conversations.get_message,
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=message_id,
    )
    if message is None:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    store = _memory_store(user_id)
    record_key = f"chat-message:{user_id}:{message_id}"
    memory_id = await asyncio.to_thread(
        store.remember,
        message["content"],
        user_id=user_id,
        role="user",
        source="aivyn-chat-confirmed",
        metadata={"conversation_id": conversation_id, "message_id": message_id},
        record_key=record_key,
        consented=True,
    )
    return {"status": "saved", "memory_id": memory_id or await asyncio.to_thread(store.id_for_record_key, record_key)}


@app.post("/api/memory/{memory_id}/confirm")
async def memory_confirm(memory_id: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    if _memory_preference(user_id) == "never":
        raise HTTPException(status_code=409, detail="A preferência desta conta não permite salvar memórias pessoais.")
    store = _memory_store(user_id)
    if not await asyncio.to_thread(store.confirm, memory_id, user_id):
        raise HTTPException(status_code=404, detail="Memória não encontrada ou já confirmada.")
    return {"status": "confirmed", "memory_id": memory_id}


@app.delete("/api/memory/{memory_id}")
async def memory_delete(memory_id: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    user_id = _owned_user_id(principal)
    if not await asyncio.to_thread(_memory_store(user_id).delete, memory_id, user_id):
        raise HTTPException(status_code=404, detail="Memória não encontrada.")
    return {"status": "deleted", "memory_id": memory_id}


@app.get("/api/system/overview")
async def system_overview(
    authorization: str | None = Header(default=None),
    requested_device_id: str | None = Header(default=None, alias="X-Aivyn-Device"),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization, requested_device_id)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    snapshot = _latest_agent_snapshot(principal.get("device_id"))
    if snapshot is not None:
        return snapshot
    return {
        "status": "unavailable",
        "source": "desktop-agent",
        "message": "O agente Windows ainda não enviou uma leitura.",
        "host": "Windows PC",
        "os": "indisponível",
        "cpu": {"used_percent": None, "name": "CPU"},
        "memory": {"used_percent": None, "total_gb": None, "available_gb": None},
        "gpu": {"name": None, "used_percent": None},
        "disk": {"drive": None, "free_gb": None, "total_gb": None},
        "apps": [],
        "app_catalog": [],
        "spotify": {"available": False, "is_playing": False},
    }


@app.get("/api/session/me")
async def session_me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    session = _session_from_header(authorization)
    if session is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    return {
        "device_id": session["device_id"],
        "device_name": session["device_name"],
        "platform": session["platform"],
        "expires_at": session["expires_at"],
        "user_id": session.get("user_id"),
    }


@app.post("/api/desktop/action")
async def desktop_action(request: DesktopActionRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    device_id = request.device_id or principal.get("device_id")
    if not device_id:
        raise HTTPException(status_code=409, detail="Nenhum PC foi conectado a esta conta.")
    device = db.get_device(device_id)
    same_bound_device = principal.get("kind") != "device" or device_id == principal.get("device_id")
    if not device or not same_bound_device or device.get("user_id") != principal.get("user_id"):
        raise HTTPException(status_code=403, detail="Este dispositivo não pertence a esta conta.")
    if device.get("revoked_at") or not device.get("approved_at"):
        raise HTTPException(status_code=403, detail="Este dispositivo não está disponível para esta conta.")
    process = None
    if request.action in {"focus_app", "open_app", "close_app", "minimize_app"}:
        process = (request.process or "").strip().lower()
        if process not in KNOWN_APPS:
            raise HTTPException(status_code=400, detail="processo não permitido")
    result = await _dispatch_desktop_action(action=request.action, device_id=device_id, process=process)
    if not result.get("ok"):
        raise HTTPException(status_code=503, detail=result.get("message", "ação não executada"))
    return {"status": "ok", "action": request.action, "message": result["message"]}


@app.post("/api/session/revoke")
async def revoke_session(authorization: str | None = Header(default=None)) -> dict[str, str]:
    session = _session_from_header(authorization)
    if session is None:
        raise HTTPException(status_code=401, detail="authorized ORBIT session required")
    db.revoke_device(session["device_id"])
    return {"status": "revoked", "device_id": session["device_id"]}


@app.websocket("/ws/mobile")
async def mobile_socket(websocket: WebSocket) -> None:
    if not _origin_allowed(websocket, required=True) or len(mobile_sockets) >= MAX_MOBILE_SOCKETS:
        logger.warning("mobile websocket rejected: origin=%s host=%s client=%s", websocket.headers.get("origin"), websocket.headers.get("host"), _client_ip(websocket))
        await websocket.close(code=1008)
        return
    await websocket.accept()
    logger.info("mobile websocket accepted: client=%s origin=%s", _client_ip(websocket), websocket.headers.get("origin"))
    mobile_sockets.add(id(websocket))
    ip_address = _client_ip(websocket)
    device_id: str | None = None
    account_user_id: str | None = None
    authorized = False
    mobile_session_token: str | None = None
    account_cookie_token = _cookie_from_header(
        websocket.headers.get("cookie"), ACCOUNT_SESSION_COOKIE
    )
    try:
        while True:
            message = await _receive_json(websocket, timeout=15 if device_id is None else None)
            message_type = message.get("type") if isinstance(message, dict) else None
            if device_id is None:
                if message_type != "hello":
                    await _error(websocket, "hello_required", "send hello before other messages")
                    continue
                try:
                    hello = MobileHello.model_validate(message)
                    normalized_key = normalize_public_key(hello.public_key)
                    device_id = device_id_from_public_key(normalized_key)
                except Exception:
                    await _error(websocket, "invalid_hello", "invalid device identity or hello payload")
                    continue
                if hello.protocol != config.PROTOCOL_VERSION:
                    await _error(websocket, "protocol_mismatch", "unsupported ORBIT protocol version")
                    await websocket.close(code=1002)
                    return
                account_session = None
                account_session_token = hello.account_session_token or account_cookie_token
                if account_session_token:
                    account_session = db.validate_account_session(account_session_token)
                    if account_session is None:
                        await _error(websocket, "account_session_invalid", "a conta Aivyn não está mais conectada")
                        await websocket.close(code=1008)
                        return
                account_user_id = account_session["user_id"] if account_session else None
                if not hello.session_token and not _pairing_code_allowed(ip_address, hello.pairing_code_hash):
                    await _error(
                        websocket,
                        "pairing_code_required",
                        "digite o código exibido pelo ORBIT no computador",
                    )
                    await websocket.close(code=1008)
                    return

                key_json = public_key_json(normalized_key)
                existing = db.get_device(device_id)
                if existing and existing["public_key_json"] != key_json:
                    await _error(websocket, "identity_conflict", "device identity does not match its stored key")
                    await websocket.close(code=1008)
                    return
                if existing and existing["revoked_at"]:
                    await _error(websocket, "device_revoked", "this device has been revoked")
                    await websocket.close(code=1008)
                    return
                if existing and existing.get("user_id") and existing["user_id"] != account_user_id:
                    await _error(websocket, "device_owner_conflict", "este dispositivo já pertence a outra conta")
                    await websocket.close(code=1008)
                    return
                db.upsert_device(
                    device_id=device_id,
                    user_id=account_user_id,
                    device_name=hello.device_name,
                    platform=hello.platform,
                    public_key_json_value=key_json,
                )
                db.mark_event(device_id=device_id, event="mobile_connected", ip_address=ip_address)
                if hello.session_token:
                    resumed = db.refresh_session(hello.session_token)
                    if resumed is None or resumed["device_id"] != device_id or (
                        account_user_id and resumed.get("user_id") != account_user_id
                    ):
                        await _error(websocket, "session_invalid", "the supplied session is no longer valid")
                        await websocket.close(code=1008)
                        return
                    mobile_connections[device_id] = websocket
                    authorized = True
                    mobile_session_token = hello.session_token
                    await _send(
                        websocket,
                        {
                            "type": "session_authorized",
                            "device_id": device_id,
                            "session_token": hello.session_token,
                            "expires_in_seconds": config.SESSION_TTL_SECONDS,
                            "reused_approval": True,
                        },
                    )
                    continue
                db.expire_old_pairings()
                active_pairing = db.get_active_pairing(device_id)
                if active_pairing:
                    if active_pairing["status"] == "pending_approval":
                        request_connections[active_pairing["request_id"]] = websocket
                        mobile_connections[device_id] = websocket
                        await _send(
                            websocket,
                            {
                                "type": "pairing_pending",
                                "request_id": active_pairing["request_id"],
                                "device_id": device_id,
                                "message": "reconnected to the existing approval request",
                            },
                        )
                        continue
                    db.set_pairing_status(active_pairing["request_id"], "superseded")
                if db.count_active_pairings(ip_address=ip_address) >= 4:
                    await _error(websocket, "pairing_rate_limited", "too many active pairing requests from this network")
                    await websocket.close(code=1013)
                    return
                trusted = bool(existing and existing["approved_at"])
                request_id = str(uuid.uuid4())
                challenge = secrets.token_urlsafe(32)
                db.create_pairing(
                    request_id=request_id,
                    user_id=account_user_id,
                    device_id=device_id,
                    device_name=hello.device_name,
                    platform=hello.platform,
                    public_key_json_value=key_json,
                    client_nonce=hello.client_nonce,
                    ip_address=ip_address,
                    challenge=challenge,
                    trusted_device=trusted,
                    expires_at=_expires_at(),
                )
                matching_agent = next(
                    (
                        candidate_id
                        for candidate_id, code_hash in agent_pairing_code_hashes.items()
                        if code_hash == (hello.pairing_code_hash or "")
                    ),
                    None,
                )
                if matching_agent is not None:
                    pairing_agent_bindings[request_id] = matching_agent
                request_connections[request_id] = websocket
                mobile_connections[device_id] = websocket
                await _send(
                    websocket,
                    {
                        "type": "pairing_challenge",
                        "request_id": request_id,
                        "device_id": device_id,
                        "challenge": challenge,
                        "expires_in_seconds": config.PAIRING_TTL_SECONDS,
                        "known_device": trusted,
                    },
                )
                continue

            if message_type == "pairing_response":
                try:
                    response = MobilePairingResponse.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_pairing_response", "invalid pairing response")
                    continue
                pairing = db.get_pairing(response.request_id)
                if pairing is None or request_connections.get(response.request_id) is not websocket:
                    await _error(websocket, "unknown_request", "pairing request is no longer active")
                    continue
                if pairing["status"] != "awaiting_signature":
                    await _error(websocket, "replayed_request", "pairing request has already been used")
                    continue
                if datetime.fromisoformat(pairing["expires_at"]) <= _utc_now():
                    db.set_pairing_status(response.request_id, "expired")
                    await _error(websocket, "pairing_expired", "pairing request expired")
                    continue
                payload = canonical_pairing_payload(
                    challenge=pairing["challenge"],
                    device_id=pairing["device_id"],
                    device_name=pairing["device_name"],
                    platform=pairing["platform"],
                    client_nonce=pairing["client_nonce"],
                )
                if not verify_signature(
                    public_jwk=json.loads(pairing["public_key_json"]),
                    signature_b64=response.signature,
                    payload=payload,
                ):
                    db.set_pairing_status(response.request_id, "invalid_signature")
                    await _error(websocket, "invalid_signature", "device proof could not be verified")
                    continue
                if pairing["trusted_device"]:
                    db.set_pairing_status(response.request_id, "authorized")
                    token = db.issue_session(pairing["device_id"])
                    if pairing_agent_bindings.get(response.request_id) is not None:
                        agent_id = pairing_agent_bindings[response.request_id]
                        device_agent_bindings[pairing["device_id"]] = agent_id
                        agent_device_bindings.setdefault(agent_id, set()).add(pairing["device_id"])
                    authorized = True
                    mobile_session_token = token
                    await _send(
                        websocket,
                        {
                            "type": "session_authorized",
                            "device_id": pairing["device_id"],
                            "session_token": token,
                            "expires_in_seconds": config.SESSION_TTL_SECONDS,
                            "reused_approval": True,
                        },
                    )
                else:
                    db.set_pairing_status(response.request_id, "pending_approval")
                    await _send(
                        websocket,
                        {
                            "type": "pairing_pending",
                            "request_id": response.request_id,
                            "device_id": pairing["device_id"],
                            "message": "waiting for approval on the ORBIT desktop agent",
                        },
                    )
                    await _broadcast_agent(
                        {
                            "type": "pairing_request",
                            "request_id": response.request_id,
                            "device_id": pairing["device_id"],
                            "device_name": pairing["device_name"],
                            "platform": pairing["platform"],
                            "ip_address": pairing["ip_address"],
                            "expires_at": pairing["expires_at"],
                        }
                    )
                continue

            if message_type == "heartbeat":
                try:
                    heartbeat = MobileHeartbeat.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_heartbeat", "invalid heartbeat")
                    continue
                refreshed_session = None
                if authorized:
                    if heartbeat.session_token != mobile_session_token:
                        refreshed_session = None
                    else:
                        refreshed_session = db.refresh_session(mobile_session_token or "")
                elif heartbeat.session_token:
                    candidate = db.refresh_session(heartbeat.session_token)
                    if candidate and candidate["device_id"] == device_id:
                        authorized = True
                        mobile_session_token = heartbeat.session_token
                        refreshed_session = candidate
                if authorized and refreshed_session is None:
                    await _send(websocket, {"type": "session_revoked"})
                    await websocket.close(code=1008)
                    return
                await _send(
                    websocket,
                    {
                        "type": "heartbeat_ack",
                        "authorized": authorized,
                        "expires_at": refreshed_session["expires_at"] if refreshed_session else None,
                    },
                )
                continue
            await _error(websocket, "unsupported_message", "unsupported mobile message")
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        mobile_sockets.discard(id(websocket))
        if device_id and mobile_connections.get(device_id) is websocket:
            mobile_connections.pop(device_id, None)
        for request_id, current in list(request_connections.items()):
            if current is websocket:
                request_connections.pop(request_id, None)
        for request_id, current in list(pairing_agent_bindings.items()):
            if current == id(websocket):
                pairing_agent_bindings.pop(request_id, None)
        if device_id:
            db.mark_event(device_id=device_id, event="mobile_disconnected", ip_address=ip_address)


@app.websocket("/ws/agent")
async def agent_socket(websocket: WebSocket) -> None:
    if (
        not _origin_allowed(websocket, required=False)
        or len(agent_connections) >= MAX_AGENT_SOCKETS
        or len(pending_agent_connections) >= MAX_PENDING_AGENT_SOCKETS
    ):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    agent_connections.append(websocket)
    pending_agent_connections.add(id(websocket))
    authenticated = False
    try:
        while True:
            message = await _receive_json(websocket, timeout=15 if not authenticated else None)
            message_type = message.get("type") if isinstance(message, dict) else None
            if not authenticated:
                if message_type != "agent_hello":
                    await _error(websocket, "agent_hello_required", "desktop agent hello required")
                    await websocket.close(code=1008)
                    return
                try:
                    hello = AgentHello.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_agent_hello", "invalid desktop agent hello")
                    await websocket.close(code=1008)
                    return
                if hello.protocol != config.PROTOCOL_VERSION or not constant_time_equal(
                    hello.token, config.read_agent_token()
                ):
                    await _error(websocket, "agent_auth_failed", "desktop agent authentication failed")
                    await websocket.close(code=1008)
                    return
                authenticated = True
                agent_authenticated.add(id(websocket))
                pending_agent_connections.discard(id(websocket))
                agent_pairing_code_hashes[id(websocket)] = hello.pairing_code_hash
                if hello.pairing_code:
                    agent_pairing_codes[id(websocket)] = hello.pairing_code
                agent_client_ips[id(websocket)] = _client_ip(websocket)
                await _send(websocket, {"type": "agent_ready", "protocol": config.PROTOCOL_VERSION})
                for pairing in db.list_pending_pairings():
                    await _send(
                        websocket,
                        {
                            "type": "pairing_request",
                            "request_id": pairing["request_id"],
                            "device_id": pairing["device_id"],
                            "device_name": pairing["device_name"],
                            "platform": pairing["platform"],
                            "ip_address": pairing["ip_address"],
                            "expires_at": pairing["expires_at"],
                        },
                    )
                continue

            if message_type == "heartbeat":
                try:
                    AgentHeartbeat.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_heartbeat", "invalid heartbeat")
                    continue
                await _send(websocket, {"type": "heartbeat_ack"})
                continue
            if message_type == "agent_telemetry":
                try:
                    telemetry = AgentTelemetry.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_agent_telemetry", "invalid desktop telemetry")
                    continue
                agent_telemetry[id(websocket)] = (telemetry.snapshot, time.monotonic())
                continue
            if message_type == "action_result":
                try:
                    result = AgentActionResult.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_action_result", "invalid desktop action result")
                    continue
                waiter = action_waiters.get(result.request_id)
                if waiter and not waiter.done():
                    waiter.set_result(result.model_dump())
                continue
            if message_type == "pairing_decision":
                try:
                    decision = AgentDecision.model_validate(message)
                except Exception:
                    await _error(websocket, "invalid_decision", "invalid pairing decision")
                    continue
                pairing = db.get_pairing(decision.request_id)
                if pairing is None or pairing["status"] != "pending_approval":
                    await _error(websocket, "stale_request", "pairing request is not pending")
                    continue
                if datetime.fromisoformat(pairing["expires_at"]) <= _utc_now():
                    db.set_pairing_status(decision.request_id, "expired")
                    await _error(websocket, "pairing_expired", "pairing request expired")
                    continue
                if decision.decision == "deny":
                    if not db.deny_pairing(decision.request_id):
                        await _error(websocket, "stale_request", "pairing request was already decided")
                        continue
                    mobile = request_connections.get(decision.request_id)
                    if mobile:
                        await _send(mobile, {"type": "pairing_denied", "request_id": decision.request_id})
                    continue
                token = db.authorize_pairing(decision.request_id)
                if token is None:
                    await _error(websocket, "stale_request", "pairing request was already decided")
                    continue
                agent_id = pairing_agent_bindings.pop(decision.request_id, id(websocket))
                device_agent_bindings[pairing["device_id"]] = agent_id
                agent_device_bindings.setdefault(agent_id, set()).add(pairing["device_id"])
                mobile = request_connections.get(decision.request_id)
                if mobile:
                    await _send(
                        mobile,
                        {
                            "type": "session_authorized",
                            "device_id": pairing["device_id"],
                            "session_token": token,
                            "expires_in_seconds": config.SESSION_TTL_SECONDS,
                            "reused_approval": False,
                        },
                    )
                await _send(websocket, {"type": "pairing_approved", "request_id": decision.request_id})
                continue
            await _error(websocket, "unsupported_message", "unsupported desktop-agent message")
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        if websocket in agent_connections:
            agent_connections.remove(websocket)
        agent_authenticated.discard(id(websocket))
        agent_pairing_code_hashes.pop(id(websocket), None)
        agent_pairing_codes.pop(id(websocket), None)
        agent_client_ips.pop(id(websocket), None)
        agent_telemetry.pop(id(websocket), None)
        bound_devices = agent_device_bindings.pop(id(websocket), set())
        for device_id in bound_devices:
            if device_agent_bindings.get(device_id) == id(websocket):
                device_agent_bindings.pop(device_id, None)
        pending_agent_connections.discard(id(websocket))


@app.get("/")
async def backend_root():
    index = config.FRONTEND_DIR / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse({"service": "aivyn-gateway", "status": "online"})


if config.FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
