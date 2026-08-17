# DataNexus Graph

> Enterprise Document Intelligence & Knowledge Graph Platform

Piattaforma documentale enterprise che combina ricerca semantica vettoriale
(ChromaDB), knowledge graph (Neo4j), workflow agentici (LangGraph) e
governance multi-tenant, con risposte verificabili e citazioni puntuali.

> Stato: **Fase 1 — Foundation** completata. Vedi [CHANGELOG.md](CHANGELOG.md)
> e la roadmap nella specifica architetturale.

## Stack

| Layer | Tecnologia |
|---|---|
| API | FastAPI · Python 3.12 |
| Transazionale | PostgreSQL 16 · SQLAlchemy 2.0 async · Alembic |
| Vettoriale | ChromaDB (Fase 2) |
| Knowledge Graph | Neo4j 5 (Fase 4) |
| Workflow AI | LangChain · LangGraph (Fase 3–5) |
| Cache / Broker | Redis 7 |
| Frontend | Next.js + TypeScript (Fase 7) |

## Quick start (sviluppo)

Prerequisiti: Python 3.12, Docker.

```bash
# 1. Configurazione
cp .env.example .env

# 2. Dipendenze (editable install dei package del monorepo)
make install-dev
# — oppure manualmente:
# pip install -e packages/shared -e packages/domain -e packages/application \
#             -e packages/infrastructure -e apps/api
# pip install ruff mypy pytest pytest-asyncio pytest-cov httpx

# 3. Infrastruttura locale
docker compose up -d postgres redis

# 4. Migrazioni database
alembic -c migrations/postgres/alembic.ini upgrade head

# 5. Avvio API
uvicorn datanexus_api.main:app --reload --port 8000
```

- API docs: `http://localhost:8000/docs`
- Liveness: `http://localhost:8000/health/live`
- Readiness: `http://localhost:8000/health/ready`

### Autenticazione in locale

Senza un identity provider configurato (`DNG_OIDC_ISSUER` vuoto) l'API accetta
token HS256 firmati con `DNG_DEV_JWT_SECRET` — solo in ambiente `local`/`test`:

```python
import jwt, time
token = jwt.encode(
    {"sub": "oidc|dev", "aud": "datanexus-api",
     "iat": int(time.time()), "exp": int(time.time()) + 3600},
    "change-me-locally", algorithm="HS256",
)
print(token)
```

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/me
```

In produzione la validazione è RS256 contro il JWKS dell'issuer OIDC
(Keycloak, Microsoft Entra ID, Auth0). La configurazione produzione senza
issuer viene rifiutata all'avvio.

## Comandi

```bash
make lint          # ruff check
make format        # ruff format + fix
make typecheck     # mypy strict
make test          # unit test + coverage
make migrate       # alembic upgrade head
make run           # uvicorn dev server
```

## Struttura

```text
apps/api                  FastAPI application
packages/shared           Settings, logging, exceptions, pagination
packages/domain           Modelli di dominio puri (zero deps infra)
packages/application      Use case e ports (hexagonal)
packages/infrastructure   Adapter PostgreSQL (SQLAlchemy, Alembic)
migrations/postgres       Migrazioni Alembic
deployments/docker        Dockerfile multi-stage
tests/unit                Test unitari
```

## Principi

Clean Architecture · Hexagonal ports/adapters · Dependency inversion ·
Multi-tenancy logica con isolamento fisico selettivo · Zero-trust ·
Deny by default · Observability by design.

## Licenza

Proprietaria. Vedi `LICENSE`.
