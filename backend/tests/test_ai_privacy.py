from integrations.ai.router import UnifiedAI
from integrations.memory.store import OrbitMemoryStore


class _FakeNvidia:
    configured = True

    def __init__(self):
        self.messages = None

    def status(self):
        return {"available": True, "model": "fake"}

    def chat(self, messages, max_tokens):
        self.messages = messages
        return {"content": "ok"}


class _FakeQwen:
    def __init__(self):
        self.messages = None

    def status(self):
        return {"available": False, "model": "fake"}

    def chat(self, messages, max_tokens):
        self.messages = messages
        return {"content": "local"}


def test_remote_provider_does_not_receive_assistant_history(monkeypatch, tmp_path):
    fake = _FakeNvidia()
    monkeypatch.setattr(UnifiedAI, "_nvidia", lambda self: fake)
    monkeypatch.setattr(UnifiedAI, "_qwen", lambda self: _FakeQwen())
    result = UnifiedAI(OrbitMemoryStore(tmp_path / "m.db"))
    result.memory.init()
    result.chat(
        [
            {"role": "user", "content": "pergunta anterior"},
            {"role": "assistant", "content": "MEMORIA_PRIVADA_SINTETICA"},
            {"role": "user", "content": "pergunta atual"},
        ],
        32,
    )
    assert [message["role"] for message in fake.messages] == ["system", "user"]
    assert fake.messages[-1]["content"] == "pergunta atual"
    assert all("MEMORIA_PRIVADA_SINTETICA" not in message["content"] for message in fake.messages)


def test_local_provider_keeps_base_policy_before_memory_context(monkeypatch, tmp_path):
    qwen = _FakeQwen()
    monkeypatch.setattr(UnifiedAI, "_nvidia", lambda self: type("Nvidia", (), {"configured": False})())
    monkeypatch.setattr(UnifiedAI, "_qwen", lambda self: qwen)
    memory = OrbitMemoryStore(tmp_path / "m.db")
    memory.init()
    memory.remember("Preferência de idioma: português brasileiro", memory_kind="profile", consented=True)
    UnifiedAI(memory).chat([{"role": "user", "content": "idioma"}], 32)
    assert qwen.messages[0]["content"].startswith("Você é o Vyn da aivyn")
    assert qwen.messages[1]["content"].startswith("Memórias locais relevantes")

