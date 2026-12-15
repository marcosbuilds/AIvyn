import asyncio
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
from starlette.requests import Request

from gateway import config, db, main
from gateway.main import app


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")


def test_validation_error_has_stable_shape_and_request_id(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/signup",
            headers={"X-Request-ID": "ui-validation-123"},
            json={"email": "not-an-aivyn-address", "password": "short"},
        )

    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"] == "Revise os dados enviados."
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["message"] == payload["detail"]
    assert payload["request_id"] == "ui-validation-123"
    assert response.headers["X-Request-ID"] == "ui-validation-123"
    assert payload["error"]["fields"]


def test_auth_error_does_not_expose_internal_detail(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    with TestClient(app) as client:
        response = client.get("/api/auth/me", headers={"X-Request-ID": "ui-auth-456"})

    assert response.status_code == 401
    payload = response.json()
    assert payload["error"]["code"] == "authentication_required"
    assert payload["error"]["message"] == "Faça login para continuar."
    assert payload["detail"] == payload["error"]["message"]
    assert payload["request_id"] == "ui-auth-456"
    assert "session required" not in response.text.lower()


def test_unconfigured_identity_login_returns_to_app_with_unavailable_state(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "IDENTITY_OIDC_ENABLED", False)
    monkeypatch.setattr(config, "IDENTITY_OIDC_APP_URL", "http://127.0.0.1:4178")

    with TestClient(app) as client:
        response = client.get("/api/auth/itsaivyn/start", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "http://127.0.0.1:4178/app/?auth_error=unavailable"
    assert response.headers["cache-control"] == "no-store"
    assert "service_unavailable" not in response.text


def test_unavailable_identity_provider_returns_to_app_instead_of_json_error(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "IDENTITY_OIDC_ENABLED", True)
    monkeypatch.setattr(config, "IDENTITY_OIDC_APP_URL", "http://127.0.0.1:4178")

    class UnavailableProvider:
        async def authorize_redirect(self, request, redirect_uri):
            raise ConnectionError("local identity provider is offline")

    class OAuthWithUnavailableProvider:
        itsaivyn = UnavailableProvider()

    monkeypatch.setattr(main, "identity_oauth", OAuthWithUnavailableProvider())

    with TestClient(app) as client:
        response = client.get("/api/auth/itsaivyn/start", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "http://127.0.0.1:4178/app/?auth_error=unavailable"
    assert response.headers["cache-control"] == "no-store"
    assert "service_unavailable" not in response.text


def test_popup_start_rejects_untrusted_return_origin(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "allowed_origins", lambda: ["http://127.0.0.1:4178"])

    with TestClient(app) as client:
        response = client.get(
            "/api/auth/itsaivyn/start",
            params={
                "popup": "1",
                "popup_state": "s" * 43,
                "popup_origin": "https://attacker.example",
            },
        )

    assert response.status_code == 400


def test_identity_callback_requires_verified_email_and_returns_to_popup(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "IDENTITY_OIDC_ENABLED", True)
    monkeypatch.setattr(config, "IDENTITY_OIDC_ISSUER", "https://account.example")
    monkeypatch.setattr(config, "IDENTITY_OIDC_APP_URL", "http://127.0.0.1:4178")
    monkeypatch.setattr(config, "allowed_origins", lambda: ["http://127.0.0.1:4178"])

    class Provider:
        async def authorize_access_token(self, request):
            return {
                "userinfo": {
                    "sub": "identity-subject",
                    "iss": "https://account.example",
                    "email": "person@example.org",
                    "email_verified": False,
                }
            }

    class OAuth:
        itsaivyn = Provider()

    monkeypatch.setattr(main, "identity_oauth", OAuth())
    request = Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/auth/itsaivyn/callback",
            "raw_path": b"/api/auth/itsaivyn/callback",
            "query_string": b"code=ignored&state=provider-state",
            "headers": [],
            "client": ("127.0.0.1", 1234),
            "server": ("127.0.0.1", 4179),
            "session": {
                "aivyn_popup_flow_state": "s" * 43,
                "aivyn_popup_origin": "http://127.0.0.1:4178",
            },
        }
    )

    response = asyncio.run(main.finish_itsaivyn_login(request))

    location = urlsplit(response.headers["location"])
    assert response.status_code == 303
    assert location.path == "/app/auth-popup.html"
    assert parse_qs(location.query) == {
        "state": ["s" * 43],
        "result": ["error"],
        "reason": ["sign_in_failed"],
    }
    assert not response.headers.get("set-cookie", "").startswith("aivyn_oidc_ticket=")


def test_verified_identity_callback_mints_short_lived_ticket_for_popup(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    monkeypatch.setattr(config, "IDENTITY_OIDC_ENABLED", True)
    monkeypatch.setattr(config, "IDENTITY_OIDC_ISSUER", "https://account.example")
    monkeypatch.setattr(config, "IDENTITY_OIDC_APP_URL", "http://127.0.0.1:4178")
    monkeypatch.setattr(config, "allowed_origins", lambda: ["http://127.0.0.1:4178"])

    class Provider:
        async def authorize_access_token(self, request):
            return {
                "userinfo": {
                    "sub": "verified-identity-subject",
                    "iss": "https://account.example",
                    "email": "person@example.org",
                    "email_verified": True,
                    "name": "Pessoa Teste",
                }
            }

    class OAuth:
        itsaivyn = Provider()

    monkeypatch.setattr(main, "identity_oauth", OAuth())
    request = Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/auth/itsaivyn/callback",
            "raw_path": b"/api/auth/itsaivyn/callback",
            "query_string": b"code=ignored&state=provider-state",
            "headers": [],
            "client": ("127.0.0.1", 1234),
            "server": ("127.0.0.1", 4179),
            "session": {
                "aivyn_popup_flow_state": "p" * 43,
                "aivyn_popup_origin": "http://127.0.0.1:4178",
            },
        }
    )

    response = asyncio.run(main.finish_itsaivyn_login(request))

    assert response.status_code == 303
    assert response.headers["location"].startswith("http://127.0.0.1:4178/app/auth-popup.html?")
    assert "result=complete" in response.headers["location"]
    cookie = response.headers["set-cookie"]
    assert "aivyn_oidc_ticket=" in cookie
    assert "Max-Age=90" in cookie
    assert "HttpOnly" in cookie
    assert "Path=/api/auth/itsaivyn/session" in cookie
    assert "aivyn_oidc_ticket" not in response.headers["location"]
    assert db.get_user_by_email("person@example.org") is not None
