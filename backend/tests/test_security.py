import base64
import json

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from gateway.security import (
    b64url_encode,
    canonical_pairing_payload,
    device_id_from_public_key,
    verify_signature,
)


def public_jwk(private_key):
    numbers = private_key.public_key().public_numbers()
    def enc(value):
        return b64url_encode(value.to_bytes(32, "big"))
    return {"kty": "EC", "crv": "P-256", "x": enc(numbers.x), "y": enc(numbers.y)}


def test_p256_pairing_signature_is_verified_and_payload_bound():
    private_key = ec.generate_private_key(ec.SECP256R1())
    jwk = public_jwk(private_key)
    payload = canonical_pairing_payload(
        challenge="challenge-1",
        device_id=device_id_from_public_key(jwk),
        device_name="Pixel Orbit",
        platform="mobile-browser",
        client_nonce="nonce-1234567890",
    )
    der_signature = private_key.sign(payload, ec.ECDSA(hashes.SHA256()))
    r, s = decode_der_signature(der_signature)
    raw_signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")

    assert verify_signature(public_jwk=jwk, signature_b64=b64url_encode(raw_signature), payload=payload)
    assert not verify_signature(
        public_jwk=jwk,
        signature_b64=b64url_encode(raw_signature),
        payload=payload.replace(b"challenge-1", b"challenge-2"),
    )


def decode_der_signature(value):
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    return decode_dss_signature(value)

