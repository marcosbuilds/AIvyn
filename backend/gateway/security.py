from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature


class InvalidDeviceKey(ValueError):
    """Raised when a browser-supplied public key is not the expected P-256 key."""


def b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def b64url_decode(value: str) -> bytes:
    if not isinstance(value, str) or not value or len(value) > 512:
        raise InvalidDeviceKey("invalid base64url value")
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, base64.binascii.Error) as exc:
        raise InvalidDeviceKey("invalid base64url value") from exc


def normalize_public_key(jwk: dict[str, Any]) -> dict[str, str]:
    expected = {"kty", "crv", "x", "y"}
    if not isinstance(jwk, dict) or set(jwk) != expected:
        raise InvalidDeviceKey("only a P-256 public JWK is accepted")
    if jwk["kty"] != "EC" or jwk["crv"] != "P-256":
        raise InvalidDeviceKey("only an EC P-256 key is accepted")
    x = b64url_decode(jwk["x"])
    y = b64url_decode(jwk["y"])
    if len(x) != 32 or len(y) != 32:
        raise InvalidDeviceKey("invalid P-256 coordinate length")
    return {key: str(jwk[key]) for key in ("crv", "kty", "x", "y")}


def public_key_json(jwk: dict[str, Any]) -> str:
    return json.dumps(normalize_public_key(jwk), sort_keys=True, separators=(",", ":"))


def device_id_from_public_key(jwk: dict[str, Any]) -> str:
    normalized = public_key_json(jwk).encode("utf-8")
    digest = hashlib.sha256(normalized).digest()
    return "orb_" + b64url_encode(digest)[:24]


def canonical_pairing_payload(
    *,
    challenge: str,
    device_id: str,
    device_name: str,
    platform: str,
    client_nonce: str,
) -> bytes:
    return json.dumps(
        {
            "challenge": challenge,
            "client_nonce": client_nonce,
            "device_id": device_id,
            "device_name": device_name,
            "platform": platform,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def verify_signature(
    *, public_jwk: dict[str, Any], signature_b64: str, payload: bytes
) -> bool:
    try:
        key = normalize_public_key(public_jwk)
        x = int.from_bytes(b64url_decode(key["x"]), "big")
        y = int.from_bytes(b64url_decode(key["y"]), "big")
        public_key = ec.EllipticCurvePublicNumbers(x, y, ec.SECP256R1()).public_key()
        signature = b64url_decode(signature_b64)
        if len(signature) == 64:
            signature = encode_dss_signature(
                int.from_bytes(signature[:32], "big"),
                int.from_bytes(signature[32:], "big"),
            )
        public_key.verify(signature, payload, ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidDeviceKey, InvalidSignature, ValueError, TypeError):
        return False


def constant_time_equal(left: str, right: str) -> bool:
    import hmac

    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))

