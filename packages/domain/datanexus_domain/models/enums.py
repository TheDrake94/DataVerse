"""Domain enumerations shared across services."""

from enum import StrEnum


class TenantStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING = "pending"
    DEACTIVATED = "deactivated"


class UserStatus(StrEnum):
    ACTIVE = "active"
    INVITED = "invited"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class Role(StrEnum):
    PLATFORM_ADMIN = "PlatformAdmin"
    TENANT_ADMIN = "TenantAdmin"
    KNOWLEDGE_MANAGER = "KnowledgeManager"
    DOCUMENT_MANAGER = "DocumentManager"
    AUDITOR = "Auditor"
    ANALYST = "Analyst"
    STANDARD_USER = "StandardUser"
    READ_ONLY_USER = "ReadOnlyUser"


class ProcessingStatus(StrEnum):
    """Document ingestion lifecycle."""

    PENDING = "pending"
    VALIDATING = "validating"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    GRAPH_EXTRACTION = "graph_extraction"
    PERSISTING = "persisting"
    COMPLETED = "completed"
    FAILED = "failed"
    FAILED_PARTIAL = "failed_partial"
    CANCELLED = "cancelled"
    QUARANTINED = "quarantined"


class DocumentClassification(StrEnum):
    CONTRACT = "contract"
    REGULATION = "regulation"
    POLICY = "policy"
    REPORT = "report"
    EMAIL = "email"
    PRESENTATION = "presentation"
    SPREADSHEET = "spreadsheet"
    INVOICE = "invoice"
    OTHER = "other"


class ConfidentialityLevel(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
