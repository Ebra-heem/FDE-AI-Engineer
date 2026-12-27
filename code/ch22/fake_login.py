"""A stand-in for the login service, for this exercise only.

python fake_login.py 2207 http://127.0.0.1:8000/mcp
"""

import sys
import time
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from tokens import ISSUER, SCOPE

KEYS = Path("keys")


def make_keys() -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    KEYS.mkdir(exist_ok=True)
    private = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    (KEYS / "private.pem").touch(mode=0o600)
    (KEYS / "private.pem").write_bytes(private)
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    (KEYS / "public.pem").write_bytes(public)


def issue(employee_id: str, audience: str, scope: str = SCOPE, seconds=900) -> str:
    claims = {
        "iss": ISSUER,
        "sub": employee_id,
        "aud": audience,
        "scope": scope,
        "client_id": "course-client",
        "exp": int(time.time()) + seconds,
    }
    return jwt.encode(claims, (KEYS / "private.pem").read_text(), algorithm="RS256")


if __name__ == "__main__":
    if not (KEYS / "private.pem").exists():
        make_keys()
    print(issue(sys.argv[1], sys.argv[2]))
