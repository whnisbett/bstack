#!/usr/bin/env bash
# Runs the slop gate's pytest suite under uv. The gate calls ruff, so the pinned ruff comes too.
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --quiet --with pytest==8.4.2 --with ruff==0.15.12 pytest -q tests/slop_gate
