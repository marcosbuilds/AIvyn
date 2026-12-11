import pytest
from pydantic import ValidationError

from gateway.pairing_code import hash_pairing_code
from gateway.protocol import AgentHello, DesktopActionRequest, MobileHello


def test_mobile_hello_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        MobileHello(
            type="hello",
            protocol="1",
            device_name="Browser",
            platform="test",
            public_key={"kty": "EC", "crv": "P-256", "x": "x", "y": "y"},
            client_nonce="1234567890123456",
            pairing_code_hash=hash_pairing_code("7K3M9Q4R2T"),
            execute="format c:",
        )


def test_pairing_protocol_transmits_only_a_code_hash():
    hello = AgentHello(
        type="agent_hello",
        protocol="1",
        token="x" * 32,
        agent_name="Test agent",
        pairing_code_hash=hash_pairing_code("7K3M9Q4R2T"),
    )
    assert "pairing_code" not in hello.model_dump()
    assert len(hello.pairing_code_hash) == 64


def test_desktop_action_contract_is_allowlisted():
    request = DesktopActionRequest(
        type="desktop_action",
        request_id="request-12345678",
        action="focus_app",
        process="chrome.exe",
    )
    assert request.action == "focus_app"
    with pytest.raises(ValidationError):
        DesktopActionRequest(
            type="desktop_action",
            request_id="request-12345678",
            action="run_command",
        )


@pytest.mark.parametrize(
    "action",
    ["open_app", "close_app", "minimize_app", "open_spotify_library", "media_previous", "media_next", "restart_pc", "shutdown_pc"],
)
def test_new_desktop_actions_are_explicitly_allowlisted(action):
    request = DesktopActionRequest(
        type="desktop_action",
        request_id="request-12345678",
        action=action,
        process="chrome.exe" if action in {"open_app", "close_app", "minimize_app"} else None,
    )
    assert request.action == action

