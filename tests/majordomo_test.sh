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
check "board rejects an unknown kind with the fix" '[[ $err == MAJORDOMO_BAD_KIND*"Use one of now, review, quick, build." ]]'
cp "$F.keep" "$F"
sed -i.bak 's/| KPI MVP definitions |/| KPI MVP definitions, all seventeen of them, written out for Sam |/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects a long item with the fix" '[[ $err == MAJORDOMO_LONG_ITEM*"move the rest to note." ]]'
cp "$F.keep" "$F"

sed -i.bak 's/| next | build | KPI MVP/| doing | build | KPI MVP/' "$F"
err=$("$D" board --date 2026-12-03 2>&1)
check "board rejects an unknown state with the fix" '[[ $? -ne 0 || -n $err ]] && [[ $err == MAJORDOMO_BAD_STATE*"Use one of next, later, done, dropped." ]]'

err=$("$D" board --date 2026-12-09 2>&1)
check "board on a day with no file says how to make one" '[[ $err == MAJORDOMO_NO_DAY*"Run /majordomo"* ]]'

echo "$PASS passed, $FAILS failed"
[[ $FAILS -eq 0 ]]
