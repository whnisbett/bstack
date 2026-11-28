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

| state | item | ticket | source | done when | rolled | evidence |
|---|---|---|---|---|---|---|
| done | review PR #214 | OBS-210 | Slack Sam | PR approved | 0 | approved 10:41 |
| next | KPI MVP definitions | OBS-198 | carried | 17 KPIs defined | 2 | |
| later | Remote.com invite | | carried | invite sent | 0 | |
| dropped | flights | | carried | booked | 3 | |
| next | pipe \| in item | | Slack Dana | ETA posted | 0 | |
EOF

out=$("$D" start --date 2026-12-03)
F=$T/2026-12-03.md
check "start carries next and later rows, not done or dropped" '[[ $out == *"Carried 3 from 2026-12-02"* ]] && ! grep -q "flights\|review PR" "$F"'
check "carried rows roll and reset to next" 'grep -q "| next | KPI MVP definitions | OBS-198 | carried | 17 KPIs defined | 3 |" "$F" && grep -q "| next | Remote.com invite | | carried | invite sent | 1 |" "$F"'
check "scan window continues from the last scan" '[[ $out == *"Scan since: 2026-12-02T16:30"* ]]'
check "rolled 3 rows are flagged for a choice" '[[ $out == *"needs a choice: OBS-198 KPI MVP definitions (rolled 3)"* ]]'
check "escaped pipes survive the carry" 'grep -q "pipe \\\\| in item" "$F"'

before=$(cat "$F")
out=$("$D" start --date 2026-12-03)
check "start is idempotent" '[[ "$(cat "$F")" == "$before" && $out == *"exists"* ]]'

"$D" stamp --date 2026-12-03 --at 2026-12-03T09:05 >/dev/null
check "stamp sets the scan time and keeps rows" 'grep -q "^Last scan: 2026-12-03T09:05$" "$F" && [[ $(grep -c "^| next" "$F") == 3 ]]'

sed -i.bak 's/| next | Remote.com invite/| done | Remote.com invite/; s/| invite sent | 1 | |/| invite sent | 1 | sent 11:02 |/' "$F"
out=$("$D" board --date 2026-12-03)
check "board lists next rows in file order with done-when" '[[ $out == *"OBS-198  KPI MVP definitions  rolled 3 ⚑"* && $out == *"done when: 17 KPIs defined"* ]]'
check "board counts done" '[[ $out == *"DONE  1 of 3"* && $out == *"✓ Remote.com invite  sent 11:02"* ]]'

sed -i.bak 's/| next | KPI MVP/| doing | KPI MVP/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects an unknown state with the fix" '[[ $? -ne 0 || -n $err ]] && [[ $err == MAJORDOMO_BAD_STATE*"Use one of next, later, done, dropped." ]]'

err=$("$D" board --date 2026-12-09 2>&1)
check "board on a day with no file says how to make one" '[[ $err == MAJORDOMO_NO_DAY*"Run /majordomo"* ]]'

echo "$PASS passed, $FAILS failed"
[[ $FAILS -eq 0 ]]
