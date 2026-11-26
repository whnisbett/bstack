#!/usr/bin/env bash
# Fixture tests for bin/bstack gripe: a fake transcript, a fake gh, temp BSTACK_HOME.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=$SRC/bin/bstack
PASS=0 FAILS=0
check() { if eval "$2"; then PASS=$((PASS + 1)); echo "ok   $1"; else FAILS=$((FAILS + 1)); echo "FAIL $1"; echo "     $2"; fi; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export BSTACK_HOME=$T/bh CLAUDE_HOME=$T/ch BSTACK_GH=$T/fake-gh
mkdir -p "$T/bh" "$T/ch/projects/p/s1/subagents" "$T/repo"
echo live-9 > "$T/bh/CURRENT"
git -C "$T/repo" init -q && git -C "$T/repo" -c user.name=t -c user.email=t@t commit -q --allow-empty -m base
echo '{"x":1}' > "$T/ch/projects/p/s1/subagents/agent-1.jsonl"
TR=$T/ch/projects/p/s1.jsonl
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
cat > "$BSTACK_GH" <<EOF
#!/usr/bin/env bash
echo "\$*" >> $T/gh.log
[ "\$1 \$2" = "issue create" ] && echo "https://github.com/whnisbett/bstack/issues/7"
exit 0
EOF
chmod +x "$BSTACK_GH"

out=$("$B" gripe new "envoy opened the PR without running tests" --transcript "$TR" 2>&1); rc=$?
D=$(echo "$out" | head -1); I=$D/issue.md
check "new writes a draft and prints it" "[ $rc = 0 ] && [ -f $I ] && echo \"\$out\" | grep -q 'envoy opened the PR'"
check "the window starts at the typed skill" "grep -q '| 1 | typed /bstack:envoy |' $I && ! grep -q \"billy's prompt\" $I"
check "repeats collapse by folder" "grep -q '| 2 | Edit ×3 | \`$T/repo/src/\` |' $I"
check "external writes show system and action, errors flagged" "grep -q 'external: claude_ai_Slack: slack_send_message | error' $I && grep -q 'external: git push' $I"
check "context fields: skill, trigger, tag, model, repo" "grep -q '| skill | bstack:envoy (typed) |' $I && grep -q '| installed tag | live-9 |' $I && grep -q '| model | m-1 |' $I && grep -q '| repo | repo |' $I"
check "no message text, tool output or skill args in the issue" "! grep -q SECRET $I"
check "skill args stay in local meta.json" "grep -q 'SECRET-ARGS' $D/meta.json"
check "system reminders are not counted as prompts" "! grep -q REMINDER $I"

"$B" gripe post "$D" >/dev/null 2>&1; rc=$?
check "post creates the label and the issue on whnisbett/bstack" "[ $rc = 0 ] && grep -q 'label create gripe --repo whnisbett/bstack' $T/gh.log && grep -q 'issue create --repo whnisbett/bstack --label gripe' $T/gh.log"
check "post moves the draft to gripes/<issue> with the raw transcript and subagents" "[ -f $T/bh/gripes/7/raw/s1.jsonl ] && [ -f $T/bh/gripes/7/raw/subagents/agent-1.jsonl ] && [ ! -d $D ] && jq -e '.issue == 7' $T/bh/gripes/7/meta.json >/dev/null"

out=$(BSTACK_GRIPE_LIMIT=900 "$B" gripe new "long one" --transcript "$TR" 2>&1)
D2=$(echo "$out" | head -1)
check "a trace over the limit continues in comment files" "ls $D2/comment-2.md >/dev/null 2>&1 && [ \$(wc -c < $D2/issue.md) -lt 1200 ]"
out=$("$B" gripe post "$T/nope" 2>&1)
check "posting a non-draft gives BSTACK_NO_DRAFT" "echo \"\$out\" | grep -q BSTACK_NO_DRAFT"
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
