"""Health, readiness and liveness endpoints (Kubernetes probes)."""

from typing import Literal

from datanexus_shared.logging import get_logger
from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import text

logger = get_logger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


class HealthStatus(BaseModel):
    status: Literal["ok", "degraded", "down"]
    checks: dict[str, str]


@router.get("/live", response_model=HealthStatus)
async def liveness() -> HealthStatus:
    """Process is up. No dependency checks — kubelet restart signal only."""
    return HealthStatus(status="ok", checks={})


@router.get("/ready", response_model=HealthStatus)
async def readiness(request: Request, response: Response) -> HealthStatus:
    """Dependencies reachable. Traffic is routed only when this returns 200."""
    checks: dict[str, str] = {}
    healthy = True

    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        checks["postgres"] = "not_configured"
        healthy = False
    else:
        try:
            async with factory() as session:
                await session.execute(text("SELECT 1"))
            checks["postgres"] = "ok"
        except Exception as exc:  # noqa: BLE001 — readiness must not crash
            logger.warning("readiness_postgres_failed", error=str(exc))
            checks["postgres"] = "down"
            healthy = False

    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthStatus(status="ok" if healthy else "down", checks=checks)
