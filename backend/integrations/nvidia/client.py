from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class NVIDIAUnavailable(RuntimeError):
    """The configured NVIDIA endpoint could not be reached or used."""


class NVIDIAClient:
    def __init__(self, base_url: str, model: str, api_key: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key.strip()
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _request(self, path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.configured:
            raise NVIDIAUnavailable("NVIDIA API key is not configured")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise NVIDIAUnavailable(f"NVIDIA endpoint returned HTTP {exc.code}") from exc
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise NVIDIAUnavailable(str(exc)) from exc
        if not isinstance(payload, dict):
            raise NVIDIAUnavailable("NVIDIA endpoint returned an invalid JSON object")
        return payload

    def status(self) -> dict[str, Any]:
        try:
            payload = self._request("/models")
        except NVIDIAUnavailable as exc:
            return {"configured": self.configured, "available": False, "model": self.model, "error": str(exc)}
        models = payload.get("data", [])
        served_models = [item.get("id") for item in models if isinstance(item, dict) and item.get("id")]
        model_available = not served_models or self.model in served_models
        return {
            "configured": True,
            "available": model_available,
            "model": self.model,
            "served_models": served_models,
        }

    def chat(
        self,
        messages: list[dict[str, Any]],
        max_tokens: int,
        *,
        enable_thinking: bool = True,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] = "auto",
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.2,
            "top_p": 0.95,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": enable_thinking},
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice
        payload = self._request(
            "/chat/completions",
            method="POST",
            body=body,
        )
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise NVIDIAUnavailable("NVIDIA model returned no choices")
        message = choices[0].get("message", {})
        if not isinstance(message, dict):
            raise NVIDIAUnavailable("NVIDIA model returned an invalid message")
        content = message.get("content")
        tool_calls = message.get("tool_calls", [])
        if not isinstance(tool_calls, list):
            raise NVIDIAUnavailable("NVIDIA model returned invalid tool calls")
        if content is None and tool_calls:
            content = ""
        if not isinstance(content, str):
            raise NVIDIAUnavailable("NVIDIA model returned an invalid message")
        return {
            "content": content,
            "model": payload.get("model", self.model),
            "tool_calls": tool_calls,
            "finish_reason": choices[0].get("finish_reason"),
            "usage": payload.get("usage") if isinstance(payload.get("usage"), dict) else None,
        }
