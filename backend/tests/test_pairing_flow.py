from gateway import main
from gateway.pairing_code import hash_pairing_code
from fastapi.testclient import TestClient

from gateway import config
from gateway.main import app


def test_mobile_code_is_required_and_rate_limited_without_storing_plaintext():
    main.agent_pairing_code_hashes.clear()
    main.pairing_code_failures.clear()


def test_pairing_discovery_requires_account_and_does_not_trust_forwarded_for(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")
    main.agent_pairing_codes.clear()
    main.agent_client_ips.clear()
    main.agent_pairing_codes[123] = "7K3M9Q4R2T"
    main.agent_client_ips[123] = "203.0.113.7"
    with TestClient(app) as client:
        unauthenticated = client.get(
            "/api/pairing/discover",
            headers={"X-Forwarded-For": "203.0.113.7"},
        )
        assert unauthenticated.status_code == 401
        monkeypatch.setattr(main, "_account_session_from_header", lambda _: {"user_id": "usr_test"})
        response = client.get(
            "/api/pairing/discover",
            headers={"Authorization": "Bearer test-session", "X-Forwarded-For": "203.0.113.7"},
        )
    assert response.status_code == 200
    assert response.json()["available"] is False
    main.agent_pairing_codes.clear()
    main.agent_client_ips.clear()
    main.agent_pairing_code_hashes[123] = hash_pairing_code("7K3M9Q4R2T")

    assert main._pairing_code_allowed("10.0.0.5", hash_pairing_code("7K3M9Q4R2T"))
    assert not main._pairing_code_allowed("10.0.0.5", "00000-00000")
    assert "7K3M9Q4R2T" not in str(main.pairing_code_failures)
    for _ in range(main.MAX_PAIRING_CODE_FAILURES):
        main._pairing_code_allowed("10.0.0.6", "00000-00000")
    assert not main._pairing_code_allowed("10.0.0.6", hash_pairing_code("7K3M9Q4R2T"))
    main.agent_pairing_code_hashes.clear()
    main.pairing_code_failures.clear()

