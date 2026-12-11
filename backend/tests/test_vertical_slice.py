import base64

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from fastapi.testclient import TestClient

from gateway import config
from gateway.main import app
from gateway.security import b64url_encode, canonical_pairing_payload, device_id_from_public_key
from gateway.pairing_code import hash_pairing_code


PAIRING_CODE_HASH = hash_pairing_code("7K3M9Q4R2T")


def _browser_key():
    private = ec.generate_private_key(ec.SECP256R1())
    numbers = private.public_key().public_numbers()
    public = {
        "kty": "EC",
        "crv": "P-256",
        "x": b64url_encode(numbers.x.to_bytes(32, "big")),
        "y": b64url_encode(numbers.y.to_bytes(32, "big")),
    }
    return private, public


def _raw_signature(private, payload):
    der = private.sign(payload, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    return b64url_encode(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


def test_mobile_to_terminal_approval_to_authorized_session(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")

    private, public = _browser_key()
    device_id = device_id_from_public_key(public)
    nonce = "browser-nonce-123456"

    with TestClient(app) as client:
        with client.websocket_connect("/ws/agent") as agent:
            agent.send_json(
                {
                    "type": "agent_hello",
                    "protocol": "1",
                    "token": config.read_agent_token(),
                    "agent_name": "Test agent",
                    "pairing_code_hash": PAIRING_CODE_HASH,
                }
            )
            assert agent.receive_json()["type"] == "agent_ready"

            with client.websocket_connect("/ws/mobile", headers={"origin": "https://testserver"}) as mobile:
                mobile.send_json(
                    {
                        "type": "hello",
                        "protocol": "1",
                        "device_name": "Test browser",
                        "platform": "mobile-browser",
                        "public_key": public,
                        "client_nonce": nonce,
                        "pairing_code_hash": PAIRING_CODE_HASH,
                    }
                )
                challenge = mobile.receive_json()
                assert challenge["type"] == "pairing_challenge"
                assert challenge["device_id"] == device_id
                payload = canonical_pairing_payload(
                    challenge=challenge["challenge"],
                    device_id=device_id,
                    device_name="Test browser",
                    platform="mobile-browser",
                    client_nonce=nonce,
                )
                mobile.send_json(
                    {
                        "type": "pairing_response",
                        "request_id": challenge["request_id"],
                        "signature": _raw_signature(private, payload),
                    }
                )
                assert mobile.receive_json()["type"] == "pairing_pending"
                request = agent.receive_json()
                assert request["type"] == "pairing_request"
                assert request["device_id"] == device_id
                agent.send_json(
                    {
                        "type": "pairing_decision",
                        "request_id": request["request_id"],
                        "decision": "approve",
                    }
                )
                authorized = mobile.receive_json()
                assert authorized["type"] == "session_authorized"
                assert client.get(
                    "/api/session/me",
                    headers={"Authorization": f"Bearer {authorized['session_token']}"},
                ).status_code == 200
                mobile.send_json(
                    {
                        "type": "heartbeat",
                        "session_token": authorized["session_token"],
                    }
                )
                heartbeat = mobile.receive_json()
                assert heartbeat["type"] == "heartbeat_ack"
                assert heartbeat["expires_at"]

                with client.websocket_connect("/ws/mobile", headers={"origin": "https://testserver"}) as resumed:
                    resumed.send_json(
                        {
                            "type": "hello",
                            "protocol": "1",
                            "device_name": "Test browser",
                            "platform": "mobile-browser",
                            "public_key": public,
                            "client_nonce": "browser-resume-123456",
                            "session_token": authorized["session_token"],
                        }
                    )
                    resumed_authorized = resumed.receive_json()
                    assert resumed_authorized["type"] == "session_authorized"
                    assert resumed_authorized["reused_approval"] is True

                mobile.send_json(
                    {
                        "type": "pairing_response",
                        "request_id": challenge["request_id"],
                        "signature": _raw_signature(private, payload),
                    }
                )
                assert mobile.receive_json()["code"] == "replayed_request"


def test_pairing_reconnect_reattaches_to_existing_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "orbit.db")
    monkeypatch.setattr(config, "AGENT_TOKEN_PATH", tmp_path / "agent-token")

    private, public = _browser_key()
    device_id = device_id_from_public_key(public)

    with TestClient(app) as client:
        with client.websocket_connect("/ws/agent") as agent:
            agent.send_json(
                {
                    "type": "agent_hello",
                    "protocol": "1",
                    "token": config.read_agent_token(),
                    "agent_name": "Test agent",
                    "pairing_code_hash": PAIRING_CODE_HASH,
                }
            )
            assert agent.receive_json()["type"] == "agent_ready"
            with client.websocket_connect("/ws/mobile", headers={"origin": "https://testserver"}) as first:
                first.send_json(
                    {
                        "type": "hello",
                        "protocol": "1",
                        "device_name": "Reconnect browser",
                        "platform": "mobile-browser",
                        "public_key": public,
                        "client_nonce": "first-browser-nonce-123456",
                        "pairing_code_hash": PAIRING_CODE_HASH,
                    }
                )
                challenge = first.receive_json()
                payload = canonical_pairing_payload(
                    challenge=challenge["challenge"],
                    device_id=device_id,
                    device_name="Reconnect browser",
                    platform="mobile-browser",
                    client_nonce="first-browser-nonce-123456",
                )
                first.send_json(
                    {
                        "type": "pairing_response",
                        "request_id": challenge["request_id"],
                        "signature": _raw_signature(private, payload),
                    }
                )
                assert first.receive_json()["type"] == "pairing_pending"
                request = agent.receive_json()

            with client.websocket_connect("/ws/mobile", headers={"origin": "https://testserver"}) as reconnected:
                reconnected.send_json(
                    {
                        "type": "hello",
                        "protocol": "1",
                        "device_name": "Reconnect browser",
                        "platform": "mobile-browser",
                        "public_key": public,
                        "client_nonce": "second-browser-nonce-123456",
                        "pairing_code_hash": PAIRING_CODE_HASH,
                    }
                )
                assert reconnected.receive_json()["type"] == "pairing_pending"
                agent.send_json(
                    {
                        "type": "pairing_decision",
                        "request_id": request["request_id"],
                        "decision": "approve",
                    }
                )
                authorized = reconnected.receive_json()
                assert authorized["type"] == "session_authorized"

