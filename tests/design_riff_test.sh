#!/usr/bin/env bash
# Runs the /design-riff board script tests under uv.
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --quiet --with pytest==8.4.2 pytest -q tests/design_riff
