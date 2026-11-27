#!/usr/bin/env bash
# Tests for script/check-skills and script/rename-upstream on the repo and on planted examples.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fails=0
check() {
  if eval "$2"; then echo "ok   $1"; else
    echo "FAIL $1"
    fails=1
  fi
}

check "every skill in the repo has a name, a description and working links" "'$SRC/script/check-skills' >/dev/null"
check "the copied pstack tree has no pstack or poteto names left" "'$SRC/script/rename-upstream' --check >/dev/null"

mkdir -p "$T/x"
printf -- '---\nname: x\ndescription: d\n---\nsee [a](../nope.md) and [b](https://example.com)\n' >"$T/x/SKILL.md"
out=$("$SRC/script/check-skills" "$T/x/SKILL.md")
check "a broken relative link fails" "[ \$? = 1 ] && echo \"\$out\" | grep -q 'broken link ../nope.md' && ! echo \"\$out\" | grep -q example.com"
printf -- '---\nname: x\n---\n' >"$T/x/SKILL.md"
out=$("$SRC/script/check-skills" "$T/x/SKILL.md")
check "a missing description fails" "echo \"\$out\" | grep -q 'no description'"

exit $fails
