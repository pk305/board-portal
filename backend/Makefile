# Board Portal API — backend task runner.
#
# Python runs from .venv, built by uv from pyproject.toml + uv.lock (exact
# versions and hashes), so there is no activate step and no stale-virtualenv
# "works on my machine". uv is the only package manager (document 05). Run make
# from this directory (backend/).
#
# `make` on its own lists the targets.

SHELL := /bin/bash
.DEFAULT_GOAL := help

UV       ?= uv
VENV     := .venv
PY       := $(VENV)/bin/python

# 8000 is the port the web app's NEXT_PUBLIC_GRAPHQL_URL points at.
PORT     ?= 8000
HOST     ?= 127.0.0.1
SETTINGS ?= config.settings.dev
MANAGE   := DJANGO_SETTINGS_MODULE=$(SETTINGS) $(PY) manage.py
COMPOSE  := docker compose -f ../docker-compose.yml

DEMO_PASSWORD := Demo-Board-2026!

.PHONY: help
help: ## List the targets
	@echo "Board Portal API"
	@echo
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'
	@echo
	@echo "  Override with e.g. PORT=8080, SETTINGS=config.settings.prod"

# --------------------------------------------------------------------------
# First run
# --------------------------------------------------------------------------

.PHONY: setup
setup: install env migrate seed ## First-time local setup: deps, .env, migrate, demo data
	@echo
	@echo "  Done. Run 'make dev'."

.PHONY: install
install: ## Build .venv from uv.lock (exact versions; dev tools included)
	$(UV) sync --locked

.PHONY: lock
lock: ## Re-resolve uv.lock after editing the ranges in pyproject.toml
	$(UV) lock

.PHONY: upgrade
upgrade: ## Move uv.lock to the newest versions the ranges allow, then sync
	$(UV) lock --upgrade
	$(UV) sync --locked

.PHONY: env
env: ## Copy .env.example to .env if there is none (never overwrites)
	@[ -f .env ] || { cp .env.example .env && echo "  wrote .env - set DATABASE_URL"; }

# --------------------------------------------------------------------------
# Run
# --------------------------------------------------------------------------

# ss rather than lsof: lsof can miss dual-stack listeners on :::PORT.
LISTEN_PIDS = ss -Hltnp 'sport = :$(PORT)' 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u

.PHONY: free-port
free-port: ## Kill whatever is listening on PORT (TERM, then KILL after 3s)
	@pids=$$($(LISTEN_PIDS)); \
	if [ -n "$$pids" ]; then \
		echo "  port $(PORT) in use by pid(s) $$pids - stopping"; \
		kill $$pids 2>/dev/null; \
		for i in 1 2 3 4 5 6; do \
			[ -n "$$($(LISTEN_PIDS))" ] || exit 0; \
			sleep 0.5; \
		done; \
		kill -9 $$($(LISTEN_PIDS)) 2>/dev/null; \
		sleep 0.5; \
		[ -z "$$($(LISTEN_PIDS))" ] || { \
			echo "  could not free port $(PORT) (owned by another user or Docker? try 'make down')"; exit 1; }; \
	fi

.PHONY: dev
dev: free-port ## Run the API (migrates first); GraphiQL at /graphql/
	@$(MAKE) --no-print-directory migrate
	@echo
	@echo "  GraphQL  http://$(HOST):$(PORT)/graphql/"
	@echo "  Sign in  cosec@demo.local / $(DEMO_PASSWORD)  (also chair@, director1@, ceo@, auditor@ ...)"
	@echo
	$(MANAGE) runserver $(HOST):$(PORT)

.PHONY: serve
serve: ## Run the API only, no migrate
	$(MANAGE) runserver $(HOST):$(PORT)

# --------------------------------------------------------------------------
# Database & demo data
# --------------------------------------------------------------------------

.PHONY: migrate
migrate: ## Apply migrations
	$(MANAGE) migrate --noinput

.PHONY: migrations
migrations: ## Generate migrations for changed models
	$(MANAGE) makemigrations

.PHONY: seed
seed: ## Demo users for every role plus a year of mock data: group entities, boards and committees, meetings with agendas/minutes/actions, papers (PDFs to MinIO when it is up), resolutions with votes, compliance registers, risk/KRIs/capital/treaties, evaluations, notifications and audit trail
	$(MANAGE) seed_demo

.PHONY: seed-users
seed-users: ## Demo logins only (one per role), no mock data
	$(MANAGE) seed_demo --users-only

.PHONY: seed-no-files
seed-no-files: ## Seed without uploading PDFs to object storage
	$(MANAGE) seed_demo --no-files

.PHONY: reseed
reseed: ## Empty every table and seed again (local only, no prompt)
	@case "$(SETTINGS)" in *prod*) \
		echo "  reseed is for local databases."; exit 1;; esac
	@$(MAKE) --no-print-directory migrate
	$(MANAGE) flush --noinput
	@$(MAKE) --no-print-directory seed

.PHONY: reset
reset: ## Drop the local database and rebuild it from scratch
	@$(MAKE) --no-print-directory db-drop
	@$(MAKE) --no-print-directory db-create
	@$(MAKE) --no-print-directory migrate
	@$(MAKE) --no-print-directory seed

# --------------------------------------------------------------------------
# Data migration and backups
#
# DIR is the folder of current-year papers and registers to import (document
# 06, DL9); BACKUP is a backup folder written by `make backup`. See
# ops/backup/RUNBOOK.md.
# --------------------------------------------------------------------------

.PHONY: migrate-data-check
migrate-data-check: ## Validate an import folder without changing anything (DIR=...)
	@[ -n "$(DIR)" ] || { echo "  usage: make migrate-data-check DIR=path/to/import"; exit 1; }
	$(MANAGE) import_portal_data $(DIR) --dry-run

.PHONY: migrate-data
migrate-data: ## Import papers and registers from a folder (DIR=...); run migrate-data-check first
	@[ -n "$(DIR)" ] || { echo "  usage: make migrate-data DIR=path/to/import"; exit 1; }
	$(MANAGE) import_portal_data $(DIR)

.PHONY: backup
backup: ## Back up the database and papers (ops/backup/backup.sh, reads .env)
	cd .. && ENV_FILE=backend/.env ops/backup/backup.sh

.PHONY: restore-test
restore-test: ## Restore BACKUP=... into a scratch database, verify it, then drop it
	@[ -n "$(BACKUP)" ] || { echo "  usage: make restore-test BACKUP=path/to/backup"; exit 1; }
	cd .. && ENV_FILE=backend/.env DJANGO_SETTINGS_MODULE=$(SETTINGS) ops/backup/restore.sh \
		--target-db portal_restore_test --replace --drop-after $(abspath $(BACKUP))

# The API connects with DATABASE_URL and nothing else, so these targets read
# the role, database and host out of that one string rather than carrying a
# second set of defaults that can drift. They are the only targets that need a
# Postgres superuser: override with PGADMIN_USER, export PGPASSWORD where the
# server will not trust you, or override a parsed field, e.g. DB_NAME=other.

DOTENV ?= .env

DATABASE_URL ?= $(shell sed -nE "s|^[[:space:]]*DATABASE_URL[[:space:]]*=[[:space:]]*['\"]?([^'\"[:space:]]+)['\"]?.*|\1|p" $(DOTENV) 2>/dev/null | tail -n 1)

DB_FIELD = $(shell printf '%s' '$(DATABASE_URL)' | sed -nE $(1))

DB_USER      ?= $(call DB_FIELD,"s|^[^:]+://([^:@/]+).*|\1|p")
DB_PASSWORD  ?= $(call DB_FIELD,"s|^[^:]+://[^:@/]+:(.*)@[^@]*|\1|p")
DB_NAME      ?= $(call DB_FIELD,"s|^[^:]+://.*@[^@/]+/([^?]+).*|\1|p")
PGHOST       ?= $(or $(call DB_FIELD,"s|^[^:]+://.*@([^@:/]+).*|\1|p"),localhost)
PGPORT       ?= $(or $(call DB_FIELD,"s|^[^:]+://.*@[^@/]*:([0-9]+)/.*|\1|p"),5432)
PGADMIN_USER ?= postgres
PSQL_ADMIN    = psql -h $(PGHOST) -p $(PGPORT) -U $(PGADMIN_USER) -v ON_ERROR_STOP=1

.PHONY: db-guard
db-guard:
	@[ -n "$(DB_NAME)" ] && [ -n "$(DB_USER)" ] || { \
		echo "  Could not read DATABASE_URL from $(DOTENV), and none is set"; \
		echo "  in the environment. Run: make env"; \
		exit 1; }

.PHONY: db-create
db-create: db-guard ## Create the role and database (needs a Postgres superuser)
	@$(PSQL_ADMIN) -d postgres -tAc \
		"SELECT 1 FROM pg_roles WHERE rolname='$(DB_USER)'" | grep -q 1 \
		|| $(PSQL_ADMIN) -d postgres -c \
			"CREATE ROLE $(DB_USER) LOGIN PASSWORD '$(DB_PASSWORD)' CREATEDB;"
	@$(PSQL_ADMIN) -d postgres -tAc \
		"SELECT 1 FROM pg_database WHERE datname='$(DB_NAME)'" | grep -q 1 \
		|| $(PSQL_ADMIN) -d postgres -c \
			"CREATE DATABASE $(DB_NAME) OWNER $(DB_USER);"
	@echo "  $(DB_NAME) ready for $(DB_USER)@$(PGHOST):$(PGPORT)"

.PHONY: db-drop
db-drop: db-guard ## Drop the local database and its test database
	@case "$(SETTINGS)" in *prod*) \
		echo "  db-drop is for local databases."; exit 1;; esac
	@$(PSQL_ADMIN) -d postgres -c \
		"DROP DATABASE IF EXISTS $(DB_NAME) WITH (FORCE);" >/dev/null
	@$(PSQL_ADMIN) -d postgres -c \
		"DROP DATABASE IF EXISTS test_$(DB_NAME) WITH (FORCE);" >/dev/null
	@echo "  dropped $(DB_NAME) and test_$(DB_NAME)"

.PHONY: db-shell
db-shell: ## psql as the application role
	$(MANAGE) dbshell

.PHONY: shell
shell: ## Django shell
	$(MANAGE) shell

.PHONY: superuser
superuser: ## Create a Django superuser (system administrator)
	$(MANAGE) createsuperuser

# --------------------------------------------------------------------------
# Background processing
#
# Locally CELERY_TASK_ALWAYS_EAGER is on, so `make dev` alone is enough unless
# you are working on the queue itself (then you need Redis).
# --------------------------------------------------------------------------

.PHONY: worker
worker: ## Run a Celery worker
	DJANGO_SETTINGS_MODULE=$(SETTINGS) CELERY_TASK_ALWAYS_EAGER=false \
		$(VENV)/bin/celery -A config worker --loglevel=INFO

.PHONY: beat
beat: ## Run the Celery beat scheduler (reminders, overdue escalation)
	DJANGO_SETTINGS_MODULE=$(SETTINGS) $(VENV)/bin/celery -A config beat --loglevel=INFO

# --------------------------------------------------------------------------
# Schema
# --------------------------------------------------------------------------

.PHONY: schema
schema: ## Export the GraphQL SDL to schema.graphql (the web app's codegen reads this)
	$(MANAGE) write_graphql_schema schema.graphql

# --------------------------------------------------------------------------
# Quality gate — `make check` is what CI runs
# --------------------------------------------------------------------------

.PHONY: check
check: migrations-check deploy-check test audit ## Everything CI runs
	@echo
	@echo "  All checks passed."

.PHONY: test
test: ## Django test suite (the role needs CREATEDB)
	$(MANAGE) test

.PHONY: migrations-check
migrations-check: ## Fail if models and migrations have drifted
	$(MANAGE) makemigrations --check --dry-run

.PHONY: deploy-check
# Placeholders let the check run without real secrets; prod.py's start-up
# checks (keys, storage, SMTP) see them as set, so they are exercised too.
deploy-check: ## Django's production security checks
	DJANGO_SETTINGS_MODULE=config.settings.prod \
	DJANGO_SECRET_KEY=$${DJANGO_SECRET_KEY:-pLaceh0lder-K3y-f0r-check-only-Xq7Zt2Bw9Rm4Vn6Ls8Jd3Fg5Hk} \
	JWT_SIGNING_KEY=$${JWT_SIGNING_KEY:-An0ther-pLaceh0lder-f0r-check-only-Rm4Vn6Ls8Jd3Fg5HkXq7Zt2Bw9} \
	FIELD_ENCRYPTION_KEY=$${FIELD_ENCRYPTION_KEY:-ZGVwbG95LWNoZWNrLXBsYWNlaG9sZGVyLW9ubHktMzI=} \
	STORAGE_ENDPOINT_URL=$${STORAGE_ENDPOINT_URL:-https://objects.storage.invalid} \
	STORAGE_BUCKET=$${STORAGE_BUCKET:-board-portal-check} \
	STORAGE_ACCESS_KEY=$${STORAGE_ACCESS_KEY:-check-only-access-key} \
	STORAGE_SECRET_KEY=$${STORAGE_SECRET_KEY:-check-only-secret-Xq7Zt2Bw9Rm4Vn6Ls8} \
	EMAIL_BACKEND=$${EMAIL_BACKEND:-django.core.mail.backends.smtp.EmailBackend} \
	EMAIL_HOST=$${EMAIL_HOST:-smtp.mail.invalid} \
	DEFAULT_FROM_EMAIL="$${DEFAULT_FROM_EMAIL:-Board Portal <no-reply@mail.invalid>}" \
	DJANGO_SECURE_SSL_REDIRECT=$${DJANGO_SECURE_SSL_REDIRECT:-true} \
		$(PY) manage.py check --deploy --fail-level WARNING

# pip-audit reads the exact, hashed versions exported from uv.lock (runtime and
# dev groups), so it checks what is installed, not the ranges in pyproject.toml.
# --strict also fails if a package cannot be checked.
.PHONY: audit
audit: ## Check locked dependencies for published vulnerabilities (pip-audit)
	@reqs=$$(mktemp); trap 'rm -f "$$reqs"' EXIT; \
		$(UV) export --locked --all-groups --no-emit-project --format requirements-txt --quiet -o "$$reqs" \
		&& $(UV) run --locked pip-audit --strict --disable-pip --require-hashes -r "$$reqs"

# --------------------------------------------------------------------------
# Docker (backend services only)
# --------------------------------------------------------------------------

API_SERVICES := db redis minio minio-init api worker beat

.PHONY: up
up: ## Postgres, Redis, MinIO, API, worker and beat in Docker
	@echo "  API    http://127.0.0.1:8000/graphql/"
	@echo "  MinIO  http://127.0.0.1:9001"
	@echo
	$(COMPOSE) up --build -d $(API_SERVICES)

.PHONY: up-seed
up-seed: ## Seed demo data inside the running Docker stack
	$(COMPOSE) exec api python manage.py seed_demo --force

.PHONY: storage
storage: ## Only MinIO (+ bucket), so `make dev` papers are viewable
	$(COMPOSE) up -d minio minio-init

.PHONY: logs
logs: ## Follow the backend containers' logs
	$(COMPOSE) logs -f --tail=100 api worker beat

.PHONY: down
down: ## Stop the backend containers
	$(COMPOSE) stop $(API_SERVICES)

.PHONY: clean
clean: ## Remove caches and build artefacts
	rm -rf staticfiles
	find . -type d -name __pycache__ -not -path "*/.venv/*" -exec rm -rf {} + 2>/dev/null || true
