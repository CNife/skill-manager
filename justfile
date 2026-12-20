default:
    @just --list

lint:
    uv run ruff check .
    uv run ruff format --check .

format:
    uv run ruff format .

test:
    uv run pytest

check: lint test
