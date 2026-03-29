# ForgeWatch — Makefile
# All docker compose commands use the repo root as --project-directory
# so relative paths in compose files resolve correctly.

# Paths inside compose files are relative to the compose file's own directory (deploy/docker/).
# Do NOT add --project-directory here; it would break the ../../ relative paths.
COMPOSE_DEV  := docker compose -f deploy/docker/compose.dev.yml
COMPOSE_PROD := docker compose -f deploy/docker/compose.prod.yml

# ── Default ────────────────────────────────────────────────────────────────

.DEFAULT_GOAL := help

.PHONY: help
help:
	@echo ""
	@echo "ForgeWatch — available targets"
	@echo ""
	@echo "  Dev (Postgres + hot-reload)"
	@echo "    dev-up        Start dev stack in the background"
	@echo "    dev-down      Stop and remove dev containers"
	@echo "    dev-build     Rebuild dev image"
	@echo "    dev-restart   Restart the core service only"
	@echo "    dev-logs      Tail core logs"
	@echo "    dev-ps        Show dev container status"
	@echo "    dev-shell     Open bash shell in core container"
	@echo "    dev-db-shell  Open psql in the Postgres container"
	@echo ""
	@echo "  Prod (gunicorn + SQLite default)"
	@echo "    prod-up       Start prod stack in the background"
	@echo "    prod-down     Stop and remove prod containers"
	@echo "    prod-build    Rebuild prod image"
	@echo "    prod-restart  Restart the core service only"
	@echo "    prod-logs     Tail core logs"
	@echo "    prod-ps       Show prod container status"
	@echo "    prod-shell    Open bash shell in core container"
	@echo ""
	@echo "  Database"
	@echo "    migrate-dev   Run alembic upgrade head (dev)"
	@echo "    migrate-prod  Run alembic upgrade head (prod)"
	@echo "    makemigration MSG='...'  Generate a new alembic revision (dev)"
	@echo ""
	@echo "  Quality"
	@echo "    test          Run pytest inside dev container"
	@echo "    lint          Run ruff check inside dev container"
	@echo "    format        Run ruff format inside dev container"
	@echo ""
	@echo "  Cleanup"
	@echo "    clean-dev     Stop dev stack and remove volumes"
	@echo "    clean-prod    Stop prod stack and remove volumes"
	@echo "    clean         Clean both stacks"
	@echo ""

# ── Dev ────────────────────────────────────────────────────────────────────

.PHONY: dev-up
dev-up:
	$(COMPOSE_DEV) up -d

.PHONY: dev-down
dev-down:
	$(COMPOSE_DEV) down

.PHONY: dev-build
dev-build:
	$(COMPOSE_DEV) build --no-cache

.PHONY: dev-restart
dev-restart:
	$(COMPOSE_DEV) restart forgewatch-core

.PHONY: dev-logs
dev-logs:
	$(COMPOSE_DEV) logs -f forgewatch-core

.PHONY: dev-ps
dev-ps:
	$(COMPOSE_DEV) ps

.PHONY: dev-shell
dev-shell:
	$(COMPOSE_DEV) exec forgewatch-core bash

.PHONY: dev-db-shell
dev-db-shell:
	$(COMPOSE_DEV) exec forgewatch-postgres psql -U forgewatch -d forgewatch

# ── Prod ───────────────────────────────────────────────────────────────────

.PHONY: prod-up
prod-up:
	$(COMPOSE_PROD) up -d

.PHONY: prod-down
prod-down:
	$(COMPOSE_PROD) down

.PHONY: prod-build
prod-build:
	$(COMPOSE_PROD) build --no-cache

.PHONY: prod-restart
prod-restart:
	$(COMPOSE_PROD) restart forgewatch-core

.PHONY: prod-logs
prod-logs:
	$(COMPOSE_PROD) logs -f forgewatch-core

.PHONY: prod-ps
prod-ps:
	$(COMPOSE_PROD) ps

.PHONY: prod-shell
prod-shell:
	$(COMPOSE_PROD) exec forgewatch-core bash

# ── Database migrations ────────────────────────────────────────────────────

.PHONY: migrate-dev
migrate-dev:
	$(COMPOSE_DEV) exec forgewatch-core alembic upgrade head

.PHONY: migrate-prod
migrate-prod:
	$(COMPOSE_PROD) exec forgewatch-core alembic upgrade head

.PHONY: makemigration
makemigration:
	@if [ -z "$(MSG)" ]; then echo "Usage: make makemigration MSG='describe your change'"; exit 1; fi
	$(COMPOSE_DEV) exec forgewatch-core alembic revision --autogenerate -m "$(MSG)"

# ── Quality ────────────────────────────────────────────────────────────────

.PHONY: test
test:
	$(COMPOSE_DEV) exec forgewatch-core pytest tests/ -v

.PHONY: lint
lint:
	$(COMPOSE_DEV) exec forgewatch-core ruff check forgewatch_core/

.PHONY: format
format:
	$(COMPOSE_DEV) exec forgewatch-core ruff format forgewatch_core/

# ── Cleanup ────────────────────────────────────────────────────────────────

.PHONY: clean-dev
clean-dev:
	$(COMPOSE_DEV) down -v --remove-orphans

.PHONY: clean-prod
clean-prod:
	$(COMPOSE_PROD) down -v --remove-orphans

.PHONY: clean
clean: clean-dev clean-prod
