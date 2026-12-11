from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets


ACCOUNT_DOMAIN = "itsaivyn.com"
PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128
_LOCAL_PART_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._-]{1,62}[a-z0-9])?$")
RESERVED_USERNAMES = frozenset(
    {
        "abuse",
        "account",
        "accounts",
        "admin",
        "administrator",
        "aivyn",
        "api",
        "app",
        "billing",
        "contact",
        "download",
        "help",
        "helper",
        "hello",
        "login",
        "mail",
        "no-reply",
        "noreply",
        "platform",
        "platforms",
        "postmaster",
        "recovery",
        "root",
        "security",
        "status",
        "support",
        "team",
        "www",
    }
)


def normalize_username(value: str) -> str:
    username = str(value or "").strip().lower()
    if not _LOCAL_PART_RE.fullmatch(username):
        raise ValueError("Use letras, números, ponto, hífen ou sublinhado.")
    if username in RESERVED_USERNAMES:
        raise ValueError("Esse nome de usuário está reservado para a Aivyn.")
    return username


def normalize_email(value: str) -> str:
    email = str(value or "").strip().lower()
    if len(email) > 254 or email.count("@") != 1:
        raise ValueError("Use um endereço @itsaivyn.com válido.")
    local, domain = email.rsplit("@", 1)
    if domain != ACCOUNT_DOMAIN or not _LOCAL_PART_RE.fullmatch(local):
        raise ValueError("Use um endereço @itsaivyn.com válido.")
    return email


def validate_password(value: str) -> str:
    password = str(value or "")
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise ValueError(f"A senha precisa ter entre {PASSWORD_MIN_LENGTH} e {PASSWORD_MAX_LENGTH} caracteres.")
    if any(character.isspace() for character in password):
        raise ValueError("A senha não pode começar, terminar ou conter espaços.")
    return password


def password_score(value: str) -> str:
    password = str(value or "")
    score = sum(
        (
            len(password) >= 12,
            bool(re.search(r"[a-z]", password)),
            bool(re.search(r"[A-Z]", password)),
            bool(re.search(r"\d", password)),
            bool(re.search(r"[^A-Za-z0-9]", password)),
        )
    )
    return "forte" if score >= 4 else "boa" if score >= 3 else "fraca"


def hash_password(password: str) -> str:
    validate_password(password)
    iterations = 310_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    encode = lambda value: base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")
    return f"pbkdf2_sha256${iterations}${encode(salt)}${encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, digest_text = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        decode = lambda value: base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), decode(salt_text), iterations
        )
        return hmac.compare_digest(digest, decode(digest_text))
    except (ValueError, TypeError):
        return False
