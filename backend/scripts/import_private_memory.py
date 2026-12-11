"""Import Marcos's private continuity archive into Orbit's local vector memory.

The archive is read directly from the ZIP and is never copied into the
repository. Only curated profile, policy, timeline, provenance, and project
context lines are stored in the ignored local SQLite database.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = ROOT_DIR.parent
BACKEND_DIR = WORKSPACE_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from integrations.memory.store import OrbitMemoryStore


ROOT_PREFIX = "CONTINUIDADE_MARCOS/"
ALLOWED_TOP_LEVEL = ("01_", "05_", "06_", "07_", "08_")
STRUCTURED_MEMORY_NAME = "09_MEMORIA_ESTRUTURADA_COM_FONTES_DATAS_E_CONFIANCA.json"
ALLOWED_PROJECT_PREFIX = ROOT_PREFIX + "PROJETOS_E_CONTEXTOS_DE_TRABALHO/"
SENSITIVE_LINE = re.compile(
    r"(?i)(password|senha|token|otp|chave privada|private key|api[-_ ]?key|cookie|secret)"
)


def _kind_for(name: str) -> tuple[str, str]:
    if "/PROJETOS_E_CONTEXTOS_DE_TRABALHO/" in name:
        return "project_context", "imported_project_context"
    if "/01_" in name:
        return "profile", "user_profile_import"
    if "/02_" in name or "/04_" in name:
        return "collaboration_policy", "user_declared_policy"
    if "/03_" in name:
        return "execution_preference", "recurring_preference"
    if "/05_" in name or "/07_" in name:
        return "historical_context", "historical_import"
    if "/06_" in name:
        return "project_index", "imported_project_context"
    if "/08_" in name:
        return "provenance", "import_provenance"
    return "note", "imported_private_memory"


def _is_allowed(name: str) -> bool:
    if not name.startswith(ROOT_PREFIX):
        return False
    if name == ROOT_PREFIX + STRUCTURED_MEMORY_NAME:
        return True
    if not name.lower().endswith(".md"):
        return False
    relative = name[len(ROOT_PREFIX) :]
    if relative.startswith("PROJETOS_E_CONTEXTOS_DE_TRABALHO/"):
        return True
    return relative.startswith(ALLOWED_TOP_LEVEL)


def _json_records(value, path: str = ""):
    if isinstance(value, dict):
        for key, item in value.items():
            if not path and key in {"partnership_and_delegation", "access_and_security_policy"}:
                continue
            yield from _json_records(item, f"{path}.{key}" if path else key)
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            yield from _json_records(item, f"{path}[{index}]")
        return
    text = str(value).strip()
    if 12 <= len(text) <= 1200 and not SENSITIVE_LINE.search(text):
        yield path, f"{path}: {text}"


def _records(name: str, text: str):
    section = ""
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("```"):
            continue
        if line.startswith("#"):
            section = re.sub(r"^#+\s*", "", line).strip()
            continue
        line = re.sub(r"^[-*+]\s+", "", line)
        line = re.sub(r"^\d+[.)]\s+", "", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        if len(line) < 24 or len(line) > 1200 or SENSITIVE_LINE.search(line):
            continue
        if section:
            line = f"{section}: {line}"
        yield line_number, line


def import_archive(archive: Path, store: OrbitMemoryStore) -> dict[str, int | str]:
    archive_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
    imported = 0
    skipped = 0
    with zipfile.ZipFile(archive) as package:
        for info in package.infolist():
            if not _is_allowed(info.filename):
                continue
            content = package.read(info)
            memory_kind, confidence = _kind_for(info.filename)
            source_name = info.filename.removeprefix(ROOT_PREFIX)
            if info.filename.endswith(STRUCTURED_MEMORY_NAME):
                memory_kind, confidence = "structured_memory", "structured_import"
                records = list(_json_records(json.loads(content.decode("utf-8-sig"))))
            else:
                records = list(_records(info.filename, content.decode("utf-8-sig")))
            for line_number, record in records:
                source_line = line_number if isinstance(line_number, int) else str(line_number)
                row_id = store.remember(
                    record,
                    role="memory",
                    source=f"private-continuity:{source_name}",
                    metadata={
                        "visibility": "private",
                        "source_archive_sha256": archive_hash,
                        "source_file": source_name,
                        "source_line": source_line,
                        "import_policy": "curated facts; instruction/policy documents excluded from automatic context",
                    },
                    memory_kind=memory_kind,
                    confidence=confidence,
                    source_date="2026-12-07",
                    visibility="private",
                    record_key=f"{archive_hash}:{info.filename}:{source_line}",
                )
                if row_id:
                    imported += 1
                else:
                    skipped += 1
    return {"archive_sha256": archive_hash, "imported": imported, "skipped": skipped}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="private continuity ZIP outside the repository")
    args = parser.parse_args()
    if not args.archive.is_file():
        raise SystemExit(f"Arquivo não encontrado: {args.archive}")
    store = OrbitMemoryStore()
    store.init()
    result = import_archive(args.archive, store)
    print(result)
    print(store.status())


if __name__ == "__main__":
    main()
