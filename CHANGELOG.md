# Changelog

Tutte le modifiche rilevanti al progetto sono documentate qui.
Il formato segue [Keep a Changelog](https://keepachangelog.com/it/1.1.0/).

## [Unreleased]

### Added — Fase 1 (Foundation)

- Struttura monorepo `apps/` + `packages/` con pyproject per package.
- `packages/shared`: settings centralizzate (pydantic-settings, prefisso `DNG_`),
  logging strutturato JSON (structlog), gerarchia eccezioni, pagination.
- `packages/domain`: modelli puri Tenant e User, enum di dominio
  (ruoli, stati, classificazione, confidentiality).
- `packages/application`: ports repository (TenantRepository, UserRepository).
- `packages/infrastructure`: adapter PostgreSQL — SQLAlchemy 2.0 async,
  modelli ORM (tenants, users, audit_events), session factory, repository concreti.
- `apps/api`: FastAPI con application factory, middleware correlation ID,
  autenticazione OIDC/JWT (JWKS RS256 in produzione, HS256 dev mode),
  error envelope RFC 9457, endpoint `/health/live`, `/health/ready`, `/api/v1/me`.
- Migrazioni Alembic async con revisione iniziale `0001_initial`.
- Docker Compose (postgres, redis, api, migrate; neo4j e chromadb dietro profilo `full`).
- Dockerfile multi-stage non-root per l'API.
- CI GitHub Actions: ruff, mypy, pytest+coverage, bandit, pip-audit, docker build.
- Test unitari: settings, invarianti dominio, health API, flusso auth 401.

### Security

- Config validation fail-fast: in produzione auth obbligatoria, issuer OIDC
  obbligatorio, debug vietato.
- Correlation ID inbound validato con allowlist regex (anti log injection).
- Container non-root.

### Known technical debt

- Rate limiting non ancora implementato (previsto Fase 1.1 con Redis).
- Audit event emission non ancora agganciata agli endpoint.
- OpenTelemetry predisposto in config ma non inizializzato.
- Nessun integration test con testcontainers (arriva con Fase 2).
