#!/usr/bin/env bash
# Fixture tests for bin/bstack gripe: a fake transcript, temp BSTACK_HOME and a temp bstack repo.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=$SRC/bin/bstack
PASS=0 FAILS=0
check() { if eval "$2"; then PASS=$((PASS + 1)); echo "ok   $1"; else FAILS=$((FAILS + 1)); echo "FAIL $1"; echo "     $2"; fi; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export BSTACK_HOME=$T/bh CLAUDE_HOME=$T/ch BSTACK_REPO=$T/bstack
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
mkdir -p "$T/bh" "$T/ch/projects/p/s1abcdefg/subagents" "$T/repo" "$T/bstack"
echo live-9 > "$T/bh/CURRENT"
git -C "$T/repo" init -q && git -C "$T/repo" commit -q --allow-empty -m base
git -C "$T/bstack" init -q -b main && git -C "$T/bstack" config core.hooksPath /dev/null && git -C "$T/bstack" commit -q --allow-empty -m base
echo '{"x":1}' > "$T/ch/projects/p/s1abcdefg/subagents/agent-1.jsonl"
TR=$T/ch/projects/p/s1abcdefg.jsonl
{
  echo "{\"type\":\"user\",\"cwd\":\"$T/repo\",\"timestamp\":\"2026-11-26T10:00:00Z\",\"message\":{\"content\":\"SECRET-EARLY-PROMPT\"}}"
  echo '{"type":"user","timestamp":"2026-11-26T10:01:00Z","message":{"content":"<command-name>/bstack:envoy</command-name><command-args>BILLY-42 SECRET-ARGS</command-args>"}}'
  for i in 1 2 3; do echo "{\"type\":\"assistant\",\"message\":{\"model\":\"m-1\",\"content\":[{\"type\":\"tool_use\",\"id\":\"e$i\",\"name\":\"Edit\",\"input\":{\"file_path\":\"$T/repo/src/a$i.py\",\"new_string\":\"SECRET-CODE\"}}]}}"; done
  echo '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"e3","content":"SECRET-RESULT"}]}}'
  echo '{"type":"user","message":{"content":"<system-reminder>SECRET-REMINDER</system-reminder>"}}'
  echo '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"s1","name":"mcp__claude_ai_Slack__slack_send_message","input":{"text":"SECRET-SLACK"}}]}}'
  echo '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"s1","is_error":true,"content":"denied"}]}}'
  echo '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"b1","name":"Bash","input":{"command":"git -C /x push origin main"}}]}}'
  echo '{"type":"assistant","timestamp":"2026-11-26T10:09:00Z","message":{"content":[{"type":"text","text":"SECRET-REPLY"}]}}'
} > "$TR"

out=$("$B" gripe new "envoy opened the PR without running tests" --transcript "$TR" 2>&1); rc=$?
G=$(echo "$out" | head -1); S=$G/summary.md; ID=$(basename "$G")
check "new files a gripe folder and prints its summary" "[ $rc = 0 ] && [ -f $S ] && echo \"\$out\" | grep -q 'envoy opened the PR'"
check "the gripe id carries the session prefix" "echo $ID | grep -qE '^[0-9]{8}-[0-9]{6}-s1abcdef$'"
check "raw transcript and subagents are copied into the gripe" "[ -f $G/raw/s1abcdefg.jsonl ] && [ -f $G/raw/subagents/agent-1.jsonl ] && [ ! -e $G/raw.tmp ]"
check "the index gets one line" "[ \$(wc -l < $T/bh/gripes/index.jsonl) = 1 ] && grep -q '\"id\": \"$ID\"' $T/bh/gripes/index.jsonl"
check "the trace starts at the typed skill" "grep -q '| 1 | typed /bstack:envoy |' $S && ! grep -q \"billy's prompt\" $S"
check "repeats collapse by folder" "grep -q '| 2 | Edit ×3 | \`$T/repo/src/\` |' $S"
check "external writes show system and action, errors flagged" "grep -q 'external: claude_ai_Slack: slack_send_message | error' $S && grep -q 'external: git push' $S"
check "context: skill, trigger, tag, model, repo" "grep -q '| skill | bstack:envoy (typed) |' $S && grep -q '| installed tag | live-9 |' $S && grep -q '| model | m-1 |' $S && grep -q '| repo | repo |' $S"
check "no message text, tool output or skill args in the summary" "! grep -q SECRET $S"
check "skill args stay in meta.json" "grep -q 'SECRET-ARGS' $G/meta.json"

out=$("$B" gripe list 2>&1)
check "list shows the open gripe" "echo \"\$out\" | grep -q \"$ID  open\""
git -C "$T/bstack" commit -q --allow-empty -m "envoy: run tests before the PR (fixes gripe-$ID)"
out=$("$B" gripe list 2>&1)
check "a main commit mentioning gripe-<id> closes it" "echo \"\$out\" | grep -q 'no open gripes'"
out=$("$B" gripe list --all 2>&1)
check "list --all shows it fixed with the commit" "echo \"\$out\" | grep -q \"$ID  fixed in \""
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
