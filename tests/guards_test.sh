#!/usr/bin/env bash
# Tests for the agent guards in script/: prose-guard and skill-lint, run on planted examples.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
PG=$SRC/script/prose-guard
SL=$SRC/script/skill-lint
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

printf '# Notes\n\nWe leverage things.\n' >"$T/bad.md"
out=$("$PG" "$T/bad.md")
check "prose guard flags a banned word with file and line" "[ $? = 1 ] && echo \"\$out\" | grep -q 'bad.md:3: banned word \"leverage\"'"

printf 'We are leveraging it, utilizing more and delving deep.\n' >"$T/inflected.md"
out=$("$PG" "$T/inflected.md")
check "inflected banned words are flagged" "[ $? = 1 ] && echo \"\$out\" | grep -q leveraging && echo \"\$out\" | grep -q utilizing && echo \"\$out\" | grep -q delving"

"$PG" --commit-msg >/dev/null 2>&1
check "commit-msg mode without a file exits 2" "[ $? = 2 ]"

printf 'Plain `leverage` in code, "robust" in quotes.\n\n```\nleverage in a fence\n```\n' >"$T/ok.md"
out=$("$PG" "$T/ok.md")
check "code spans, quotes and fences are ignored" "[ $? = 0 ] && [ -z \"\$out\" ]"

printf 'The harness and keats orchestrate the day.\n' >"$T/allowed.md"
check "words in .bstack/prose-allow pass" "'$PG' '$T/allowed.md'"

printf 'Add a robust widget\n# leverage in a comment line\n' >"$T/msg"
out=$("$PG" --commit-msg "$T/msg")
check "commit message: banned word fails, comment lines skipped" "[ $? = 1 ] && echo \"\$out\" | grep -q 'commit message:1: banned word \"robust\"' && ! echo \"\$out\" | grep -q leverage"

mkdir -p "$T/skills/a"
printf -- '---\nname: a\ndescription: Does a thing.\n---\n' >"$T/skills/a/SKILL.md"
out=$("$SL" "$T/skills/a/SKILL.md")
check "skill without trigger or NOT-for fails" "[ $? = 1 ] && echo \"\$out\" | grep -q 'trigger phrase' && echo \"\$out\" | grep -q 'NOT for'"
printf -- '---\nname: a\ndescription: Does a thing. Use for: x. NOT for: y.\n---\n' >"$T/skills/a/SKILL.md"
check "skill with trigger and NOT-for passes" "'$SL' '$T/skills/a/SKILL.md'"
printf -- '---\ndescription: Use for: x. NOT for: y.\n---\n' >"$T/skills/a/SKILL.md"
printf -- '---\nname: a\ndescription: Use for NOT for\n---\n' >"$T/skills/a/SKILL.md"
out=$("$SL" "$T/skills/a/SKILL.md")
check "empty trigger and NOT-for text fails" "[ $? = 1 ] && echo \"\$out\" | grep -q 'trigger phrase' && echo \"\$out\" | grep -q 'NOT for'"
printf -- '---\ndescription: Use for: x. NOT for: y.\n---\n' >"$T/skills/a/SKILL.md"
out=$("$SL" "$T/skills/a/SKILL.md")
check "skill without a name fails" "[ $? = 1 ] && echo \"\$out\" | grep -q 'no name'"
out=$(cd "$SRC" && "$SL" skills/keats/SKILL.md)
check "baselined skill (keats) passes without NOT-for" "[ $? = 0 ]"

echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
