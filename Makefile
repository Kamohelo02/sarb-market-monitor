.PHONY: install lint format test build check

install:
	pip install -e ".[dev]"
	pre-commit install

lint:
	ruff check .

format:
	ruff format .

test:
	pytest

build:
	python -m build --wheel

check: lint test
