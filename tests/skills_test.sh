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

check "script/check-skills --repo passes on the repo" "'$SRC/script/check-skills' --repo >/dev/null"

# Each case copies the repo, plants one violation, and expects --repo to fail with a message that names the fix.
BASE=$T/base
mkdir "$BASE"
tar -C "$SRC" --exclude=.git -cf - . | tar -C "$BASE" -xf -
ed() {
  python3 - "$@" <<'PY'
import sys
path, old, new = sys.argv[1:4]
text = open(path).read()
assert old in text, f"{old!r} not in {path}"
open(path, "w").write(text.replace(old, new, 1))
PY
}
plant() {
  local name=$1 pat=$2 out rc
  shift 2
  rm -rf "$T/m"
  cp -R "$BASE" "$T/m"
  (cd "$T/m" && "$@")
  out=$(CHECK_SKILLS_ROOT=$T/m "$SRC/script/check-skills" --repo 2>&1)
  rc=$?
  check "$name" '[ "$rc" = 1 ] && echo "$out" | grep -- "$pat" | grep -q "Fix:"'
}
edall() { python3 -c 'import sys; p, o, n = sys.argv[1:]; t = open(p).read(); open(p, "w").write(t.replace(o, n))' "$@"; }
add_file() { mkdir -p "$(dirname "$1")" && printf '%s' "$2" >"$1"; }
drop() { rm -rf "$1"; }

PB=skills/bstack-mode/playbooks
plant "a listed playbook with no file fails" "playbooks/prototype.md is missing" drop $PB/prototype.md
plant "a playbook file missing from the list fails" "playbooks/extra-one.md is not in bstack-mode's Playbooks list" add_file $PB/extra-one.md '### Extra one'
plant "a playbook title that differs from the list name fails" "make it '### Bug fix'" ed $PB/bug-fix.md '### Bug fix' '### Bug fixing'
plant "a playbook with no Reply line fails" "no \*\*Reply:\*\* line" ed $PB/prototype.md '**Reply:**' 'Reply:'
plant "a Principles entry with no folder fails" "resolves to principle-laziness-protocolx" ed skills/bstack-mode/SKILL.md '**Laziness Protocol.**' '**Laziness Protocolx.**'
plant "a principle folder missing from the index fails" "principle-orphan is not in bstack-mode's Principles index" add_file skills/principle-orphan/SKILL.md $'---\nname: principle-orphan\ndescription: Apply never.\nuser-invocable: false\n---\n# Orphan\n'
plant "a principle indexed twice fails" "indexed more than once" ed skills/bstack-mode/SKILL.md '- **Explain the Number.**' $'- **Laziness Protocol.** again.\n- **Explain the Number.**'
plant "a principle leaf that is user-invocable fails" "user-invocable is not false" ed skills/principle-build-the-lever/SKILL.md 'user-invocable: false' 'user-invocable: true'
plant "a principle description that does not start with Apply fails" "does not start with 'Apply'" ed skills/principle-build-the-lever/SKILL.md 'description: "Apply' 'description: "When you apply'
plant "a principle name that differs from its folder fails" "name is not principle-build-the-lever" ed skills/principle-build-the-lever/SKILL.md 'name: principle-build-the-lever' 'name: build-the-lever'
plant "a bold name that is no skill fails" "\*\*no-such-skill\*\* names no skill" ed skills/bro/SKILL.md $'\n---\n\n' $'\n---\n\nSee **no-such-skill** here.\n\n'
plant "a bstack: name that is no skill fails" "bstack:nope is not a skill or agent" ed skills/bro/SKILL.md $'\n---\n\n' $'\n---\n\nTry /bstack:nope.\n\n'
plant "a subagent_type with no agent file fails" "has no agents/ghost.md" ed skills/bro/SKILL.md $'\n---\n\n' $'\n---\n\nUse subagent_type: "bstack:ghost".\n\n'
plant "a link anchor with no heading fails" "has no matching heading" ed skills/bstack-mode/SKILL.md '[focused-fix exception](playbooks/bug-fix.md#focused-fix-exception)' '[x](playbooks/bug-fix.md#nope)'
plant "a Models role line that differs from models.json fails" "## Models role lines differ from models.json" ed skills/arena/SKILL.md '- arena runners: `opus`' '- arena runners: `haiku`'
plant "a setup-bstack Models line that differs from models.json fails" "## Models lines differ from models.json" ed skills/setup-bstack/SKILL.md '- Single-role default: `opus`' '- Single-role default: `haiku`'
plant "a Reasoning effort block that differs fails" "## Reasoning effort differs" ed skills/swarm/SKILL.md 'Levels on Claude Code:' 'Levels on Claude Code (edited):'
plant "an effort level that differs from models.json fails" "models.json efforts are" ed models.json '"efforts": ["low",' '"efforts": ["none", "low",'
plant "a platform line with no mapping row fails" "has an 'On Muse' line, but" ed skills/bro/SKILL.md $'\n---\n\n' $'\n---\n\nOn Muse, read the [platform mapping](../bstack-mode/references/muse-tools.md) first.\n\n'
plant "a mapping row with no platform line fails" "has no 'On Muse, read the platform mapping' line" ed skills/arena/SKILL.md 'On Muse, read the [platform mapping]' 'On Muse, see the [platform mapping]'
plant "an unknown frontmatter key fails" "unknown frontmatter key colour" ed skills/bro/SKILL.md $'\n---\n' $'\ncolour: red\n---\n'
plant "a non-boolean flag fails" "user-invocable is yes" ed skills/principle-build-the-lever/SKILL.md 'user-invocable: false' 'user-invocable: yes'
plant "a skill name that differs from its folder fails" "differs from folder bro" ed skills/bro/SKILL.md 'name: bro' 'name: bruh'
plant "an unquoted description with a colon fails" "wrap the whole description in double quotes" ed skills/bro/SKILL.md 'description: ' 'description: Note: '
plant "an agent whose name differs from its file fails" "differs from file name comment-sicko" ed agents/comment-sicko.md 'name: comment-sicko' 'name: sicko'
plant "an agent with no description fails" "frontmatter has no description" ed agents/comment-sicko.md 'description:' 'about:'
plant "a MAP row pointing at a missing path fails" "exists neither in legacy/ nor in the repo" ed legacy/MAP.md '`skills/grill-me`' '`skills/grill-you`'
plant "a MAP row naming a missing bstack subcommand fails" "is not a bin/bstack subcommand" ed legacy/MAP.md '`bin/bstack see-me`' '`bin/bstack gripe`'
plant "a skill missing from bstack-help fails" "skills/majordomo is not named in skills/bstack-help" edall skills/bstack-help/SKILL.md majordomo mjrdm
plant "a new skill outside the port and local-paths.txt fails" "is not in the port import commit" add_file skills/newone/SKILL.md $'---\nname: newone\ndescription: x\n---\n# New one\n'
plant "a changed port file with no forks.md row fails" "skills/tdd/SKILL.md differs from the port but has no row" ed skills/tdd/SKILL.md '# ' $'Local note.\n\n# '
plant "a forks.md row for an unchanged file fails" "has a row for skills/tdd/SKILL.md, which matches the port" ed third_party/pstack/forks.md '| `skills/reflect/SKILL.md`' $'| `skills/tdd/SKILL.md` | x | y | 2026-11-29 |\n| `skills/reflect/SKILL.md`'
plant "a test script missing from the README fails" "does not name tests/zzz_test.sh" add_file tests/zzz_test.sh $'#!/usr/bin/env bash\n'
plant "an Errors code the scripts never raise fails" "BSTACK_NO_GHOST is in none of" ed skills/see-me/SKILL.md 'NO_SESSION, NO_NOTE' 'NO_SESSION, NO_GHOST'
plant "a backticked repo path that does not exist fails" "does not exist" ed README.md '`docs/designs/bstack.md`' '`docs/designs/nope.md`'

exit $fails
