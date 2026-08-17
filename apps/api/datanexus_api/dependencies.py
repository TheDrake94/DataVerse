"""FastAPI dependency wiring (composition root)."""

from collections.abc import AsyncIterator
from typing import Annotated

import structlog
from datanexus_application.ports.repositories import UserRepository
from datanexus_domain.models import User
from datanexus_infrastructure.postgres.repositories import PostgresUserRepository
from datanexus_shared.config import AppSettings, get_settings
from datanexus_shared.exceptions import AuthenticationError
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from datanexus_api.middleware.auth import (
    AuthenticatedPrincipal,
    TokenValidator,
    extract_bearer_token,
)

SettingsDep = Annotated[AppSettings, Depends(get_settings)]


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    return factory


async def get_db_session(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> AsyncIterator[AsyncSession]:
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


SessionDep = Annotated[AsyncSession, Depends(get_db_session)]


def get_user_repository(session: SessionDep) -> UserRepository:
    return PostgresUserRepository(session)


def get_token_validator(request: Request) -> TokenValidator:
    validator: TokenValidator = request.app.state.token_validator
    return validator


async def get_current_principal(
    request: Request,
    settings: SettingsDep,
    validator: Annotated[TokenValidator, Depends(get_token_validator)],
) -> AuthenticatedPrincipal:
    """Authenticate the request. Raises 401 when the token is missing/invalid."""
    if not settings.auth_enabled:
        # Explicitly disabled (local dev only — blocked in production by config validation).
        return AuthenticatedPrincipal(subject="dev-user", email=None, tenant_claim=None)
    token = extract_bearer_token(request.headers.get("Authorization"))
    return await validator.validate(token)


PrincipalDep = Annotated[AuthenticatedPrincipal, Depends(get_current_principal)]


async def get_current_user(
    principal: PrincipalDep,
    repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    """Resolve the authenticated principal to a platform user record."""
    user = await repo.get_by_external_identity(principal.subject)
    if user is None or not user.is_active:
        msg = "User not registered or inactive"
        raise AuthenticationError(msg)
    structlog.contextvars.bind_contextvars(tenant_id=str(user.tenant_id), user_id=str(user.id))
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
