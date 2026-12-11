from __future__ import annotations

import ipaddress
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from . import config


def _local_addresses() -> set[str]:
    addresses = {"127.0.0.1"}
    try:
        _, _, resolved = socket.gethostbyname_ex(socket.gethostname())
        addresses.update(resolved)
    except OSError:
        pass
    return {address for address in addresses if address and address != "0.0.0.0"}


def ensure_certificate() -> tuple[Path, Path]:
    tls_dir = config.DATA_DIR / "tls"
    tls_dir.mkdir(parents=True, exist_ok=True)
    key_path = tls_dir / "orbit-local.key"
    cert_path = tls_dir / "orbit-local.crt"
    if key_path.exists() and cert_path.exists():
        try:
            existing = x509.load_pem_x509_certificate(cert_path.read_bytes())
            basic_constraints = existing.extensions.get_extension_for_class(x509.BasicConstraints).value
            usages = existing.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
            if not basic_constraints.ca and ExtendedKeyUsageOID.SERVER_AUTH in usages:
                return cert_path, key_path
        except (ValueError, x509.ExtensionNotFound):
            pass

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    names = [x509.DNSName("localhost")]
    ip_names = []
    for address in sorted(_local_addresses()):
        try:
            ip_names.append(x509.IPAddress(ipaddress.ip_address(address)))
        except ValueError:
            names.append(x509.DNSName(address))

    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "ORBIT Local Gateway")]
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc) - timedelta(minutes=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(names + ip_names), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(key, hashes.SHA256())
    )
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path


def certificate_fingerprint(cert_path: Path) -> str:
    certificate = x509.load_pem_x509_certificate(cert_path.read_bytes())
    return certificate.fingerprint(hashes.SHA256()).hex(":").upper()


if __name__ == "__main__":
    certificate, key = ensure_certificate()
    print(f"certificate={certificate}")
    print(f"key={key}")
    print(f"sha256_fingerprint={certificate_fingerprint(certificate)}")

