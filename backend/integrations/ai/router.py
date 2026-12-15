from __future__ import annotations

from typing import Any

from gateway import config
from integrations.local_ai.client import LocalAIUnavailable, LocalQwenClient
from integrations.memory.store import OrbitMemoryStore
from integrations.nvidia.client import NVIDIAClient, NVIDIAUnavailable


class UnifiedAI:
    """Prefer NVIDIA when usable and fall back to the local Qwen runtime."""

    _SYSTEM_INSTRUCTION = (
        "Você é o Vyn da aivyn, um assistente pessoal em português do Brasil. "
        "Responda com clareza e não diga que executou uma ação no computador "
        "quando isso não tiver sido confirmado pelo gateway. Ações do Windows "
        "só existem quando o gateway as reconhece explicitamente; você não tem "
        "acesso a shell, PowerShell, arquivos arbitrários ou comandos livres."
    )

    def __init__(self, memory: OrbitMemoryStore, user_id: str = "legacy") -> None:
        self.memory = memory
        self.user_id = user_id

    def _nvidia(self) -> NVIDIAClient:
        return NVIDIAClient(config.NVIDIA_API_URL, config.NVIDIA_MODEL, config.read_nvidia_api_key())

    def _qwen(self) -> LocalQwenClient:
        return LocalQwenClient(config.validate_local_ai_url(), config.LOCAL_AI_MODEL)

    def status(self) -> dict[str, Any]:
        nvidia = self._nvidia()
        nvidia_status = nvidia.status() if nvidia.configured else {
            "configured": False,
            "available": False,
            "model": config.NVIDIA_MODEL,
            "error": "NVIDIA API key is not configured",
        }
        qwen_status = self._qwen().status()
        selected = "nvidia" if nvidia_status.get("available") else "qwen_local" if qwen_status.get("available") else None
        selected_status = nvidia_status if selected == "nvidia" else qwen_status if selected == "qwen_local" else {}
        return {
            "available": selected is not None,
            "model": selected_status.get("model"),
            "priority": ["nvidia", "qwen_local"],
            "selected": selected,
            "providers": {"nvidia": nvidia_status, "qwen_local": qwen_status},
            "memory": self.memory.status(self.user_id),
        }

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int,
        use_memory: bool = True,
    ) -> dict[str, Any]:
        errors: list[str] = []
        provider_messages = [
            {"role": "system", "content": self._SYSTEM_INSTRUCTION},
            *messages,
        ]
        nvidia = self._nvidia()
        if nvidia.configured:
            try:
                # Do not forward assistant history: it may contain a response
                # produced with private local memory. The cloud provider gets
                # the current user turn only unless the user explicitly opts
                # into a broader remote-history policy in a future version.
                latest_user = next(
                    (message for message in reversed(messages) if message.get("role") == "user"),
                    {"role": "user", "content": ""},
                )
                remote_messages = [provider_messages[0], latest_user]
                result = nvidia.chat(remote_messages, max_tokens)
                return {**result, "provider": "nvidia", "fallback": False, "memory_used": False}
            except NVIDIAUnavailable as exc:
                errors.append(f"nvidia: {exc}")

        local_context = self.memory.context_for(
            messages[-1]["content"] if messages else "", user_id=self.user_id
        ) if use_memory else ""
        local_messages = provider_messages
        if local_context:
            local_messages = [
                {"role": "system", "content": self._SYSTEM_INSTRUCTION},
                {"role": "system", "content": local_context},
                *messages,
            ]
        try:
            result = self._qwen().chat(local_messages, max_tokens)
            return {
                **result,
                "provider": "qwen_local",
                "fallback": bool(errors),
                "memory_used": bool(local_context),
            }
        except LocalAIUnavailable as exc:
            errors.append(f"qwen_local: {exc}")
            raise LocalAIUnavailable("; ".join(errors)) from exc
