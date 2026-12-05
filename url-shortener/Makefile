.PHONY: start install test lint format

start:
	uv run fastapi dev

install:
	uv sync

test:
	uv run python -m unittest discover -s tests -v

lint:
	uv run ruff check .

format:
	uv run ruff format .
