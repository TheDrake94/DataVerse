# ── Stage 1: builder ─────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build
RUN pip install --no-cache-dir --upgrade pip

# Copy only dependency manifests first (layer caching)
COPY packages/shared/pyproject.toml packages/shared/pyproject.toml
COPY packages/domain/pyproject.toml packages/domain/pyproject.toml
COPY packages/application/pyproject.toml packages/application/pyproject.toml
COPY packages/infrastructure/pyproject.toml packages/infrastructure/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml

# Copy sources
COPY packages packages
COPY apps/api apps/api
COPY migrations migrations

RUN pip install --no-cache-dir --prefix=/install \
    ./packages/shared ./packages/domain ./packages/application \
    ./packages/infrastructure ./apps/api

# ── Stage 2: runtime ─────────────────────────────────────────
FROM python:3.12-slim

RUN groupadd -r datanexus && useradd -r -g datanexus datanexus
WORKDIR /app

COPY --from=builder /install /usr/local
COPY --from=builder /build/migrations migrations

USER datanexus
EXPOSE 8000

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

CMD ["uvicorn", "datanexus_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
