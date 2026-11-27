#!/bin/sh
# GitHub Copilot only. pre-tool-use.awk decides the call: it approves `view` of
# this plugin's own files and the strict form of a vendored script run, and it
# denies a bstack agent dispatch on a model the user did not save. Anything else
# gets no output and takes the normal permission flow.
# Copilot denies the call when this hook exits non-zero, so every path exits 0.
# A failed awk run prints its error to stderr, and its output is dropped.
out=$(LC_ALL=C BSTACK_ROOT="${COPILOT_PLUGIN_ROOT%/}" BSTACK_REAL_ROOT="$(cd "$COPILOT_PLUGIN_ROOT" && pwd -P)" \
  BSTACK_SHEET="${COPILOT_HOME:-$HOME/.copilot}/bstack-models.md" \
  BSTACK_SHEET_READER="${COPILOT_PLUGIN_ROOT}/skills/setup-bstack/scripts/read-sheet.sh" \
  awk -f "${COPILOT_PLUGIN_ROOT}/hooks/json.awk" \
  -f "${COPILOT_PLUGIN_ROOT}/skills/setup-bstack/scripts/sheet.awk" \
  -f "${COPILOT_PLUGIN_ROOT}/hooks/script-contracts.awk" \
  -f "${COPILOT_PLUGIN_ROOT}/hooks/pre-tool-use.awk") || out=
[ -z "$out" ] || printf '%s\n' "$out"
exit 0
