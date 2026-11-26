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
f() { printf '{"filename":"%s","status":"%s","additions":%s,"deletions":%s}\n' "$1" "$2" "$3" "$4"; }
run() {
  out=$("$ME")
  rc=$?
}

run < <(
  f docs/notes.md modified 3 1
  f TODOS.md modified 2 0
)
check "docs-only PR merges" "[ $rc = 0 ] && [ \"\$out\" = MERGE ]"

run < <(
  f bin/bstack modified 10 4
  f tests/ab_test.sh modified 6 0
)
check "code with an added test merges" "[ $rc = 0 ]"

run < <(f skills/keats/scripts/tickets.py modified 5 5)
check "code without a test change needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'no change under tests/'"

run < <(
  f bin/bstack modified 5 0
  f tests/ab_test.sh modified 1 3
)
check "removing lines from a test needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'lines removed from a test'"

run < <(f docs/old.md removed 0 9)
check "a deleted file needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'docs/old.md is removed'"

run < <(f docs/new.md renamed 0 0)
check "a renamed file needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'is renamed'"

for p in skills/keats/SKILL.md .github/workflows/check.yml script/merge-eligible home/CLAUDE.md hooks/slop_gate/slop_check.py install.sh .bstack/prose-allow output-styles/plain.md; do
  run < <(f "$p" modified 1 0)
  check "$p needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q 'not on the automerge list'"
done

run < <(f docs/big.md added 401 0)
check "over 400 changed lines needs billy" "[ $rc = 10 ] && echo \"\$out\" | grep -q '400-line limit'"

run < <(printf '')
check "an empty file list needs billy" "[ $rc = 10 ]"

run < <(
  f docs/notes.md modified 1 0
  f skills/envoy/SKILL.md modified 1 0
)
check "one non-list file blocks a mixed PR" "[ $rc = 10 ] && [ \$(echo \"\$out\" | wc -l) = 1 ]"

echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
