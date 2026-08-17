"""OIDC/JWT authentication.

Production mode: validates RS256 tokens against the IdP JWKS endpoint
(issuer + audience checked). Local/test mode without an issuer: accepts
HS256 tokens signed with the dev secret, so the stack runs without an IdP.

Authorization (RBAC/ABAC) is enforced separately in dependencies —
this layer only establishes *who* the caller is.
"""

import time
from dataclasses import dataclass, field
from typing import Any

import httpx
import jwt
from datanexus_shared.config import AppSettings, Environment
from datanexus_shared.exceptions import AuthenticationError
from datanexus_shared.logging import get_logger
from jwt import PyJWK

logger = get_logger(__name__)

# Public paths that never require a token.
PUBLIC_PATHS = frozenset(
    {"/health/live", "/health/ready", "/health/startup", "/docs", "/openapi.json", "/redoc"}
)


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Identity extracted from a validated token."""

    subject: str
    email: str | None
    tenant_claim: str | None
    raw_claims: dict[str, Any] = field(default_factory=dict, repr=False)


class _JWKSCache:
    """Fetches and caches the IdP JWKS with a TTL."""

    def __init__(self, jwks_url: str, ttl_s: int) -> None:
        self._url = jwks_url
        self._ttl = ttl_s
        self._keys: dict[str, PyJWK] = {}
        self._fetched_at: float = 0.0

    async def get_key(self, kid: str) -> PyJWK:
        if kid not in self._keys or (time.monotonic() - self._fetched_at) > self._ttl:
            await self._refresh()
        try:
            return self._keys[kid]
        except KeyError as exc:
            msg = "Token signed with unknown key"
            raise AuthenticationError(msg) from exc

    async def _refresh(self) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(self._url)
            resp.raise_for_status()
            payload = resp.json()
        self._keys = {k["kid"]: PyJWK(k) for k in payload.get("keys", []) if "kid" in k}
        self._fetched_at = time.monotonic()
        logger.info("jwks_refreshed", key_count=len(self._keys))


class TokenValidator:
    """Validates bearer tokens according to the configured mode."""

    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings
        self._jwks: _JWKSCache | None = None
        if settings.oidc_issuer:
            jwks_url = settings.oidc_jwks_url or (
                settings.oidc_issuer.rstrip("/") + "/.well-known/jwks.json"
            )
            self._jwks = _JWKSCache(jwks_url, settings.oidc_jwks_cache_ttl_s)
        elif settings.environment not in (Environment.LOCAL, Environment.TEST):
            msg = "oidc_issuer is required outside local/test environments"
            raise ValueError(msg)

    async def validate(self, token: str) -> AuthenticatedPrincipal:
        if self._jwks is not None:
            claims = await self._validate_oidc(token)
        else:
            claims = self._validate_dev(token)
        subject = claims.get("sub")
        if not subject:
            msg = "Token missing sub claim"
            raise AuthenticationError(msg)
        return AuthenticatedPrincipal(
            subject=subject,
            email=claims.get("email"),
            tenant_claim=claims.get("tenant_id"),
            raw_claims=claims,
        )

    async def _validate_oidc(self, token: str) -> dict[str, Any]:
        assert self._jwks is not None
        try:
            header = jwt.get_unverified_header(token)
            key = await self._jwks.get_key(header.get("kid", ""))
            return jwt.decode(
                token,
                key,
                algorithms=["RS256", "ES256"],
                audience=self._settings.oidc_audience,
                issuer=self._settings.oidc_issuer,
                options={"require": ["exp", "iat", "sub"]},
            )
        except jwt.PyJWTError as exc:
            msg = "Invalid or expired token"
            raise AuthenticationError(msg) from exc

    def _validate_dev(self, token: str) -> dict[str, Any]:
        try:
            return jwt.decode(
                token,
                self._settings.dev_jwt_secret.get_secret_value(),
                algorithms=["HS256"],
                audience=self._settings.oidc_audience,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            msg = "Invalid or expired token"
            raise AuthenticationError(msg) from exc


def extract_bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        msg = "Missing bearer token"
        raise AuthenticationError(msg)
    return authorization.removeprefix("Bearer ").strip()
