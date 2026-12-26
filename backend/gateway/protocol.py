from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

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
    state: Literal["complete", "denied", "failed", "unknown"] = "complete"


class MobileHeartbeat(StrictModel):
    type: Literal["heartbeat"]
    session_token: str | None = Field(default=None, min_length=32, max_length=256)


class ChatAttachment(StrictModel):
    name: str = Field(min_length=1, max_length=180)
    media_type: str = Field(default="application/octet-stream", max_length=120)
    size_bytes: int = Field(ge=0, le=5 * 1024 * 1024)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_attachment_name(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("attachment name required")
        normalized = value.replace("\\", "/").rsplit("/", 1)[-1].strip()
        if not normalized or any(ord(char) < 32 for char in normalized):
            raise ValueError("valid attachment name required")
        return normalized


class AIChatRequest(StrictModel):
    message_id: str = Field(min_length=36, max_length=36)
    conversation_id: str | None = Field(default=None, min_length=36, max_length=36)
    message: str = Field(min_length=1, max_length=32_000)
    attachments: list[ChatAttachment] = Field(default_factory=list, max_length=8)
    local_context_approved: bool = False
    max_tokens: int = Field(default=256, ge=1, le=1024)

    @field_validator("message_id", "conversation_id")
    @classmethod
    def normalize_uuid(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            return str(UUID(value))
        except ValueError as exc:
            raise ValueError("valid identifier required") from exc

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("message cannot be empty")
        return normalized

class MemoryFromConversationRequest(StrictModel):
    conversation_id: str = Field(min_length=36, max_length=36)
    message_id: str = Field(min_length=36, max_length=36)

    @field_validator("conversation_id", "message_id")
    @classmethod
    def normalize_uuid(cls, value: str) -> str:
        try:
            return str(UUID(value))
        except ValueError as exc:
            raise ValueError("valid identifier required") from exc


class AccountSignupRequest(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    first_name: str | None = Field(default=None, max_length=60)
    last_name: str | None = Field(default=None, max_length=60)
    locale: str = Field(default="pt-BR", min_length=2, max_length=16)
    memory_preference: str = Field(default="ask", min_length=2, max_length=24)
    terms_accepted: bool = False
    captcha_token: str | None = Field(default=None, min_length=1, max_length=4096)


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

