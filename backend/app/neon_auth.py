"""Neon Managed Better Auth JWT verification."""

from functools import lru_cache
from typing import Any
from urllib.parse import urlsplit

import jwt
from jwt import PyJWKClient, PyJWKClientConnectionError


class NeonAuthConfigurationError(ValueError):
    """Raised when Neon Auth URLs are missing or invalid."""


class NeonAuthUnavailable(RuntimeError):
    """Raised when the Neon Auth JWKS endpoint cannot be reached."""


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=300, timeout=5)


def verify_neon_token(token: str, base_url: str, jwks_url: str) -> dict[str, Any]:
    """Verify Neon Auth's EdDSA token signature, issuer, audience, and claims."""
    parsed_base_url = urlsplit(base_url)
    parsed_jwks_url = urlsplit(jwks_url)
    if (
        parsed_base_url.scheme != "https"
        or not parsed_base_url.netloc
        or parsed_jwks_url.scheme != "https"
        or not parsed_jwks_url.netloc
    ):
        raise NeonAuthConfigurationError("Neon Auth URLs must use HTTPS.")

    issuer = f"{parsed_base_url.scheme}://{parsed_base_url.netloc}"
    try:
        signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
    except PyJWKClientConnectionError as exc:
        raise NeonAuthUnavailable("Could not retrieve Neon Auth signing keys.") from exc

    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["EdDSA"],
        issuer=issuer,
        audience=issuer,
        options={"require": ["exp", "sub", "email"]},
    )
