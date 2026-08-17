"""Concrete repository implementations over SQLAlchemy async sessions."""

from uuid import UUID

from datanexus_application.ports.repositories import TenantRepository, UserRepository
from datanexus_domain.models import Role, Tenant, TenantStatus, User, UserStatus
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from datanexus_infrastructure.postgres.models import TenantRow, UserRow


def _tenant_to_domain(row: TenantRow) -> Tenant:
    return Tenant(
        id=row.id,
        name=row.name,
        slug=row.slug,
        status=TenantStatus(row.status),
        plan=row.plan,
        settings=row.settings,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _user_to_domain(row: UserRow) -> User:
    return User(
        id=row.id,
        tenant_id=row.tenant_id,
        external_identity_id=row.external_identity_id,
        email=row.email,
        display_name=row.display_name,
        status=UserStatus(row.status),
        roles=[Role(r) for r in row.roles],
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class PostgresTenantRepository(TenantRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, tenant_id: UUID) -> Tenant | None:
        row = await self._session.get(TenantRow, tenant_id)
        return _tenant_to_domain(row) if row else None

    async def get_by_slug(self, slug: str) -> Tenant | None:
        result = await self._session.execute(select(TenantRow).where(TenantRow.slug == slug))
        row = result.scalar_one_or_none()
        return _tenant_to_domain(row) if row else None

    async def list_all(self, *, offset: int = 0, limit: int = 50) -> tuple[list[Tenant], int]:
        total = await self._session.scalar(select(func.count()).select_from(TenantRow)) or 0
        result = await self._session.execute(
            select(TenantRow).order_by(TenantRow.created_at).offset(offset).limit(limit)
        )
        return [_tenant_to_domain(r) for r in result.scalars()], total

    async def add(self, tenant: Tenant) -> Tenant:
        row = TenantRow(
            id=tenant.id,
            name=tenant.name,
            slug=tenant.slug,
            status=tenant.status.value,
            plan=tenant.plan,
            settings=tenant.settings,
        )
        self._session.add(row)
        await self._session.flush()
        return tenant

    async def update(self, tenant: Tenant) -> Tenant:
        row = await self._session.get(TenantRow, tenant.id)
        if row is None:
            msg = f"Tenant {tenant.id} not found"
            raise LookupError(msg)
        row.name = tenant.name
        row.status = tenant.status.value
        row.plan = tenant.plan
        row.settings = tenant.settings
        await self._session.flush()
        return tenant


class PostgresUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, tenant_id: UUID, user_id: UUID) -> User | None:
        result = await self._session.execute(
            select(UserRow).where(UserRow.id == user_id, UserRow.tenant_id == tenant_id)
        )
        row = result.scalar_one_or_none()
        return _user_to_domain(row) if row else None

    async def get_by_external_identity(self, external_identity_id: str) -> User | None:
        result = await self._session.execute(
            select(UserRow).where(UserRow.external_identity_id == external_identity_id)
        )
        row = result.scalar_one_or_none()
        return _user_to_domain(row) if row else None

    async def list_by_tenant(
        self, tenant_id: UUID, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[User], int]:
        total = (
            await self._session.scalar(
                select(func.count()).select_from(UserRow).where(UserRow.tenant_id == tenant_id)
            )
            or 0
        )
        result = await self._session.execute(
            select(UserRow)
            .where(UserRow.tenant_id == tenant_id)
            .order_by(UserRow.created_at)
            .offset(offset)
            .limit(limit)
        )
        return [_user_to_domain(r) for r in result.scalars()], total

    async def add(self, user: User) -> User:
        row = UserRow(
            id=user.id,
            tenant_id=user.tenant_id,
            external_identity_id=user.external_identity_id,
            email=str(user.email),
            display_name=user.display_name,
            status=user.status.value,
            roles=[r.value for r in user.roles],
        )
        self._session.add(row)
        await self._session.flush()
        return user

    async def update(self, user: User) -> User:
        result = await self._session.execute(
            select(UserRow).where(UserRow.id == user.id, UserRow.tenant_id == user.tenant_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            msg = f"User {user.id} not found in tenant {user.tenant_id}"
            raise LookupError(msg)
        row.email = str(user.email)
        row.display_name = user.display_name
        row.status = user.status.value
        row.roles = [r.value for r in user.roles]
        await self._session.flush()
        return user
