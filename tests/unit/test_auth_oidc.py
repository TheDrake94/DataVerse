"""OIDC RS256 validation path, exercised against an in-process fake JWKS."""

import time

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from datanexus_api.middleware.auth import TokenValidator
from datanexus_shared.config import AppSettings, Environment
from datanexus_shared.exceptions import AuthenticationError
from jwt.utils import to_base64url_uint

ISSUER = "https://idp.test"
AUDIENCE = "datanexus-api"
KID = "test-key-1"


@pytest.fixture(scope="module")
def rsa_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def validator(rsa_key: rsa.RSAPrivateKey, monkeypatch: pytest.MonkeyPatch) -> TokenValidator:
    public = rsa_key.public_key().public_numbers()
    jwks = {
        "keys": [
            {
                "kty": "RSA",
                "kid": KID,
                "use": "sig",
                "alg": "RS256",
                "n": to_base64url_uint(public.n).decode(),
                "e": to_base64url_uint(public.e).decode(),
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=jwks)

    transport = httpx.MockTransport(handler)
    original_client = httpx.AsyncClient

    def patched_client(*args: object, **kwargs: object) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return original_client(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(httpx, "AsyncClient", patched_client)

    settings = AppSettings(
        _env_file=None,
        environment=Environment.TEST,
        oidc_issuer=ISSUER,
        oidc_audience=AUDIENCE,
    )
    return TokenValidator(settings)


def sign(rsa_key: rsa.RSAPrivateKey, claims: dict, *, kid: str = KID) -> str:
    return jwt.encode(claims, rsa_key, algorithm="RS256", headers={"kid": kid})


def base_claims() -> dict:
    now = int(time.time())
    return {"sub": "oidc|rs256-user", "iss": ISSUER, "aud": AUDIENCE, "iat": now, "exp": now + 600}


class TestOIDCValidation:
    async def test_valid_rs256_token(
        self, validator: TokenValidator, rsa_key: rsa.RSAPrivateKey
    ) -> None:
        principal = await validator.validate(sign(rsa_key, base_claims()))
        assert principal.subject == "oidc|rs256-user"

    async def test_wrong_issuer_rejected(
        self, validator: TokenValidator, rsa_key: rsa.RSAPrivateKey
    ) -> None:
        claims = base_claims() | {"iss": "https://evil.test"}
        with pytest.raises(AuthenticationError):
            await validator.validate(sign(rsa_key, claims))

    async def test_unknown_kid_rejected(
        self, validator: TokenValidator, rsa_key: rsa.RSAPrivateKey
    ) -> None:
        with pytest.raises(AuthenticationError):
            await validator.validate(sign(rsa_key, base_claims(), kid="rogue-key"))

    async def test_hs256_downgrade_rejected(self, validator: TokenValidator) -> None:
        # Algorithm confusion attack: HS256 token must never pass RS256 validation.
        token = jwt.encode(base_claims(), "guessed-secret", algorithm="HS256")
        with pytest.raises(AuthenticationError):
            await validator.validate(token)
