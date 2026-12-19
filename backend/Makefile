.PHONY: install dev fmt lint typecheck test coverage migrate seed run up down ci

install:  ## install runtime + dev dependencies
	pip install -e ".[dev]"

dev: up migrate seed run  ## full local loop: services, schema, seed, serve

fmt:  ## format + autofix lint
	ruff check --fix src tests
	ruff format src tests

lint:  ## ruff (CI gate)
	ruff check src tests

typecheck:  ## mypy (CI gate)
	mypy src/angaza

test:  ## full suite
	pytest

coverage:  ## suite + report (gate: >=90% core/identity/db)
	pytest --cov --cov-report=term --cov-report=html:htmlcov

migrate:  ## alembic upgrade head
	alembic upgrade head

seed:  ## idempotent role/permission seed
	python -m angaza.scripts.seed

up:  ## start dev services (requires docker)
	docker compose -f ../deploy/docker/docker-compose.yml up -d

down:  ## stop dev services
	docker compose -f ../deploy/docker/docker-compose.yml down

run:  ## uvicorn on :8000
	uvicorn angaza.main:app --reload --port 8000


ci: lint typecheck coverage  ## complete Stage 0 CI gates
