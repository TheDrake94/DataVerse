"""Settings behaviour tests."""

import pytest
from datanexus_shared.config import AppSettings, Environment


def test_defaults_are_local() -> None:
    settings = AppSettings(_env_file=None)
    assert settings.environment == Environment.LOCAL
    assert settings.auth_enabled is True
    assert settings.api_v1_prefix == "/api/v1"


def test_production_requires_oidc_issuer() -> None:
    settings = AppSettings(_env_file=None, environment=Environment.PRODUCTION, oidc_issuer="")
    with pytest.raises(ValueError, match="oidc_issuer"):
        settings.validate_for_environment()


def test_production_forbids_auth_disabled() -> None:
    settings = AppSettings(
        _env_file=None,
        environment=Environment.PRODUCTION,
        auth_enabled=False,
        oidc_issuer="https://idp.example.com",
    )
    with pytest.raises(ValueError, match="auth_enabled"):
        settings.validate_for_environment()


def test_production_forbids_debug() -> None:
    settings = AppSettings(
        _env_file=None,
        environment=Environment.PRODUCTION,
        debug=True,
        oidc_issuer="https://idp.example.com",
    )
    with pytest.raises(ValueError, match="debug"):
        settings.validate_for_environment()


def test_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DNG_ENVIRONMENT", "staging")
    monkeypatch.setenv("DNG_LOG_LEVEL", "DEBUG")
    settings = AppSettings(_env_file=None)
    assert settings.environment == Environment.STAGING
    assert settings.log_level == "DEBUG"
