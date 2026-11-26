#!/usr/bin/env bash
set -euo pipefail
# Deterministic collector for the harness-audit skill. Read-only — prints facts,
# proposes nothing. The skill (latent side) interprets this output.

CLAUDE_DIR="$HOME/.claude"
SKILLS_DIR="$CLAUDE_DIR/skills"
PROJECTS_DIR="$CLAUDE_DIR/projects"
MEMORY_DIR="$PROJECTS_DIR/-Users-billy/memory"
WINDOW_DAYS="${WINDOW_DAYS:-60}"

echo "== CLAUDE.md (always loaded, every session and subagent) =="
wc -l -c "$CLAUDE_DIR/CLAUDE.md"

echo
echo "== skills: symlink health + description length (cap ~350 chars) =="
desc_total=0
for entry in "$SKILLS_DIR"/* "$HOME/.bstack/live/current/skills"/*; do
  [ -e "$entry" ] || [ -L "$entry" ] || continue
  name=$(basename "$entry")
  if [ -L "$entry" ] && [ ! -e "$entry" ]; then
    echo "BROKEN SYMLINK: $name -> $(readlink "$entry")"
    continue
  fi
  md="$entry/SKILL.md"
  if [ ! -f "$md" ]; then
    echo "NO SKILL.MD: $name"
    continue
  fi
  desc=$(awk '/^description:/{sub(/^description:[[:space:]]*/,""); print; exit}' "$md")
  n=${#desc}
  desc_total=$((desc_total + n))
  flag=""
  [ "$n" -gt 350 ] && flag="  <-- OVER CAP"
  echo "$name: ${n} chars${flag}"
done
echo "TOTAL description chars (loaded every session): $desc_total"

echo
echo "== skill invocations in transcripts, last $WINDOW_DAYS days =="
# Skill tool calls serialize as "skill":"<name>" in session JSONL.
find "$PROJECTS_DIR" -name '*.jsonl' -mtime "-$WINDOW_DAYS" -print0 2>/dev/null |
  xargs -0 grep -ho '"skill"[[:space:]]*:[[:space:]]*"[^"]*"' 2>/dev/null |
  sed 's/.*"skill"[[:space:]]*:[[:space:]]*"//; s/"$//' |
  sort | uniq -c | sort -rn || true
echo "(skills absent from this list had zero invocations in the window)"

echo
echo "== hooks wired in settings.json =="
jq -r '.hooks // {} | to_entries[] | .key as $event | .value[] | .hooks[]? | "\($event)\t\(.command)"' "$CLAUDE_DIR/settings.json" |
  while IFS=$'\t' read -r event cmd; do
    bin=$(echo "$cmd" | awk '{print $1}')
    # strip shell quoting and expand a leading ~ so -x tests the real path
    bin="${bin%\'}"
    bin="${bin#\'}"
    bin="${bin%\"}"
    bin="${bin#\"}"
    bin="${bin/#\~/$HOME}"
    status="ok"
    case "$bin" in */*) ;; *)
      echo "$event: $cmd  [inline shell, not checked]"
      continue
      ;;
    esac
    [ ! -e "$bin" ] && status="MISSING FILE"
    [ -e "$bin" ] && [ ! -x "$bin" ] && status="NOT EXECUTABLE"
    echo "$event: $cmd  [$status]"
  done

echo
echo "== hook scripts in ~/.claude/hooks that settings.json does not reference =="
for f in "$CLAUDE_DIR"/hooks/*; do
  [ -f "$f" ] || continue
  grep -q "$(basename "$f")" "$CLAUDE_DIR/settings.json" || echo "UNWIRED: $f"
done

echo
echo "== output styles =="
ls "$CLAUDE_DIR/output-styles" 2>/dev/null || echo "(none)"

echo
echo "== auto-memory =="
[ -f "$MEMORY_DIR/MEMORY.md" ] && wc -l "$MEMORY_DIR/MEMORY.md" || echo "no MEMORY.md"
find "$MEMORY_DIR" -name '*.md' ! -name 'MEMORY.md' 2>/dev/null | wc -l | awk '{print $1 " memory files"}'
