UV := $(shell command -v uv || echo $(HOME)/.local/bin/uv)

.PHONY: setup migrate seed dev jobs check check-migrations

setup:
	cd backend && $(UV) sync
	cd backend && $(UV) run python -m app.cli init-env

migrate:
	cd backend && $(UV) run alembic upgrade head

seed: migrate
	cd backend && $(UV) run python -m app.cli seed

jobs:
	cd backend && $(UV) run python -m app.jobs

dev:
	cd backend && $(UV) run uvicorn app.main:create_app --factory --reload --port 8000 --no-access-log

check: check-migrations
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
		export ENV=local DATABASE_URL=sqlite:///$$dir/check.db DATA_ENCRYPTION_KEYS=x \
			NIK_HMAC_KEY=x OTP_HMAC_KEY=x ADMIN_ALERT_EMAIL=ci@localhost && \
		$(UV) run alembic upgrade head && $(UV) run alembic check; \
		status=$$?; rm -rf $$dir; exit $$status
