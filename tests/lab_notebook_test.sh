#!/usr/bin/env bash
# Fixture tests for skills/lab-notebook/scripts/nb against a temp NB_HOME.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
NB=$SRC/skills/lab-notebook/scripts/nb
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
export NB_HOME=$T/nb

out=$("$NB" new queue-gaps --question "Were the long breaks an empty queue?" --asked-by Dana --tickets ABC-1 --tags queue,breaks --date 2026-11-28)
E=$NB_HOME/2026-11-28-queue-gaps
check "new makes a dated entry and prints its path" '[[ $out == "$E" && -f $E/NOTES.md ]]'
check "new fills the header" 'grep -q "^asked_by: Dana$" $E/NOTES.md && grep -q "^tickets: \[ABC-1\]$" $E/NOTES.md && grep -q "^status: open$" $E/NOTES.md'
check "a fresh entry passes check" '"$NB" check 2026-11-28-queue-gaps >/dev/null 2>&1'

err=$("$NB" new queue-gaps --question again --date 2026-12-01 2>&1)
check "new refuses a slug already in use, on any date" '[[ $err == NB_EXISTS\ 2026-11-28-queue-gaps* ]] && [[ ! -d $NB_HOME/2026-12-01-queue-gaps ]]'

sed -i.bak 's/^status: open$/status: answered/' "$E/NOTES.md"
err=$("$NB" check 2>&1)
check "answered with no answer line fails with the fix" '[[ $? -ne 0 || -n $err ]] && [[ $err == *"NB_NO_ANSWER 2026-11-28-queue-gaps"* ]]'
sed -i.bak 's/^answer:$/answer: No. 481 switches of 2-15 min all went to jobs that already existed/' "$E/NOTES.md"
check "answered with an answer passes" '"$NB" check >/dev/null 2>&1'

sed -i.bak 's/^## Rerun$/## How to rerun/' "$E/NOTES.md"
err=$("$NB" check 2>&1)
check "a renamed section fails and lists what it found" '[[ $err == *"NB_SECTIONS"*"How to rerun"* ]]'
sed -i.bak 's/^## How to rerun$/## Rerun/' "$E/NOTES.md"

sed -i.bak 's/^status: answered$/status: superseded/' "$E/NOTES.md"
check "superseded must name its replacement" '[[ $("$NB" check 2>&1) == *"superseded: <entry that replaces it>"* ]]'
sed -i.bak 's/^status: superseded$/status: answered/' "$E/NOTES.md"

mkdir -p "$NB_HOME/old_thing" "$NB_HOME/sandbox"
echo "# old notes about queue" >"$NB_HOME/old_thing/NOTES.md"
err=$("$NB" check 2>&1)
check "legacy folders fail on name and header; sandbox is skipped" '[[ $err == *"NB_BAD_NAME old_thing"* && $err == *"NB_NO_HEADER old_thing"* && $err != *sandbox* && $err == *"2 checked, 2 problems"* ]]'

"$NB" new tracker-gap --question "Why is the tracker | above the scorecard?" --date 2026-12-02 >/dev/null
"$NB" index >/dev/null
check "index lists entries newest first and escapes pipes" '[[ $(grep -n "2026-12-02-tracker-gap" $NB_HOME/INDEX.md | cut -d: -f1) -lt $(grep -n "2026-11-28-queue-gaps" $NB_HOME/INDEX.md | cut -d: -f1) ]] && grep -q "tracker \\\\| above" $NB_HOME/INDEX.md'
check "index flags an entry with no header" 'grep -q "old_thing.*no header" $NB_HOME/INDEX.md'

out=$("$NB" find breaks queue)
check "find matches header words and prints the answer" '[[ $out == "2026-11-28-queue-gaps  [answered]"*"481 switches"* ]]'
out=$("$NB" find "old notes")
check "find falls back to the body" '[[ $out == *old_thing* ]]'
check "find says so when nothing matches" '[[ $("$NB" find zebra) == "no match" ]]'

echo "$PASS passed, $FAILS failed"
[[ $FAILS -eq 0 ]]
