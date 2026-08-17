"""TokenValidator and bearer extraction tests (dev HS256 mode)."""

import time

import jwt
import pytest
from datanexus_api.middleware.auth import TokenValidator, extract_bearer_token
from datanexus_shared.config import AppSettings, Environment
from datanexus_shared.exceptions import AuthenticationError

SECRET = "another-unit-test-secret-of-32-bytes!!!!"


@pytest.fixture
def validator() -> TokenValidator:
    settings = AppSettings(
        _env_file=None,
        environment=Environment.TEST,
        oidc_issuer="",
        dev_jwt_secret=SECRET,
    )
    return TokenValidator(settings)


def encode(claims: dict) -> str:
    return jwt.encode(claims, SECRET, algorithm="HS256")


class TestExtractBearerToken:
    def test_missing_header(self) -> None:
        with pytest.raises(AuthenticationError):
            extract_bearer_token(None)

    def test_wrong_scheme(self) -> None:
        with pytest.raises(AuthenticationError):
            extract_bearer_token("Basic dXNlcjpwYXNz")

    def test_valid(self) -> None:
        assert extract_bearer_token("Bearer abc.def.ghi") == "abc.def.ghi"


class TestDevModeValidation:
    async def test_valid_token(self, validator: TokenValidator) -> None:
        now = int(time.time())
        token = encode(
            {
                "sub": "oidc|u1",
                "aud": "datanexus-api",
                "iat": now,
                "exp": now + 600,
                "email": "u1@example.com",
                "tenant_id": "t-1",
            }
        )
        principal = await validator.validate(token)
        assert principal.subject == "oidc|u1"
        assert principal.email == "u1@example.com"
        assert principal.tenant_claim == "t-1"

    async def test_expired_token_rejected(self, validator: TokenValidator) -> None:
        now = int(time.time())
        token = encode({"sub": "u", "aud": "datanexus-api", "exp": now - 10})
        with pytest.raises(AuthenticationError):
            await validator.validate(token)

    async def test_wrong_audience_rejected(self, validator: TokenValidator) -> None:
        now = int(time.time())
        token = encode({"sub": "u", "aud": "other-api", "exp": now + 600})
        with pytest.raises(AuthenticationError):
            await validator.validate(token)

    async def test_missing_sub_rejected(self, validator: TokenValidator) -> None:
        now = int(time.time())
        token = encode({"aud": "datanexus-api", "exp": now + 600})
        with pytest.raises(AuthenticationError):
            await validator.validate(token)

    async def test_garbage_rejected(self, validator: TokenValidator) -> None:
        with pytest.raises(AuthenticationError):
            await validator.validate("not.a.token")


class TestValidatorConfig:
    def test_staging_without_issuer_fails(self) -> None:
        settings = AppSettings(_env_file=None, environment=Environment.STAGING, oidc_issuer="")
        with pytest.raises(ValueError, match="oidc_issuer"):
            TokenValidator(settings)
