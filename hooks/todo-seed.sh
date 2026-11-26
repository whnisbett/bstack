#!/bin/bash
# SessionStart hook: seed the session with open work (delivery loop).
# Prints: the [billy] action lane, the cwd repo's agent_docs TODO section,
# and stale flags on items >21 days old. See documentation/ops/delivery_loop.md.
set -uo pipefail

INPUT=$(cat)
CWD=$(printf '%s' "$INPUT" | jq -r '.cwd // empty' 2>/dev/null)
[ -z "$CWD" ] && CWD=$PWD

DOCS=~/Projects/documentation
STALE_DAYS=21
NOW=$(date +%s)
COLLECTED=""

emit() {  # $1: section header, $2: lines; prints and collects for stale check
  [ -z "$2" ] && return
  echo "$1"
  printf '%s\n\n' "$2"
  COLLECTED="$COLLECTED
$2"
}

if [ -f "$DOCS/TODO.md" ]; then
  emit "── [billy] action lane ($DOCS/TODO.md) ──" \
    "$(grep '^- \*\*\[billy\]' "$DOCS/TODO.md")"
fi

# repo in scope: nearest ancestor of cwd with agent_docs/INDEX.md
DIR=$CWD
while [ "$DIR" != "/" ]; do
  if [ -f "$DIR/agent_docs/INDEX.md" ]; then
    emit "── open TODO for this repo ($DIR/agent_docs/INDEX.md) ──" \
      "$(awk '/^## TODO/{f=1;next} /^## /{f=0} f' "$DIR/agent_docs/INDEX.md" \
         | grep -v '^Reading this index' | sed '/^$/d')"
    break
  fi
  DIR=$(dirname "$DIR")
done

STALE=""
while IFS= read -r line; do
  case "$line" in
    -\ \*\*\[*) ;;
    *) continue ;;
  esac
  d=$(printf '%s' "$line" | grep -oE '\(20[0-9]{2}-[0-9]{2}-[0-9]{2}\)' | head -1 | tr -d '()')
  [ -z "$d" ] && continue
  ts=$(date -j -f '%Y-%m-%d' "$d" +%s 2>/dev/null) || continue
  age=$(( (NOW - ts) / 86400 ))
  if [ "$age" -gt "$STALE_DAYS" ]; then
    STALE="$STALE
  ${age}d: $(printf '%s' "$line" | cut -c1-100)"
  fi
done <<EOF
$COLLECTED
EOF

if [ -n "$STALE" ]; then
  echo "⚠ stale items (>${STALE_DAYS} days old — re-triage or delete):$STALE"
fi
exit 0
