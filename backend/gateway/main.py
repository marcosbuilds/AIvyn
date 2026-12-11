from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from integrations.local_ai.client import LocalAIUnavailable
from integrations.ai.router import UnifiedAI
from integrations.memory.store import OrbitMemoryStore, seed_project_memory

from . import config, db
from .auth import ACCOUNT_DOMAIN, hash_password, normalize_email, normalize_username, validate_password, verify_password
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

app = FastAPI(title="Aivyn Gateway", version="0.1.0", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.allowed_origins(),
    allow_origin_regex=config.allowed_origin_regex(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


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
    request.state.request_id = request.headers.get("x-request-id", "").strip()[:80] or secrets.token_hex(8)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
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
memory_stores: dict[str, OrbitMemoryStore] = {}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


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
        return {"ok": False, "message": "O agente Windows não está conectado."}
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
            return {"ok": False, "message": "O agente Windows perdeu o canal."}
        try:
            return await asyncio.wait_for(waiter, timeout=8)
        except asyncio.TimeoutError:
            return {"ok": False, "message": "O agente Windows não respondeu a tempo."}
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
        "domain": "itsaivyn.com",
        "created_at": user["created_at"],
        "profile": profile,
    }


@app.get("/api/auth/username-availability")
async def username_availability(username: str) -> dict[str, Any]:
    try:
        local = normalize_username(username)
    except ValueError:
        return {"available": False, "reason": "reserved_or_invalid"}
    taken = db.get_user_by_email(f"{local}@{ACCOUNT_DOMAIN}") is not None
    return {"available": not taken, "reason": "taken" if taken else None}


@app.post("/api/auth/signup")
async def account_signup(request: AccountSignupRequest, http_request: Request) -> dict[str, Any]:
    try:
        email = normalize_email(request.email)
        normalize_username(email.split("@", 1)[0])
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
        logger.warning("account creation rejected: %s", exc.__class__.__name__)
        raise HTTPException(status_code=400, detail="Não foi possível criar essa conta agora.") from exc
    token = db.issue_account_session(user_id=user_id, user_agent=http_request.headers.get("user-agent"))
    db.mark_audit_event(user_id=user_id, event="account_created")
    return {"status": "created", "account": _public_account(user), "session_token": token}


@app.post("/api/auth/login")
async def account_login(request: AccountLoginRequest, http_request: Request) -> dict[str, Any]:
    if not _login_allowed(http_request):
        raise HTTPException(status_code=429, detail="Muitas tentativas. Tente novamente em alguns minutos.")
    await _verify_turnstile(request.captcha_token)
    try:
        email = normalize_email(request.email)
    except ValueError as exc:
        _record_login_failure(http_request)
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.") from exc
    user = db.get_user_by_email(email)
    if not user or user.get("status") != "active" or not verify_password(request.password, user["password_hash"]):
        _record_login_failure(http_request)
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
    _clear_login_failures(http_request)
    db.touch_user_login(user["user_id"])
    db.mark_audit_event(user_id=user["user_id"], event="account_login")
    token = db.issue_account_session(user_id=user["user_id"], user_agent=http_request.headers.get("user-agent"))
    return {"status": "ok", "account": _public_account(user), "session_token": token}


@app.post("/api/auth/desktop/code")
async def issue_desktop_auth_code(
    request: DesktopAuthCodeRequest,
    http_request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    session = _account_session_from_header(authorization)
    if session is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    try:
        return_uri = _validate_desktop_return_uri(request.return_uri, request.state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="retorno do app inválido") from exc
    issued = db.issue_desktop_auth_code(
        user_id=session["user_id"],
        account_session_hash=session["token_hash"],
        return_uri=return_uri,
        state=request.state,
    )
    if issued is None:
        raise HTTPException(status_code=429, detail="Muitas tentativas de conectar o app. Tente novamente em instantes.")
    code, expires_at = issued
    db.mark_audit_event(user_id=session["user_id"], event="desktop_auth_code_issued")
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
    try:
        return_uri = _validate_desktop_return_uri(request.return_uri, request.state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="retorno do app inválido") from exc
    exchanged = db.exchange_desktop_auth_code(
        code=request.code,
        return_uri=return_uri,
        state=request.state,
        user_agent=http_request.headers.get("user-agent"),
    )
    if exchanged is None:
        raise HTTPException(status_code=401, detail="código de login do app inválido ou expirado")
    user = exchanged["user"]
    db.mark_audit_event(user_id=user["user_id"], event="desktop_auth_code_exchanged")
    return {
        "status": "ok",
        "account": _public_account(user),
        "session_token": exchanged["session_token"],
        "expires_at": exchanged["expires_at"],
    }


@app.get("/api/auth/me")
async def account_me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    session = _account_session_from_header(authorization)
    if session is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    user = db.get_user(session["user_id"])
    if user is None:
        raise HTTPException(status_code=401, detail="account no longer exists")
    return {"account": _public_account(user), "expires_at": session["expires_at"]}


@app.post("/api/auth/logout")
async def account_logout(authorization: str | None = Header(default=None)) -> dict[str, str]:
    if not authorization or not authorization.startswith("Bearer "):
        return {"status": "logged_out"}
    token = authorization[7:].strip()
    session = db.validate_account_session(token)
    db.revoke_account_session(token)
    if session:
        db.mark_audit_event(user_id=session["user_id"], event="account_logout")
    return {"status": "logged_out"}


@app.get("/api/devices")
async def user_devices(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    account = _account_session_from_header(authorization)
    if account is None:
        raise HTTPException(status_code=401, detail="active Aivyn account session required")
    return {"devices": db.list_user_devices(account["user_id"])}


@app.get("/api/pairing/discover")
async def discover_pairing_code(request: Request) -> dict[str, Any]:
    """Return a live PC code only to a request coming from the same network."""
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
    return await asyncio.to_thread(
        UnifiedAI(_memory_store(principal.get("user_id")), principal.get("user_id") or "legacy").status
    )


@app.post("/api/ai/chat")
async def ai_chat(
    request: AIChatRequest,
    authorization: str | None = Header(default=None),
    requested_device_id: str | None = Header(default=None, alias="X-Aivyn-Device"),
) -> dict[str, Any]:
    principal = _principal_from_header(authorization, requested_device_id)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    latest_user = next((message.content for message in reversed(request.messages) if message.role == "user"), "")
    desktop_command = parse_desktop_command(latest_user)
    if desktop_command:
        if not principal.get("device_id"):
            raise HTTPException(status_code=409, detail="Conecte um PC antes de pedir uma ação local.")
        result = await _dispatch_desktop_action(device_id=principal["device_id"], **desktop_command)
        content = result.get("message", "Ação não executada.")
        if not result.get("ok"):
            content = f"Não consegui executar: {content}"
        memory = _memory_store(principal.get("user_id"))
        if latest_user:
            memory.remember(
                latest_user,
                user_id=principal.get("user_id") or "legacy",
                role="user",
                source="aivyn-chat",
                metadata={"provider": "aivyn-action"},
            )
        memory.remember(
            content,
            user_id=principal.get("user_id") or "legacy",
            role="assistant",
            source="aivyn-chat",
            metadata={"provider": "aivyn-action"},
        )
        return {
            "status": "ok",
            "content": content,
            "provider": "orbit-action",
            "action": desktop_command["action"],
            "action_ok": bool(result.get("ok")),
            "device_id": principal.get("device_id"),
            "memory": memory.status(principal.get("user_id") or "legacy"),
        }
    try:
        async with AI_SEMAPHORE:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    UnifiedAI(
                        _memory_store(principal.get("user_id")), principal.get("user_id") or "legacy"
                    ).chat,
                    [message.model_dump() for message in request.messages],
                    request.max_tokens,
                ),
                timeout=125,
            )
    except LocalAIUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"local Qwen server unavailable: {exc}") from exc
    memory = _memory_store(principal.get("user_id"))
    if latest_user:
        memory.remember(
            latest_user,
            user_id=principal.get("user_id") or "legacy",
            role="user",
            source="aivyn-chat",
            metadata={"provider": result.get("provider")},
        )
    if result.get("content"):
        memory.remember(
            result["content"],
            user_id=principal.get("user_id") or "legacy",
            role="assistant",
            source="aivyn-chat",
            metadata={"provider": result.get("provider")},
        )
    return {
        "status": "ok",
        **result,
        "device_id": principal.get("device_id"),
        "memory": memory.status(principal.get("user_id") or "legacy"),
    }


@app.get("/api/memory/status")
async def memory_status(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _principal_from_header(authorization)
    if principal is None:
        raise HTTPException(status_code=401, detail="authorized Aivyn session required")
    return await asyncio.to_thread(
        _memory_store(principal.get("user_id")).status,
        principal.get("user_id") or "legacy",
    )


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
                if hello.account_session_token:
                    account_session = db.validate_account_session(hello.account_session_token)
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

