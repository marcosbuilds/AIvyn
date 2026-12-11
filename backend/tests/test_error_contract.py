from fastapi.testclient import TestClient

from gateway import config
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
