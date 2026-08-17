"""Domain and application exception hierarchy.

Adapters translate these into transport-specific errors
(HTTP problem details, task failures) at the boundary.
"""

from typing import Any


class DataNexusError(Exception):
    """Base class for all application errors."""

    code: str = "internal_error"
    http_status: int = 500

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(DataNexusError):
    code = "not_found"
    http_status = 404


class ConflictError(DataNexusError):
    code = "conflict"
    http_status = 409


class ValidationFailedError(DataNexusError):
    code = "validation_failed"
    http_status = 422


class AuthenticationError(DataNexusError):
    code = "authentication_failed"
    http_status = 401


class AuthorizationError(DataNexusError):
    code = "authorization_denied"
    http_status = 403


class TenantIsolationError(AuthorizationError):
    """Raised when an operation would cross a tenant boundary."""

    code = "tenant_isolation_violation"


class RateLimitExceededError(DataNexusError):
    code = "rate_limit_exceeded"
    http_status = 429


class ExternalServiceError(DataNexusError):
    """A downstream dependency (LLM, Neo4j, ChromaDB…) failed."""

    code = "external_service_error"
    http_status = 502
