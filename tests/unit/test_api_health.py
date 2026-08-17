"""API tests: health endpoints, auth flow, error envelope.

Uses httpx ASGITransport against the app without a running server.
The lifespan is not started, so readiness reports postgres as
not_configured — asserted explicitly.
"""

import time
from collections.abc import AsyncIterator

import httpx
import jwt
import pytest
from datanexus_api.main import create_app
from datanexus_shared.config import AppSettings, Environment

DEV_SECRET = "unit-test-secret-of-at-least-32-bytes!!"


@pytest.fixture
def settings() -> AppSettings:
    return AppSettings(
        _env_file=None,
        environment=Environment.TEST,
        auth_enabled=True,
        oidc_issuer="",
        dev_jwt_secret=DEV_SECRET,
        log_json=False,
    )


@pytest.fixture
async def client(settings: AppSettings) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(settings)
    # Wire the token validator manually since lifespan does not run here.
    from datanexus_api.middleware.auth import TokenValidator

    app.state.token_validator = TokenValidator(settings)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def make_token(sub: str = "oidc|user1", *, expired: bool = False) -> str:
    now = int(time.time())
    exp = now - 3600 if expired else now + 3600
    return jwt.encode(
        {"sub": sub, "aud": "datanexus-api", "iat": now, "exp": exp},
        DEV_SECRET,
        algorithm="HS256",
    )


class TestHealth:
    async def test_liveness_is_public(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/health/live")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_readiness_without_db_is_503(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/health/ready")
        assert resp.status_code == 503
        assert resp.json()["checks"]["postgres"] == "not_configured"

    async def test_correlation_id_echoed(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/health/live", headers={"X-Correlation-ID": "abc-12345678"})
        assert resp.headers["X-Correlation-ID"] == "abc-12345678"

    async def test_invalid_correlation_id_replaced(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/health/live", headers={"X-Correlation-ID": "x y<script>"})
        returned = resp.headers["X-Correlation-ID"]
        assert returned != "x y<script>"
        assert len(returned) == 32


class TestAuth:
    async def test_me_without_token_is_401(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/api/v1/me")
        assert resp.status_code == 401
        body = resp.json()
        assert body["title"] == "authentication_failed"
        assert "correlation_id" in body

    async def test_me_with_expired_token_is_401(self, client: httpx.AsyncClient) -> None:
        resp = await client.get(
            "/api/v1/me", headers={"Authorization": f"Bearer {make_token(expired=True)}"}
        )
        assert resp.status_code == 401

    async def test_me_with_garbage_token_is_401(self, client: httpx.AsyncClient) -> None:
        resp = await client.get("/api/v1/me", headers={"Authorization": "Bearer not.a.jwt"})
        assert resp.status_code == 401
