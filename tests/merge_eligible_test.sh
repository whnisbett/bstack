#!/usr/bin/env bash
# Tests for script/merge-eligible on hand-written PR file lists.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
ME=$SRC/script/merge-eligible
PASS=0 FAILS=0
check() {
  if eval "$2"; then
    PASS=$((PASS + 1))
    echo "ok   $1"
  else
    FAILS=$((FAILS + 1))
    echo "FAIL $1"
    echo "     $2"
  fi
}
f() { printf '{"filename":"%s","status":"%s"}\n' "$1" "$2"; }
moved() { printf '{"filename":"%s","status":"renamed","previous_filename":"%s"}\n' "$1" "$2"; }
run() {
  out=$("$ME")
  rc=$?
}

run < <(
  f docs/notes.md modified
  f docs/designs/ci-gate.md modified
  f CHANGELOG.md modified
  f TODOS.md modified
)
check "docs-only PR merges" "[ $rc = 0 ] && [ \"\$out\" = MERGE ]"

run < <(f docs/old.md removed)
check "deleting a doc merges" "[ $rc = 0 ]"

run < <(moved docs/new.md docs/old.md)
check "renaming within docs merges" "[ $rc = 0 ]"

run < <(moved docs/x.md skills/keats/SKILL.md)
check "moving a skill into docs needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'skills/keats/SKILL.md is not on'"

for p in skills/keats/SKILL.md skills/keats/scripts/tickets.py bin/bstack tests/ab_test.sh .github/workflows/check.yml script/merge-eligible home/CLAUDE.md install.sh README.md; do
  run < <(f "$p" modified)
  check "$p needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'not on the automerge list'"
done

run < <(printf '')
check "an empty file list needs billy" "[ $rc = 10 ]"

run < <(
  f docs/notes.md modified
  f skills/envoy/SKILL.md modified
)
check "one non-list file blocks a mixed PR" "[ $rc = 10 ] && [ \$(echo \"\$out\" | wc -l) = 1 ]"

echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
