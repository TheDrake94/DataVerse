"""User entity."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field

from datanexus_domain.models.enums import Role, UserStatus


class User(BaseModel):
    """A platform user, always scoped to exactly one tenant."""

    id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    external_identity_id: str = Field(
        min_length=1,
        max_length=255,
        description="Subject (sub) claim from the OIDC identity provider.",
    )
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)
    status: UserStatus = UserStatus.INVITED
    roles: list[Role] = Field(default_factory=lambda: [Role.STANDARD_USER])
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def has_role(self, role: Role) -> bool:
        return role in self.roles

    def has_any_role(self, *roles: Role) -> bool:
        return any(r in self.roles for r in roles)

    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE
