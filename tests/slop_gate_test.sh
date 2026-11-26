#!/usr/bin/env bash
# Runs the slop gate's pytest suite under uv.
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --quiet --with pytest==8.4.2 pytest -q tests/slop_gate
