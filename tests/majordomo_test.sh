#!/usr/bin/env bash
# Fixture tests for skills/majordomo/scripts/day.py against a temp MAJORDOMO_HOME.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
D=$SRC/skills/majordomo/scripts/day.py
PASS=0 FAILS=0
check() { if eval "$2"; then
  PASS=$((PASS + 1))
  echo "ok   $1"
else
  FAILS=$((FAILS + 1))
  echo "FAIL $1"
  echo "     $2"
fi; }
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
export MAJORDOMO_HOME=$T

out=$("$D" start --date 2026-12-01)
check "first start has no scan window" '[[ $out == *"Scan since: none"* && $out == *"Carried 0 from nothing"* ]]'

cat >"$T/2026-12-02.md" <<'EOF'
# majordomo 2026-12-02

Last scan: 2026-12-02T16:30

| state | kind | item | ticket | source | done when | rolled | note | evidence |
|---|---|---|---|---|---|---|---|---|
| done | review | review PR #214 | OBS-210 | Slack Sam | PR approved | 0 | | approved 10:41 |
| next | build | KPI MVP definitions | OBS-198 | carried | 17 KPIs defined | 2 | Sam wants it for the board deck | |
| later | quick | Remote.com invite | | carried | invite sent | 0 | | |
| dropped | quick | flights | | carried | booked | 3 | | |
| next | quick | pipe \| in item | | Slack Dana | ETA posted | 0 | | |
EOF

out=$("$D" start --date 2026-12-03)
F=$T/2026-12-03.md
check "start carries next and later rows, not done or dropped" '[[ $out == *"Carried 3 from 2026-12-02"* ]] && ! grep -q "flights\|review PR" "$F"'
check "carried rows roll and reset to next" 'grep -q "| next | build | KPI MVP definitions | OBS-198 | carried | 17 KPIs defined | 3 | Sam wants it for the board deck | |" "$F" && grep -q "| next | quick | Remote.com invite | | carried | invite sent | 1 |" "$F"'
check "scan window continues from the last scan" '[[ $out == *"Scan since: 2026-12-02T16:30"* ]]'
check "rolled 3 rows are flagged for a choice" '[[ $out == *"needs a choice: OBS-198 KPI MVP definitions (rolled 3)"* ]]'
check "escaped pipes survive the carry" 'grep -q "pipe \\\\| in item" "$F"'

before=$(cat "$F")
out=$("$D" start --date 2026-12-03)
check "start is idempotent" '[[ "$(cat "$F")" == "$before" && $out == *"exists"* ]]'

"$D" stamp --date 2026-12-03 --at 2026-12-03T09:05 >/dev/null
check "stamp sets the scan time and keeps rows" 'grep -q "^Last scan: 2026-12-03T09:05$" "$F" && [[ $(grep -c "^| next" "$F") == 3 ]]'

sed -i.bak 's/| next | quick | Remote.com invite/| done | quick | Remote.com invite/' "$F"
out=$("$D" board --date 2026-12-03)
want='**Thu 3 Dec · 2 left · 1 done**

**Quick (under 15 min)**

1. pipe \| in item

**Stuck (rolled 3+)**

2. KPI MVP definitions · OBS-198 ⚑

**Done**

- ~~Remote.com invite~~'
check "board is Markdown grouped by kind, numbered through, done struck at the bottom" '[[ $out == "$want" ]]'

cp "$F" "$F.keep"
sed -i.bak 's/| next | build | KPI MVP/| next | chore | KPI MVP/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects an unknown kind with the fix" '[[ $err == MAJORDOMO_BAD_KIND*"Use one of now, review, investigate, quick, build." ]]'
cp "$F.keep" "$F"
sed -i.bak 's/| KPI MVP definitions |/| KPI MVP definitions, all seventeen of them, written out for Sam |/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects a long item with the fix" '[[ $err == MAJORDOMO_LONG_ITEM*"move the rest to note." ]]'
cp "$F.keep" "$F"

sed -i.bak 's/| next | build | KPI MVP/| doing | build | KPI MVP/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects an unknown state with the fix" '[[ $? -ne 0 || -n $err ]] && [[ $err == MAJORDOMO_BAD_STATE*"Use one of next, later, waiting, done, dropped." ]]'

err=$("$D" board --date 2026-12-09 2>&1)
check "board on a day with no file says how to make one" '[[ $err == MAJORDOMO_NO_DAY*"Run /majordomo"* ]]'

cat >"$T/2026-12-04.md" <<'EOF'
# majordomo 2026-12-04

Last scan: 2026-12-04T09:00

| state | kind | item | ticket | source | done when | rolled | note | evidence | agent |
|---|---|---|---|---|---|---|---|---|---|
| next | review | web#50 (Ann) | | github | approved or commented | 0 | | | review-web-50 |
| next | investigate | Were long breaks an empty queue? | | slack | answer sent to Dana | 0 | | | investigate-queue-gaps |
| waiting | quick | Apply infra#479 | ABC-66 | carried | applied | 4 | Lee, since 12-01 | | |
EOF
mkdir -p "$T/agents"
echo "web#50: 3 findings, 1 important · https://example.test/pr/50" >"$T/agents/review-web-50.md"
out=$("$D" board --date 2026-12-04)
check "board header counts waiting rows and ready agent results apart" '[[ $out == "**Fri 4 Dec · 2 left · 1 waiting · 1 ready from agents**"* ]]'
check "an agent with a result file shows ready with its first line" '[[ $out == *"1. web#50 (Ann) · **ready:** web#50: 3 findings, 1 important · https://example.test/pr/50"* ]]'
check "an agent with no result file shows running" '[[ $out == *"**Investigations**"*"2. Were long breaks an empty queue? · agent running (investigate-queue-gaps)"* ]]'
check "waiting rows group last with who and since, never flagged" '[[ $out == *"**Waiting on others**"*"3. Apply infra#479 · ABC-66 · Lee, since 12-01" ]] && [[ $out != *"⚑"* ]]'
out=$("$D" start --date 2026-12-05)
check "waiting rows carry as waiting without rolling, and are not flagged" 'grep -q "| waiting | quick | Apply infra#479 | ABC-66 | carried | applied | 4 | Lee, since 12-01 | | |" "$T/2026-12-05.md" && [[ $out != *"needs a choice"* ]]'
check "agent names carry so a running bot stays on the board" 'grep -q "| investigate-queue-gaps |$" "$T/2026-12-05.md"'

A=$SRC/skills/majordomo/scripts/agent.py
cat >"$T/paradev" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$(dirname "$0")/paradev.log"
case "$1 $2" in
"projects list") echo '[{"id":"p-web","repo":"https://github.com/acme/web"},{"id":"p-api","repo":"https://github.com/acme/api.git"}]' ;;
"workspaces list") echo '[{"name":"review-web-7"}]' ;;
"workspaces create") echo '{"id":"w1"}' ;;
*) exit 2 ;;
esac
EOF
chmod +x "$T/paradev"
export PARADEV_BIN=$T/paradev
out=$("$A" review acme/web 50 --notify U123)
created=$(cat "$T/paradev.log")
check "review launches a bot on the PR head in the repo's project" '[[ $out == review-web-50 && $created == *"--local --project p-web --pr 50 --name review-web-50 --tag majordomo --agent claude --prompt"* ]]'
check "the review prompt keeps the review pending and DMs billy only" '[[ $created == *"no \`event\` field"* && $created == *"channel U123"* && $created == *"never submit"* && $created == *"agent.py done review-web-50"* ]]'
: >"$T/paradev.log"
out=$("$A" review acme/web 7 --notify U123)
check "a review whose workspace exists starts nothing" '[[ $out == "review-web-7 exists" ]] && ! grep -q "^workspaces create" "$T/paradev.log"'
err=$("$A" review acme/nope 1 --notify U123 2>&1)
check "a repo with no Paradev project fails with the fix" '[[ $err == MAJORDOMO_NO_PROJECT*"Add the repo in Paradev"* ]]'
: >"$T/paradev.log"
out=$("$A" investigate "Queue gaps!" --question "Were long breaks an empty queue?" --asked-by Dana --notify U123)
created=$(cat "$T/paradev.log")
check "investigate runs in a project-less session and writes a lab-notebook entry" '[[ $out == investigate-queue-gaps && $created == *"--local --session --name investigate-queue-gaps"* && $created == *"lab-notebook/SKILL.md"* && $created == *"slug \`queue-gaps\`"* ]]'
: >"$T/paradev.log"
"$A" investigate gaps --question q --notify U1 --repo acme/api >/dev/null
check "investigate with --repo gets a branch in that project" 'grep -q "^workspaces create --local --project p-api --branch investigate-gaps" "$T/paradev.log"'
"$A" "done" investigate-queue-gaps "No: 481 switches went to jobs that existed · ~/nb/x" >/dev/null
check "done writes the result the board reads" '[[ $("$D" board --date 2026-12-05) == *"Were long breaks an empty queue? · **ready:** No: 481 switches went to jobs that existed"* ]]'

echo "$PASS passed, $FAILS failed"
[[ $FAILS -eq 0 ]]
