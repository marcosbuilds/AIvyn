from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class LocalAIUnavailable(RuntimeError):
    """The configured local model server could not be reached."""


class LocalQwenClient:
    def __init__(self, base_url: str, model: str, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def status(self) -> dict[str, Any]:
        request = urllib.request.Request(self.base_url + "/models", method="GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = payload.get("data", [])
            return {
                "available": True,
                "model": self.model,
                "served_models": [item.get("id") for item in models if isinstance(item, dict)],
            }
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return {"available": False, "model": self.model, "error": str(exc)}

    def chat(self, messages: list[dict[str, str]], max_tokens: int) -> dict[str, Any]:
        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.2,
                "stream": False,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise LocalAIUnavailable(str(exc)) from exc
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LocalAIUnavailable("local model returned no choices")
        message = choices[0].get("message", {})
        content = message.get("content")
        if not isinstance(content, str):
            raise LocalAIUnavailable("local model returned an invalid message")
        return {
            "content": content,
            "model": payload.get("model", self.model),
            "usage": payload.get("usage") if isinstance(payload.get("usage"), dict) else None,
        }

