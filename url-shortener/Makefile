.PHONY: start install test lint format

start:
	uv run fastapi dev

install:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .