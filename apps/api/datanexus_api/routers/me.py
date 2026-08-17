"""Current user endpoint — first authenticated endpoint of the API."""

from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from datanexus_api.dependencies import CurrentUserDep

router = APIRouter(tags=["users"])


class MeResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    email: str
    display_name: str
    roles: list[str]
    status: str


@router.get("/me", response_model=MeResponse)
async def get_me(user: CurrentUserDep) -> MeResponse:
    """Return the authenticated user's profile."""
    return MeResponse(
        id=user.id,
        tenant_id=user.tenant_id,
        email=str(user.email),
        display_name=user.display_name,
        roles=[r.value for r in user.roles],
        status=user.status.value,
    )
