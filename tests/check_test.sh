#!/usr/bin/env bash
# Fixture tests for bin/check: a temp repo with bin/check and its rule files, plus planted violations.
# Uses the pinned tools from bin/check --setup (BSTACK_TOOLS_DIR or ~/.bstack/tools).
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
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
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
R=$T/repo
mkdir -p "$R/bin" "$R/.bstack" "$R/output-styles" "$R/docs" "$R/skills/ok" "$R/tests"
cp "$SRC/bin/check" "$R/bin/check"
cp "$SRC/.bstack/tool-versions" "$SRC/.bstack/prose-allow" "$R/.bstack/"
cp "$SRC/output-styles/plain.md" "$R/output-styles/"
cp "$SRC/.editorconfig" "$SRC/ruff.toml" "$R/"
: >"$R/.bstack/skill-baseline"
printf -- '---\nname: ok\ndescription: Does a thing. Use for: a thing. NOT for: other things.\n---\nbody\n' >"$R/skills/ok/SKILL.md"
printf '# Notes\n\nPlain words here.\n' >"$R/docs/notes.md"
printf '#!/usr/bin/env bash\necho "hi"\n' >"$R/tests/ok_test.sh"
git -C "$R" init -q -b main && git -C "$R" config core.hooksPath /dev/null
git -C "$R" add -A && git -C "$R" commit -q -m base
C=$R/bin/check
cd "$R" || exit 1

out=$("$C" --full 2>&1)
rc=$?
check "clean repo passes --full" "[ $rc = 0 ] && echo \"\$out\" | grep -q 'bin/check --full: clean'"

printf '# Notes\n\nWe leverage things.\n' >docs/notes.md
git add docs/notes.md
out=$("$C" --fast 2>&1)
rc=$?
check "banned word in a staged doc fails --fast with exit 1" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'docs/notes.md:3: prose: banned word \"leverage\"'"
check "failure uses the error format" "echo \"\$out\" | grep -q '^BSTACK_CHECK_FAILED:' && echo \"\$out\" | grep -q '^fix: '"

printf '# Notes\n\nPlain again.\n' >docs/notes.md
out=$("$C" --fast 2>&1)
rc=$?
check "--fast checks the staged blob, not the working tree" "[ $rc = 1 ] && echo \"\$out\" | grep -q leverage"
git add docs/notes.md
out=$("$C" --fast 2>&1)
check "fixed and staged passes --fast" "[ $? = 0 ] || echo \"\$out\" | grep -q clean"

printf '# Notes\n\nThe `leverage` word in code and "leverage" in quotes is fine.\n' >docs/notes.md
out=$("$C" --fast docs/notes.md 2>&1)
check "banned words inside code spans and quotes are ignored" "echo \"\$out\" | grep -q 'clean'"

printf 'Add a robust widget\n\n# leverage in a git comment line is ignored\n' >"$T/msg"
out=$("$C" --commit-msg "$T/msg" 2>&1)
rc=$?
check "commit message with a banned word fails" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'commit message:1: prose: banned word \"robust\"' && ! echo \"\$out\" | grep -q leverage"

printf -- '---\nname: bad\ndescription: Does a thing.\n---\n' >skills/ok/SKILL.md
out=$("$C" --fast skills/ok/SKILL.md 2>&1)
check "skill without trigger or NOT-for fails" "echo \"\$out\" | grep -q 'needs a trigger phrase' && echo \"\$out\" | grep -q 'needs a \"NOT for\" exclusion'"
echo "skills/ok/SKILL.md  test" >.bstack/skill-baseline
out=$("$C" --fast skills/ok/SKILL.md 2>&1)
check "skill in the baseline is exempt" "echo \"\$out\" | grep -q clean"
git checkout -q -- skills/ok/SKILL.md .bstack/skill-baseline

echo '{"a": 1,' >bad.json
out=$("$C" --fast bad.json 2>&1)
check "invalid JSON fails" "echo \"\$out\" | grep -q '^bad.json: json:'"
rm bad.json

printf '#!/usr/bin/env bash\nx=$(ls | grep foo)\necho $x\n' >tests/bad_test.sh
out=$("$C" --fast tests/bad_test.sh 2>&1)
check "shellcheck warning fails" "echo \"\$out\" | grep -q 'tests/bad_test.sh:2: shellcheck: warning'"
printf '#!/usr/bin/env bash\nif true; then\necho hi\nfi\n' >tests/bad_test.sh
out=$("$C" --fast tests/bad_test.sh 2>&1)
check "unformatted bash fails shfmt" "echo \"\$out\" | grep -q 'tests/bad_test.sh:.*shfmt: not formatted'"
rm tests/bad_test.sh

printf 'import os, sys\nprint(os, sys)\n' >bad.py
out=$("$C" --fast bad.py 2>&1)
check "ruff finding fails" "echo \"\$out\" | grep -q 'bad.py:1: ruff: E401'"
rm bad.py

KEY="AKIA""ZXCVBNMASDFGHJKL"
printf 'aws_access_key_id = %s\naws_secret_access_key = %s\n' "$KEY" "wJalrXUtnFEMI/K7MDENG/bPxRfiCYzEXAMPLEKEY" >creds.txt
out=$("$C" --fast creds.txt 2>&1)
rc=$?
check "planted secret fails gitleaks" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'creds.txt:.*gitleaks: possible secret'"
check "secret value never appears in output" "! echo \"\$out\" | grep -q '$KEY'"
rm creds.txt

sed -i.bak 's/^ruff *0\.15\.12 *pip$/ruff 0.0.1 pip/' .bstack/tool-versions && rm -f .bstack/tool-versions.bak
out=$("$C" --full 2>&1)
rc=$?
check "--full refuses a tool at the wrong version (exit 3)" "[ $rc = 3 ] && echo \"\$out\" | grep -q '^BSTACK_CHECK_TOOL:'"
out=$("$C" --fast docs/notes.md 2>&1)
check "--fast only warns about the wrong version" "echo \"\$out\" | grep -q 'warning: ruff: wanted 0.0.1'"
git checkout -q -- .bstack/tool-versions

printf '#!/usr/bin/env bash\nexit 1\n' >tests/fail_test.sh
git add tests/fail_test.sh
out=$("$C" --full 2>&1)
rc=$?
check "a failing test fails --full and suggests quarantine" "[ $rc = 1 ] && echo \"\$out\" | grep -q 'tests/fail_test.sh: test: exit 1' && echo \"\$out\" | grep -q quarantine.txt"
echo "tests/fail_test.sh  known flaky" >tests/quarantine.txt
out=$("$C" --full 2>&1)
check "a quarantined test is skipped and reported" "echo \"\$out\" | grep -q 'skipped (quarantined): tests/fail_test.sh'"

out=$("$C" --doctor 2>&1)
check "--doctor lists every pinned tool" "for t in python3 jq ruff shellcheck shfmt gitleaks; do echo \"\$out\" | grep -q \"^\$t \" || exit 1; done"

start=$(python3 -c 'import time; print(time.time())')
"$C" --fast docs/notes.md >/dev/null 2>&1
took=$(python3 -c "import time; print(round(time.time() - $start, 2))")
check "--fast on one file takes under 2 seconds (took ${took}s)" "python3 -c 'import sys; sys.exit(0 if $took < 2 else 1)'"

echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
