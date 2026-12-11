import zipfile

from scripts.import_private_memory import import_archive
from integrations.memory.store import OrbitMemoryStore


def test_continuity_archive_imports_curated_private_records(tmp_path):
    archive = tmp_path / "continuity.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr(
            "CONTINUIDADE_MARCOS/01_PERFIL_TECNICO.md",
            "# Perfil\n- Português brasileiro por padrão.\n- token=must-not-be-imported\n",
        )
        package.writestr(
            "CONTINUIDADE_MARCOS/00_INSTRUCOES.md",
            "# Instrução\n- Não deve ser importado como fato.\n",
        )

    store = OrbitMemoryStore(tmp_path / "memory.db")
    store.init()
    result = import_archive(archive, store)

    assert result["imported"] == 1
    assert result["skipped"] == 0
    match = store.search("português brasileiro")[0]
    assert match["visibility"] == "private"
    assert match["memory_kind"] == "profile"
    assert match["source_date"] == "2026-12-07"
    assert not store.search("must-not-be-imported")

