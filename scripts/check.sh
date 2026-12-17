#!/usr/bin/env bash
# Everything that must pass before every commit: lint, format, the offline
# tests with branch coverage, and the coverage floor for each package.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run ruff check .
uv run ruff format --check .
uv run pytest --cov --cov-report=term --cov-report=json:coverage.json --cov-fail-under=95
uv run python scripts/coverage_per_package.py coverage.json
