from __future__ import annotations

import hashlib
import hmac
import secrets


# Crockford-like alphabet: no O/I/L/U, which avoids common transcription errors.
PAIRING_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
PAIRING_CODE_LENGTH = 10


def generate_pairing_code() -> str:
    """Generate a 50-bit, human-entered code for one Orbit agent session."""
    return "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))


def display_pairing_code(code: str) -> str:
    compact = normalize_pairing_code(code)
    return f"{compact[:5]}-{compact[5:]}"


def normalize_pairing_code(code: str) -> str:
    compact = "".join(str(code or "").upper().split()).replace("-", "")
    if len(compact) != PAIRING_CODE_LENGTH or any(char not in PAIRING_ALPHABET for char in compact):
        raise ValueError("invalid ORBIT pairing code")
    return compact


def hash_pairing_code(code: str) -> str:
    compact = normalize_pairing_code(code)
    return hashlib.sha256(compact.encode("ascii")).hexdigest()


def pairing_code_matches_hash(candidate_hash: str, expected_hash: str) -> bool:
    return bool(candidate_hash) and hmac.compare_digest(candidate_hash, expected_hash)


def pairing_code_matches(code: str, expected_hash: str) -> bool:
    try:
        candidate = hash_pairing_code(code)
    except ValueError:
        return False
    return pairing_code_matches_hash(candidate, expected_hash)
