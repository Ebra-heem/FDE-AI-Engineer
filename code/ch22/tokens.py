"""Check access tokens. The university login service creates them, never this server."""

import logging
import os
from pathlib import Path

import jwt
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings

ISSUER = os.environ.get("TOKEN_ISSUER", "https://login.nabadiganta.example")
SCOPE = "leave:read"
log = logging.getLogger("tokens")


class JwtVerifier(TokenVerifier):
    def __init__(self, public_key: str, audience: str):
        self.public_key, self.audience = public_key, audience

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            claims = jwt.decode(
                token,
                self.public_key,
                algorithms=["RS256"],  # never read the algorithm from the token
                audience=self.audience,
                issuer=ISSUER,
                options={"require": ["exp", "aud", "iss", "sub"]},
            )
        except jwt.PyJWTError as problem:
            log.warning("token refused: %s", type(problem).__name__)
            return None
        return AccessToken(
            token=token,
            client_id=claims.get("client_id", "unknown"),
            scopes=claims.get("scope", "").split(),
            expires_at=claims["exp"],
            subject=claims["sub"],
            resource=self.audience,
        )


def verifier(url: str) -> JwtVerifier:
    key_file = Path(os.environ.get("TOKEN_PUBLIC_KEY", "keys/public.pem"))
    return JwtVerifier(key_file.read_text(), url)


def auth_settings(url: str) -> AuthSettings:
    return AuthSettings(
        issuer_url=ISSUER,
        resource_server_url=url,
        required_scopes=[SCOPE],
        validate_token_resource=True,
    )
