from datetime import datetime, timedelta, timezone

from gateway import config, db


def test_session_is_persisted_and_validated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "SESSION_TTL_SECONDS", 60)
    db.init_db()
    db.upsert_device(
        device_id="orb_test",
        device_name="Test browser",
        platform="test",
        public_key_json_value='{"crv":"P-256","kty":"EC","x":"x","y":"y"}',
    )
    db.approve_device("orb_test")
    token = db.issue_session("orb_test")
    session = db.validate_session(token)
    assert session is not None
    assert session["device_id"] == "orb_test"
    assert db.validate_session("not-a-session") is None


def test_session_refresh_does_not_extend_expiry_and_revoke_still_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "SESSION_TTL_SECONDS", 60)
    db.init_db()
    db.upsert_device(
        device_id="orb_refresh",
        device_name="Refresh browser",
        platform="test",
        public_key_json_value='{"crv":"P-256","kty":"EC","x":"x","y":"y"}',
    )
    db.approve_device("orb_refresh")
    token = db.issue_session("orb_refresh")
    before = db.validate_session(token)
    refreshed = db.refresh_session(token)

    assert before is not None
    assert refreshed is not None
    assert refreshed["expires_at"] == before["expires_at"]
    assert db.validate_session(token) is not None

    db.revoke_device("orb_refresh")
    assert db.refresh_session(token) is None


def test_active_pairing_can_be_reconnected_without_duplicate_prompt(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    db.init_db()
    db.upsert_device(
        device_id="orb_pairing",
        device_name="Pairing browser",
        platform="test",
        public_key_json_value='{"crv":"P-256","kty":"EC","x":"x","y":"y"}',
    )
    request_id = "request-pairing-1234"
    db.create_pairing(
        request_id=request_id,
        device_id="orb_pairing",
        device_name="Pairing browser",
        platform="test",
        public_key_json_value='{"crv":"P-256","kty":"EC","x":"x","y":"y"}',
        client_nonce="nonce-1234567890123456",
        ip_address="192.168.1.20",
        challenge="challenge",
        trusted_device=False,
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat(),
    )
    assert db.get_active_pairing("orb_pairing")["request_id"] == request_id
    db.set_pairing_status(request_id, "pending_approval")
    assert db.get_active_pairing("orb_pairing")["status"] == "pending_approval"
    db.set_pairing_status(request_id, "superseded")
    assert db.get_active_pairing("orb_pairing") is None


def test_revoke_all_connections_requires_fresh_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    db.init_db()
    db.upsert_device(
        device_id="orb_all",
        device_name="All sessions browser",
        platform="test",
        public_key_json_value='{"crv":"P-256","kty":"EC","x":"x","y":"y"}',
    )
    db.approve_device("orb_all")
    token = db.issue_session("orb_all")
    assert db.revoke_all_connections() == 1
    assert db.validate_session(token) is None
    device = db.get_device("orb_all")
    assert device["approved_at"] is None
    assert device["revoked_at"] is None

