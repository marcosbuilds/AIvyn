from integrations.memory.store import OrbitMemoryStore


def test_local_memory_redacts_provider_secrets_and_searches(tmp_path):
    store = OrbitMemoryStore(tmp_path / "orbit-memory.db")
    store.init()
    store.remember(
        "A sessão autorizada usa o gateway local. nvapi-should-never-be-stored",
        role="user",
        source="test",
        consented=True,
    )

    results = store.search("sessão gateway local")

    assert results
    assert "nvapi-should-never-be-stored" not in results[0]["content"]
    assert "[segredo removido]" in results[0]["content"]
    assert store.status()["local_only"] is True


def test_local_memory_redacts_common_secret_shapes_and_metadata(tmp_path):
    store = OrbitMemoryStore(tmp_path / "orbit-memory.db")
    store.init()
    store.remember(
        "agent-token=synthetic-agent JWT=eyJaaaaaaaaaaa.eyJbbbbbbbbbbb.eyJccccccccccc",
        metadata={"secret": "synthetic-secret", "nested": ["pairing-code=12345"]},
        consented=True,
    )
    result = store.search("segredo removido")[0]
    assert "synthetic-agent" not in result["content"]
    assert "eyJaaaaaaaaaaa" not in result["content"]
    assert "synthetic-secret" not in str(result["metadata"])
    assert "12345" not in str(result["metadata"])

