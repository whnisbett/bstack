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
if [ "\$1 \$2" = "issue create" ]; then
  body=\$(printf '%s\n' "\$@" | grep -A1 -- '--body-file' | tail -1)
  [ -d "\$(dirname "\$body")/raw" ] || { echo "raw missing at create" >&2; exit 1; }
  cp "\$body" $T/last-body.md
  echo "https://github.com/whnisbett/bstack/issues/7"
fi
if [ "\$1 \$2" = "issue comment" ] && [ -f $T/fail-comment ]; then rm $T/fail-comment; echo "boom" >&2; exit 1; fi
if [ "\$1 \$2" = "issue list" ]; then
  if [ -f $T/last-body.md ]; then jq -Rs '[{number: 7, url: "https://github.com/whnisbett/bstack/issues/7", body: .}]' $T/last-body.md; else echo '[]'; fi
fi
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
check "the issue carries the marker and says where the raw context is" "grep -q 'bstack-gripe:draft-' $T/last-body.md && grep -q 'gripes/<this issue number>/raw/' $T/last-body.md"
check "draft ids carry the session prefix" "echo $D | grep -q 'draft-[0-9-]*-s1$'"
rm -rf "$T/bh/gripes/7" "$T/last-body.md"; : > $T/gh.log
out=$(BSTACK_GRIPE_LIMIT=900 "$B" gripe new "comment crash" --transcript "$TR" 2>&1); D3=$(echo "$out" | head -1)
touch $T/fail-comment
"$B" gripe post "$D3" >/dev/null 2>&1; rc1=$?
"$B" gripe post "$D3" >/dev/null 2>&1; rc2=$?
check "a failure after the issue exists leaves the draft, and the retry finishes without a second issue" "[ $rc1 != 0 ] && [ $rc2 = 0 ] && [ \$(grep -c 'issue create' $T/gh.log) = 1 ] && [ -d $T/bh/gripes/7/raw ]"
n_posts=$(grep -c 'issue comment' $T/gh.log); n_files=$(ls $T/bh/gripes/7/comment-*.md | wc -l | tr -d ' ')
check "a retry posts each comment once (one failed try plus one per file)" "[ $n_posts = $((n_files + 1)) ]"
rm -rf "$T/bh/gripes/7"; : > $T/gh.log
out=$("$B" gripe new "crash before url saved" --transcript "$TR" 2>&1); D4=$(echo "$out" | head -1)
G4=$(basename "$D4"); mkdir -p "$D4/raw"; cp "$D4/issue.md" "$T/last-body.md"; echo "<!-- bstack-gripe:$G4 -->" >> "$T/last-body.md"
jq '.posting = "2026-11-26T00:00:00Z"' "$D4/meta.json" > "$D4/m" && mv "$D4/m" "$D4/meta.json"
"$B" gripe post "$D4" >/dev/null 2>&1
check "a crash between create and saving the url is found by the marker, not posted twice" "! grep -q 'issue create' $T/gh.log && grep -q 'issue list' $T/gh.log && [ -d $T/bh/gripes/7 ]"

out=$(BSTACK_GRIPE_LIMIT=900 "$B" gripe new "long one" --transcript "$TR" 2>&1)
D2=$(echo "$out" | head -1)
check "a trace over the limit continues in comment files" "ls $D2/comment-2.md >/dev/null 2>&1 && [ \$(wc -c < $D2/issue.md) -lt 1200 ]"
out=$("$B" gripe post "$T/nope" 2>&1)
check "posting a non-draft gives BSTACK_NO_DRAFT" "echo \"\$out\" | grep -q BSTACK_NO_DRAFT"
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
