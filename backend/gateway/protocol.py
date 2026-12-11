from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator



class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MobileHello(StrictModel):
    type: Literal["hello"]
    protocol: str = Field(min_length=1, max_length=16)
    device_name: str = Field(min_length=1, max_length=80)
    platform: str = Field(min_length=1, max_length=40)
    public_key: dict[str, str]
    client_nonce: str = Field(min_length=16, max_length=128)
    pairing_code_hash: str | None = Field(default=None, min_length=64, max_length=64)
    session_token: str | None = Field(default=None, min_length=32, max_length=256)
    account_session_token: str | None = Field(default=None, min_length=32, max_length=256)

    @field_validator("device_name", "platform", mode="before")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("text value required")
        value = value.strip()
        if not value:
            raise ValueError("text value cannot be empty")
        if any(ord(char) < 32 for char in value):
            raise ValueError("control characters are not allowed")
        return value


class MobilePairingResponse(StrictModel):
    type: Literal["pairing_response"]
    request_id: str = Field(min_length=8, max_length=80)
    signature: str = Field(min_length=32, max_length=256)


class AgentHello(StrictModel):
    type: Literal["agent_hello"]
    protocol: str = Field(min_length=1, max_length=16)
    token: str = Field(min_length=32, max_length=256)
    agent_name: str = Field(min_length=1, max_length=80)
    pairing_code_hash: str = Field(min_length=64, max_length=64)
    pairing_code: str | None = Field(default=None, min_length=10, max_length=10, exclude=True)


class AgentDecision(StrictModel):
    type: Literal["pairing_decision"]
    request_id: str = Field(min_length=8, max_length=80)
    decision: Literal["approve", "deny"]


class AgentHeartbeat(StrictModel):
    type: Literal["heartbeat"]


class AgentTelemetry(StrictModel):
    type: Literal["agent_telemetry"]
    snapshot: dict[str, Any]


class DesktopActionRequest(StrictModel):
    type: Literal["desktop_action"]
    request_id: str = Field(min_length=8, max_length=80)
    action: Literal[
        "focus_app",
        "open_app",
        "close_app",
        "minimize_app",
        "suspend_display",
        "lock_pc",
        "restart_pc",
        "shutdown_pc",
        "open_spotify",
        "open_spotify_library",
        "media_previous",
        "media_play_pause",
        "media_next",
    ]
    process: str | None = Field(default=None, max_length=80)
    device_id: str | None = Field(default=None, min_length=1, max_length=128)


class AgentActionResult(StrictModel):
    type: Literal["action_result"]
    request_id: str = Field(min_length=8, max_length=80)
    ok: bool
    message: str = Field(min_length=1, max_length=240)


class MobileHeartbeat(StrictModel):
    type: Literal["heartbeat"]
    session_token: str | None = Field(default=None, min_length=32, max_length=256)


class AIChatMessage(StrictModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1, max_length=4000)


class AIChatRequest(StrictModel):
    messages: list[AIChatMessage] = Field(min_length=1, max_length=20)
    max_tokens: int = Field(default=256, ge=1, le=1024)


class AccountSignupRequest(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    first_name: str | None = Field(default=None, max_length=60)
    last_name: str | None = Field(default=None, max_length=60)
    locale: str = Field(default="pt-BR", min_length=2, max_length=16)
    memory_preference: str = Field(default="ask", min_length=2, max_length=24)


class AccountLoginRequest(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    captcha_token: str | None = Field(default=None, min_length=1, max_length=4096)


class DesktopAuthCodeRequest(StrictModel):
    return_uri: str = Field(min_length=32, max_length=2048)
    state: str = Field(min_length=16, max_length=128)


class DesktopAuthExchangeRequest(StrictModel):
    code: str = Field(min_length=32, max_length=256)
    return_uri: str = Field(min_length=32, max_length=2048)
    state: str = Field(min_length=16, max_length=128)

