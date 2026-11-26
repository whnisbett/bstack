#!/usr/bin/env bash
# Fixture test for bin/bstack-watch: two fake streams, one finished, one with a partial last line.
set -uo pipefail
W=$(cd "$(dirname "$0")/.." && pwd)/bin/bstack-watch
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FAILS=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; FAILS=$((FAILS + 1)); fi; }
cat > "$T/stream-X.jsonl" <<'J'
{"type":"system","subtype":"init"}
{"type":"assistant","message":{"id":"m1","usage":{"output_tokens":40},"content":[{"type":"tool_use","name":"Read","input":{"file_path":"context/ticket.md"}}]}}
{"type":"assistant","message":{"id":"m2","usage":{"output_tokens":60},"content":[{"type":"text","text":"Plan: build coverage_by_window first."}]}}
{"type":"result","subtype":"success","num_turns":2,"total_cost_usd":0.42}
J
printf '%s\n%s' '{"type":"assistant","message":{"usage":{"output_tokens":5},"content":[{"type":"tool_use","name":"Glob","input":{"pattern":"**/*.tf"}}]}}' '{"type":"assistant","message":{"content":[{"type":"te' > "$T/stream-Y.jsonl"
COLUMNS=200 LINES=20 out=$("$W" "$T" --once)
check "finished side shows DONE and cost" "echo \"\$out\" | grep -q 'DONE success \$0.42'"
check "tool calls are listed" "echo \"\$out\" | grep -q '> Read file_path=context/ticket.md' && echo \"\$out\" | grep -q '> Glob pattern=\*\*/\*.tf'"
check "text is listed" "echo \"\$out\" | grep -q 'Plan: build coverage_by_window first.'"
check "partial last line is skipped, counts stay right" "echo \"\$out\" | grep -q 'calls 1  tools 1  elapsed'"
check "full view writes unblinded" "[ -s \"$T/unblinded\" ]"
rm "$T/unblinded"
out=$("$W" "$T" --once --blind)
check "blind view hides content" "! echo \"\$out\" | grep -q 'coverage_by_window' && echo \"\$out\" | grep -q 'calls 2'"
check "blind view writes nothing" "[ ! -e \"$T/unblinded\" ]"
[ "$FAILS" = 0 ]
