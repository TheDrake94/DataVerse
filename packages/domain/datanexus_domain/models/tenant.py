"""Tenant aggregate root."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from datanexus_domain.models.enums import TenantStatus


class Tenant(BaseModel):
    """A logically isolated organization on the platform."""

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    status: TenantStatus = TenantStatus.PENDING
    plan: str = "standard"
    settings: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def activate(self) -> None:
        self.status = TenantStatus.ACTIVE
        self.updated_at = datetime.now(UTC)

    def suspend(self) -> None:
        self.status = TenantStatus.SUSPENDED
        self.updated_at = datetime.now(UTC)

    @property
    def is_active(self) -> bool:
        return self.status == TenantStatus.ACTIVE
