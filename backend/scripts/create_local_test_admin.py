"""Provision a disposable login identity for the local UI sandbox only."""

from __future__ import annotations

import json
import os
import secrets
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
_workspace_candidate = BACKEND_ROOT.parents[2]
REPOSITORY_ROOT = (
    _workspace_candidate
    if (_workspace_candidate / "products").is_dir() and (_workspace_candidate / "research").is_dir()
    else BACKEND_ROOT.parent
)
SANDBOX_DIR = REPOSITORY_ROOT / "local" / "data" / "local-test"
os.environ["AIVYN_DATA_DIR"] = str(SANDBOX_DIR)
os.environ["AIVYN_DB_PATH"] = str(SANDBOX_DIR / "orbit.db")
sys.path.insert(0, str(BACKEND_ROOT))

from gateway import db  # noqa: E402
from gateway.auth import hash_password  # noqa: E402


EMAIL = "admin@itsaivyn.com"
CREDENTIALS_PATH = SANDBOX_DIR / "LOCAL-TEST-CREDENTIALS.txt"


def main() -> None:
    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()

    saved_password = ""
    if CREDENTIALS_PATH.exists():
        for line in CREDENTIALS_PATH.read_text(encoding="utf-8").splitlines():
            if line.startswith("Senha: "):
                saved_password = line.removeprefix("Senha: ").strip()
                break
    password = saved_password or secrets.token_urlsafe(24)
    user = db.get_user_by_email(EMAIL)
    if user is None:
        db.create_user(
            user_id="usr_local_admin_test",
            email=EMAIL,
            display_name="Administrador de teste local",
            password_hash=hash_password(password),
            profile={
                "first_name": "Administrador",
                "last_name": "de teste local",
                "locale": "pt-BR",
                "memory_preference": "ask",
                "local_test_only": True,
            },
        )
        db.mark_audit_event(
            user_id="usr_local_admin_test",
            event="local_test_account_created",
            metadata={"sandbox": str(SANDBOX_DIR)},
        )
    elif not saved_password:
        with db._connect() as connection:
            connection.execute(
                "UPDATE users SET password_hash = ?, status = 'active', updated_at = ? WHERE user_id = ?",
                (hash_password(password), db.iso_now(), user["user_id"]),
            )

    CREDENTIALS_PATH.write_text(
        "USO LOCAL DE TESTE — sem privilégios administrativos e sem acesso em produção\n"
        f"E-mail: {EMAIL}\n"
        f"Senha: {password}\n",
        encoding="utf-8",
    )
    print(json.dumps({"email": EMAIL, "credentials_file": str(CREDENTIALS_PATH)}))


if __name__ == "__main__":
    main()
