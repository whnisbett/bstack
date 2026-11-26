#!/usr/bin/env bash
# PreToolUse guard (Bash matcher): enforces two CLAUDE.md rules deterministically.
# 1. `sky logs` / `sky jobs logs` never run — they stream forever and block the tool.
# 2. Mutating infra commands never run from a bare tool call — they must be written
#    into a reviewable script first (billy reads it, then the script runs). A script
#    invocation like `bash runbook.sh` matches no pattern here, so it passes.
# Ceiling: pure text match on the command string, so a quoted mention (echo "gcloud
# ... create") false-positives, and DML smuggled into `bq query` passes. Good enough.

cmd=$(jq -r '.tool_input.command // empty')

deny() {
  jq -cn --arg r "$1" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
  exit 0
}

if echo "$cmd" | grep -qE '(^|[^a-zA-Z_-])sky +(jobs +)?logs\b'; then
  deny "sky logs streams indefinitely and blocks the Bash tool. Use sky status or sky jobs queue instead."
fi

MUTATING='(^|[^a-zA-Z_-])(alembic +upgrade|kubectl +(apply|create|delete|edit|patch|scale|replace|drain|cordon|uncordon|rollout|set|label|annotate|taint)|gcloud\b[^;|&]*\b(create|delete|update|deploy|enable|disable|set-iam-policy|add-iam-policy-binding|remove-iam-policy-binding|start|stop|restart|resize|import)|gsutil +(-[a-zA-Z]+ +)*(cp|mv|rm|rsync|mb|rb|setmeta|acl|iam)|bq +(mk|rm|update|load|cp|insert))\b'

if echo "$cmd" | grep -qE "$MUTATING"; then
  deny "Infra mutation from a bare tool call is blocked (CLAUDE.md infra rule). Write the exact commands into a reviewable script, give billy the path to read, then run the script."
fi

exit 0
