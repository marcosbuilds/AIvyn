from fastapi.testclient import TestClient
import httpx

from gateway import config, db, main
from gateway.main import app


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")
    monkeypatch.setattr(config, "ENVIRONMENT", "development")
    monkeypatch.setattr(config, "ALLOW_INSECURE_TURNSTILE", True)
    main.login_failures.clear()


def test_account_signup_login_and_logout_are_domain_bound(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    with TestClient(app) as client:
        invalid = client.post(
            "/api/auth/signup",
            json={"email": "person@gmail.com", "password": "a-strong-password-123", "display_name": "Pessoa"},
        )
        assert invalid.status_code == 422

        legacy = client.post(
            "/api/auth/signup",
            json={
                "email": "legacy@itsaivyn.com",
                "password": "a-strong-password-123",
                "display_name": "Legacy",
                "birth_date": "1990-01-02",
                "gender": "nao-informar",
            },
        )
        assert legacy.status_code == 422

        created = client.post(
            "/api/auth/signup",
            json={
                "email": "marcos@itsaivyn.com",
                "password": "a-strong-password-123",
                "display_name": "Marcos Pereira",
                "first_name": "Marcos",
                "last_name": "Pereira",
            },
        )
        assert created.status_code == 200
        payload = created.json()
        assert payload["account"]["email"] == "marcos@itsaivyn.com"
        assert payload["account"]["domain"] == "itsaivyn.com"
        assert "birth_date" not in payload["account"]["profile"]
        assert "gender" not in payload["account"]["profile"]

        assert client.get("/api/auth/username-availability?username=support").json()["available"] is False
        assert client.get("/api/auth/username-availability?username=marcos").json()["available"] is False
        assert client.get("/api/auth/username-availability?username=novo.nome").json()["available"] is True

        session = payload["session_token"]
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {session}"}).status_code == 200
        assert client.post(
            "/api/auth/login",
            json={"email": "marcos@itsaivyn.com", "password": "a-strong-password-123"},
        ).status_code == 200
        assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {session}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {session}"}).status_code == 401


def test_account_login_requires_server_verified_turnstile_when_configured(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    with TestClient(app) as client:
        created = client.post(
            "/api/auth/signup",
            json={
                "email": "captcha@itsaivyn.com",
                "password": "a-strong-password-123",
                "display_name": "Captcha",
            },
        )
        assert created.status_code == 200
        monkeypatch.setattr(config, "TURNSTILE_SECRET_KEY", "turnstile-secret")

        missing = client.post(
            "/api/auth/login",
            json={"email": "captcha@itsaivyn.com", "password": "a-strong-password-123"},
        )
        assert missing.status_code == 400
        assert "verificação" in missing.json()["detail"].lower()

        async def fake_post(self, url, *, data):
            assert url.endswith("/turnstile/v0/siteverify")
            assert data["secret"] == "turnstile-secret"
            return httpx.Response(200, json={"success": False, "error-codes": ["invalid-input-response"]})

        monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
        invalid = client.post(
            "/api/auth/login",
            json={
                "email": "captcha@itsaivyn.com",
                "password": "a-strong-password-123",
                "captcha_token": "invalid-token",
            },
        )
        assert invalid.status_code == 400
        assert "verificação" in invalid.json()["detail"].lower()

        async def valid_post(self, url, *, data):
            return httpx.Response(200, json={"success": True, "hostname": "localhost"})

        monkeypatch.setattr(httpx.AsyncClient, "post", valid_post)
        valid = client.post(
            "/api/auth/login",
            json={
                "email": "captcha@itsaivyn.com",
                "password": "a-strong-password-123",
                "captcha_token": "valid-token",
            },
        )
        assert valid.status_code == 200


def test_account_login_fails_closed_without_turnstile_outside_explicit_development(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "ENVIRONMENT", "production")
    monkeypatch.setattr(config, "ALLOW_INSECURE_TURNSTILE", False)
    with TestClient(app) as client:
        created = client.post(
            "/api/auth/signup",
            json={
                "email": "closed@itsaivyn.com",
                "password": "a-strong-password-123",
                "display_name": "Closed",
            },
        )
        assert created.status_code == 200
        response = client.post(
            "/api/auth/login",
            json={"email": "closed@itsaivyn.com", "password": "a-strong-password-123"},
        )
        assert response.status_code == 503


def test_account_login_is_rate_limited_without_trusting_forwarded_for(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "LOGIN_MAX_ATTEMPTS", 2)
    monkeypatch.setattr(config, "LOGIN_RATE_WINDOW_SECONDS", 600)
    with TestClient(app) as client:
        created = client.post(
            "/api/auth/signup",
            json={
                "email": "limited@itsaivyn.com",
                "password": "a-strong-password-123",
                "display_name": "Limited",
            },
        )
        assert created.status_code == 200
        headers = {"X-Forwarded-For": "203.0.113.7"}
        for _ in range(2):
            response = client.post(
                "/api/auth/login",
                headers=headers,
                json={"email": "limited@itsaivyn.com", "password": "wrong-password"},
            )
            assert response.status_code == 401
        blocked = client.post(
            "/api/auth/login",
            headers=headers,
            json={"email": "limited@itsaivyn.com", "password": "a-strong-password-123"},
        )
        assert blocked.status_code == 429


def test_memory_and_devices_are_scoped_by_user(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    first = db.create_user(
        user_id="usr_first", email="first@itsaivyn.com", display_name="First", password_hash="hash"
    )
    second = db.create_user(
        user_id="usr_second", email="second@itsaivyn.com", display_name="Second", password_hash="hash"
    )
    assert first["user_id"] != second["user_id"]
    db.upsert_device(
        user_id="usr_first",
        device_id="device-first",
        device_name="First PC",
        platform="Windows",
        public_key_json_value='{"kty":"EC"}',
    )
    assert [item["device_id"] for item in db.list_user_devices("usr_first")] == ["device-first"]
    assert db.list_user_devices("usr_second") == []


def test_account_cannot_select_foreign_or_revoked_device(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    db.create_user(
        user_id="usr_first", email="first@itsaivyn.com", display_name="First", password_hash="hash"
    )
    db.create_user(
        user_id="usr_second", email="second@itsaivyn.com", display_name="Second", password_hash="hash"
    )
    first_token = db.issue_account_session(user_id="usr_first")
    second_token = db.issue_account_session(user_id="usr_second")
    db.upsert_device(
        user_id="usr_first",
        device_id="device-first",
        device_name="First PC",
        platform="Windows",
        public_key_json_value='{"kty":"EC"}',
    )
    db.upsert_device(
        user_id="usr_second",
        device_id="device-second",
        device_name="Second PC",
        platform="Windows",
        public_key_json_value='{"kty":"EC"}',
    )
    db.approve_device("device-first")
    db.approve_device("device-second")

    async def fake_dispatch(**kwargs):
        return {"ok": True, "message": "Ação executada."}

    monkeypatch.setattr(main, "_dispatch_desktop_action", fake_dispatch)
    action = {
        "type": "desktop_action",
        "request_id": "request-first",
        "action": "open_app",
        "process": "code.exe",
        "device_id": "device-first",
    }
    first_headers = {"Authorization": f"Bearer {first_token}"}
    second_headers = {"Authorization": f"Bearer {second_token}"}

    with TestClient(app) as client:
        assert [item["device_id"] for item in client.get("/api/devices", headers=first_headers).json()["devices"]] == ["device-first"]
        assert [item["device_id"] for item in client.get("/api/devices", headers=second_headers).json()["devices"]] == ["device-second"]
        assert client.post(
            "/api/desktop/action",
            headers=first_headers,
            json={**action, "device_id": "device-second"},
        ).status_code == 403
        assert client.post("/api/desktop/action", headers=first_headers, json=action).status_code == 200

        db.revoke_device("device-first")
        assert client.post("/api/desktop/action", headers=first_headers, json=action).status_code == 403
        assert client.get(
            "/api/system/overview",
            headers={**first_headers, "X-Aivyn-Device": "device-second"},
        ).status_code == 401
