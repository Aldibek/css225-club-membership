# Shortcuts. Run from the project root. Requires a configured backend/.env.
PY := backend/.venv/bin/python
.PHONY: install db migrate seed run test lint format

install:            ## create the virtualenv and install dependencies
	python3 -m venv backend/.venv
	$(PY) -m pip install -r backend/requirements-dev.txt

db:                 ## create the app and test databases (local PostgreSQL)
	-createdb club_membership
	-createdb club_membership_test

migrate:            ## apply Alembic migrations
	cd backend && .venv/bin/alembic upgrade head

seed:               ## load demo data (wipes existing data)
	cd backend && .venv/bin/python -m scripts.seed --reset

run:                ## start the app on http://127.0.0.1:8000
	cd backend && .venv/bin/uvicorn app.main:app --reload

test:               ## run the automated tests (separate test database)
	cd backend && .venv/bin/python -m pytest

lint:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .

format:
	cd backend && .venv/bin/ruff check . --fix && .venv/bin/ruff format .
