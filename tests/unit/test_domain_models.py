"""Domain model invariants."""

from uuid import uuid4

import pytest
from datanexus_domain.models import Role, Tenant, TenantStatus, User, UserStatus
from pydantic import ValidationError


class TestTenant:
    def test_new_tenant_is_pending(self) -> None:
        tenant = Tenant(name="ACME S.p.A.", slug="acme")
        assert tenant.status == TenantStatus.PENDING
        assert not tenant.is_active

    def test_activate(self) -> None:
        tenant = Tenant(name="ACME", slug="acme")
        tenant.activate()
        assert tenant.is_active
        assert tenant.updated_at >= tenant.created_at

    def test_slug_rejects_uppercase_and_spaces(self) -> None:
        with pytest.raises(ValidationError):
            Tenant(name="ACME", slug="Acme Corp")

    def test_slug_accepts_hyphenated(self) -> None:
        tenant = Tenant(name="ACME", slug="acme-corp-2")
        assert tenant.slug == "acme-corp-2"


class TestUser:
    def _make_user(self, **overrides: object) -> User:
        defaults: dict = {
            "tenant_id": uuid4(),
            "external_identity_id": "oidc|abc123",
            "email": "mario.rossi@example.com",
            "display_name": "Mario Rossi",
        }
        defaults.update(overrides)
        return User(**defaults)

    def test_default_role_is_standard_user(self) -> None:
        user = self._make_user()
        assert user.roles == [Role.STANDARD_USER]

    def test_invited_user_is_not_active(self) -> None:
        user = self._make_user()
        assert user.status == UserStatus.INVITED
        assert not user.is_active

    def test_has_any_role(self) -> None:
        user = self._make_user(roles=[Role.ANALYST, Role.AUDITOR])
        assert user.has_role(Role.ANALYST)
        assert user.has_any_role(Role.TENANT_ADMIN, Role.AUDITOR)
        assert not user.has_any_role(Role.PLATFORM_ADMIN)

    def test_invalid_email_rejected(self) -> None:
        with pytest.raises(ValidationError):
            self._make_user(email="not-an-email")
