"""DataNexus Graph — FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from datanexus_infrastructure.postgres.session import create_engine, create_session_factory
from datanexus_shared.config import AppSettings, get_settings
from datanexus_shared.exceptions import DataNexusError
from datanexus_shared.logging import configure_logging, get_logger
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from datanexus_api.middleware.auth import TokenValidator
from datanexus_api.middleware.correlation import CorrelationIdMiddleware
from datanexus_api.routers import health, me

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: AppSettings = app.state.settings
    engine = create_engine(settings)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.token_validator = TokenValidator(settings)
    logger.info("api_started", environment=settings.environment.value)
    yield
    await engine.dispose()
    logger.info("api_stopped")


def create_app(settings: AppSettings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(level=settings.log_level, json_output=settings.log_json)

    app = FastAPI(
        title="DataNexus Graph API",
        version="0.1.0",
        description="Enterprise Document Intelligence & Knowledge Graph Platform",
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
    )
    app.state.settings = settings

    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
    )

    @app.exception_handler(DataNexusError)
    async def datanexus_error_handler(request: Request, exc: DataNexusError) -> JSONResponse:
        # RFC 9457 problem-details style error envelope.
        logger.warning(
            "request_failed",
            error_code=exc.code,
            error_message=exc.message,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "type": f"https://datanexus.local/errors/{exc.code}",
                "title": exc.code,
                "status": exc.http_status,
                "detail": exc.message,
                "correlation_id": getattr(request.state, "correlation_id", None),
            },
        )

    app.include_router(health.router)
    app.include_router(me.router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
