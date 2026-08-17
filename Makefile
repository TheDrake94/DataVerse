# DataNexus Graph — developer commands
# On Windows use `make` from Git Bash or WSL, or run the commands manually.

PY ?= python
PIP ?= $(PY) -m pip

PACKAGES = packages/shared packages/domain packages/application packages/infrastructure
APPS = apps/api

.PHONY: install install-dev lint format typecheck test test-integration \
        migrate run compose-up compose-down clean

install:
	$(PIP) install $(foreach p,$(PACKAGES) $(APPS),-e $(p))

install-dev: install
	$(PIP) install ruff mypy pytest pytest-asyncio pytest-cov httpx bandit pip-audit

lint:
	$(PY) -m ruff check packages apps tests

format:
	$(PY) -m ruff format packages apps tests
	$(PY) -m ruff check --fix packages apps tests

typecheck:
	$(PY) -m mypy packages apps

test:
	$(PY) -m pytest tests/unit --cov --cov-report=term-missing

test-integration:
	$(PY) -m pytest tests/integration -m integration

migrate:
	alembic -c migrations/postgres/alembic.ini upgrade head

run:
	uvicorn datanexus_api.main:app --reload --port 8000

compose-up:
	docker compose up -d postgres redis

compose-down:
	docker compose down

clean:
	$(PY) -c "import shutil,glob;[shutil.rmtree(p,ignore_errors=True) for p in glob.glob('**/__pycache__',recursive=True)+['.mypy_cache','.ruff_cache','.pytest_cache','htmlcov']]"
