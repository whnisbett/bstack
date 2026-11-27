#!/usr/bin/env bash
# Runs the /show-and-tell pytest suite under uv. The browser test skips when no Chrome is installed.
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --quiet --with pytest==8.4.2 pytest -q tests/show_and_tell
