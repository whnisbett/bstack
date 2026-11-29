#!/usr/bin/env bash
# Tests for skills/bstack-mode/scripts/check-playbooks.mjs on synthetic .agents/playbooks fixtures.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
CHECK=$SRC/skills/bstack-mode/scripts/check-playbooks.mjs
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fails=0
check() {
  if eval "$2"; then echo "ok   $1"; else
    echo "FAIL $1"
    fails=1
  fi
}

if ! command -v node >/dev/null; then
  echo "skip: node is not installed"
  exit 0
fi

mkdir -p "$T/home" "$T/repo/.agents/playbooks"
run() { HOME=$T/home node "$CHECK" "$T/repo" 2>&1; }
fixture() { printf -- '---\nextends: %s\nwhen: a request for this fixture\n---\n%s\n' "$1" "$2" >"$T/repo/.agents/playbooks/fixture.md"; }

fixture prototype '- **After** "Scope the decision the prototype exists to make" run the fixture check.'
out=$(run)
rc=$?
check "a change anchored on a real step passes" "[ $rc = 0 ] && echo \"\$out\" | grep -q 'Every project playbook matches'"

fixture no-such-playbook '- **After** "Scope the decision" run the fixture check.'
out=$(run)
rc=$?
check "an unknown base playbook fails" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'extends .no-such-playbook., which this bstack has no playbook for'"

fixture prototype '- **After** "a step this playbook no longer has" run the fixture check.'
out=$(run)
rc=$?
check "a stale quote fails" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'is not in any playbook it extends'"

exit $fails
