UV := $(shell command -v uv || echo $(HOME)/.local/bin/uv)

# Only to import the app for tooling; never used to run it.
TOOL_ENV := ENV=local DATA_ENCRYPTION_KEYS=x NIK_HMAC_KEY=x OTP_HMAC_KEY=x \
	ADMIN_ALERT_EMAIL=ci@localhost

.PHONY: setup migrate seed dev dev-api dev-web jobs types check check-backend check-web \
	check-types check-migrations

setup:
	cd backend && $(UV) sync
	cd backend && $(UV) run python -m app.cli init-env
	cd frontend && pnpm install

migrate:
	cd backend && $(UV) run alembic upgrade head

seed: migrate
	cd backend && $(UV) run python -m app.cli seed

jobs:
	cd backend && $(UV) run python -m app.jobs

# API, jobs, and web together; Ctrl+C stops all three.
dev:
	$(MAKE) -j3 dev-api jobs dev-web

dev-api:
	cd backend && $(UV) run uvicorn app.main:create_app --factory --reload --port 8000 --no-access-log

dev-web:
	cd frontend && pnpm dev

# Regenerate the typed web client from the API's OpenAPI document.
types:
	mkdir -p var
	cd backend && $(TOOL_ENV) $(UV) run python -m app.cli dump-openapi > ../var/openapi.json
	cd frontend && pnpm types

check: check-backend check-types check-web

check-types:
	mkdir -p var && rm -rf var/api-before && cp -r frontend/src/lib/api var/api-before
	$(MAKE) types
	diff -r var/api-before frontend/src/lib/api

check-web:
	cd frontend && pnpm check && pnpm lint && pnpm test && pnpm build
	cd frontend && pnpm audit --audit-level=high

check-backend: check-migrations
	cd backend && $(UV) run ruff check .
	cd backend && $(UV) run ruff format --check .
	cd backend && $(UV) run mypy app tests migrations
	cd backend && $(UV) run pytest --cov=app --cov-fail-under=80
	# Pillow ImageMath crash on crafted TIFF: no fix released; we never use ImageMath and only
	# decode JPEG/PNG/WebP (app/core/files.py). Remove once a patched Pillow exists.
	cd backend && $(UV) run pip-audit --ignore-vuln CVE-2026-137940

# Fresh database: every migration applies and the models match them.
check-migrations:
	cd backend && dir=$$(mktemp -d) && \
		export $(TOOL_ENV) DATABASE_URL=sqlite:///$$dir/check.db && \
		$(UV) run alembic upgrade head && $(UV) run alembic check; \
		status=$$?; rm -rf $$dir; exit $$status
