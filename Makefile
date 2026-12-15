.PHONY: setup lint typecheck test check migrate

setup:
	python -m pip install -e ".[dev]"

lint:
	ruff check src tests
	ruff format --check src tests

typecheck:
	mypy src

test:
	SG_ENV=test pytest -q

check: lint typecheck test

migrate:
	alembic upgrade head
