"""Repository ports for the transactional store.

Implementations live in datanexus_infrastructure.postgres.repositories.
The application layer depends only on these protocols (dependency inversion).
"""

from abc import ABC, abstractmethod
from uuid import UUID

from datanexus_domain.models import Tenant, User


class TenantRepository(ABC):
    """Persistence port for Tenant aggregates."""

    @abstractmethod
    async def get_by_id(self, tenant_id: UUID) -> Tenant | None: ...

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Tenant | None: ...

    @abstractmethod
    async def list_all(self, *, offset: int = 0, limit: int = 50) -> tuple[list[Tenant], int]:
        """Return (items, total_count)."""

    @abstractmethod
    async def add(self, tenant: Tenant) -> Tenant: ...

    @abstractmethod
    async def update(self, tenant: Tenant) -> Tenant: ...


class UserRepository(ABC):
    """Persistence port for User entities. All queries are tenant-scoped."""

    @abstractmethod
    async def get_by_id(self, tenant_id: UUID, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_external_identity(self, external_identity_id: str) -> User | None:
        """Lookup by OIDC subject claim. Used by the auth middleware."""

    @abstractmethod
    async def list_by_tenant(
        self, tenant_id: UUID, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[User], int]:
        """Return (items, total_count) for one tenant."""

    @abstractmethod
    async def add(self, user: User) -> User: ...

    @abstractmethod
    async def update(self, user: User) -> User: ...
