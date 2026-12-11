from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient

from gateway import config, db
from gateway.auth import hash_password
from gateway.main import app


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")
    monkeypatch.setattr(config, "ENVIRONMENT", "development")
    monkeypatch.setattr(config, "ALLOW_INSECURE_TURNSTILE", True)


def _return_uri(state: str) -> str:
    return f"http://127.0.0.1:43127/auth/callback/?state={state}"


def test_desktop_auth_code_exchange_is_bound_to_session_and_single_use(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    user = db.create_user(
        user_id="usr_desktop",
        email="desktop@itsaivyn.com",
        display_name="Desktop",
        password_hash=hash_password("a-strong-password-123"),
    )
    browser_session = db.issue_account_session(user_id=user["user_id"], user_agent="browser")
    state = "a" * 32
    return_uri = _return_uri(state)

    with TestClient(app) as client:
        issued = client.post(
            "/api/auth/desktop/code",
            headers={"Authorization": f"Bearer {browser_session}"},
            json={"return_uri": return_uri, "state": state},
        )
        assert issued.status_code == 200
        issued_payload = issued.json()
        assert issued_payload["status"] == "issued"
        assert "session_token" not in issued_payload
        assert issued_payload["code"] not in str(issued_payload.get("return_uri"))

        exchanged = client.post(
            "/api/auth/desktop/exchange",
            json={"code": issued_payload["code"], "return_uri": return_uri, "state": state},
        )
        assert exchanged.status_code == 200
        session_token = exchanged.json()["session_token"]
        assert client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {session_token}"}
        ).status_code == 200

        replay = client.post(
            "/api/auth/desktop/exchange",
            json={"code": issued_payload["code"], "return_uri": return_uri, "state": state},
        )
        assert replay.status_code == 401
        assert db.validate_account_session(browser_session) is not None

        rebound_state = "b" * 32
        rebound_uri = _return_uri(rebound_state)
        rebound = client.post(
            "/api/auth/desktop/code",
            headers={"Authorization": f"Bearer {browser_session}"},
            json={"return_uri": rebound_uri, "state": rebound_state},
        )
        assert rebound.status_code == 200
        db.revoke_account_session(browser_session)
        revoked_exchange = client.post(
            "/api/auth/desktop/exchange",
            json={
                "code": rebound.json()["code"],
                "return_uri": rebound_uri,
                "state": rebound_state,
            },
        )
        assert revoked_exchange.status_code == 401


def test_desktop_auth_rejects_wrong_state_or_return_uri(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    user = db.create_user(
        user_id="usr_desktop_invalid",
        email="desktop-invalid@itsaivyn.com",
        display_name="Desktop Invalid",
        password_hash="hash",
    )
    session = db.issue_account_session(user_id=user["user_id"])
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/desktop/code",
            headers={"Authorization": f"Bearer {session}"},
            json={
                "return_uri": "https://evil.invalid/callback?state=aaaaaaaaaaaaaaaa",
                "state": "a" * 16,
            },
        )
    assert response.status_code == 400


def test_desktop_auth_code_issuance_is_bounded_per_session(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    db.init_db()
    user = db.create_user(
        user_id="usr_desktop_rate",
        email="desktop-rate@itsaivyn.com",
        display_name="Desktop Rate",
        password_hash="hash",
    )
    session = db.issue_account_session(user_id=user["user_id"])
    with TestClient(app) as client:
        responses = [
            client.post(
                "/api/auth/desktop/code",
                headers={"Authorization": f"Bearer {session}"},
                json={"return_uri": _return_uri(chr(97 + index) * 32), "state": chr(97 + index) * 32},
            )
            for index in range(5)
        ]
    assert [response.status_code for response in responses[:4]] == [200, 200, 200, 200]
    assert responses[4].status_code == 429


def test_desktop_auth_code_limit_is_atomic_under_concurrent_issuance(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "DESKTOP_AUTH_MAX_PENDING_CODES", 1)
    db.init_db()
    user = db.create_user(
        user_id="usr_desktop_concurrent",
        email="desktop-concurrent@itsaivyn.com",
        display_name="Desktop Concurrent",
        password_hash="hash",
    )
    session = db.issue_account_session(user_id=user["user_id"])
    session_hash = db.validate_account_session(session)["token_hash"]
    barrier = Barrier(2)

    def issue(index: int):
        barrier.wait(timeout=5)
        return db.issue_desktop_auth_code(
            user_id=user["user_id"],
            account_session_hash=session_hash,
            return_uri=f"http://127.0.0.1:43127/auth/callback/?state={'a' * 31}{index}",
            state=f"{'a' * 31}{index}",
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(issue, (1, 2)))

    assert sum(result is not None for result in results) == 1
