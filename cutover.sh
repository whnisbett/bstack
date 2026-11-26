#!/usr/bin/env bash
# One-time switch from chezmoi symlinks to bstack. Spec: docs/designs/bstack.md "Cutover".
#   cutover.sh [--dry-run]
# 1. Fails if a bstack skill points into ~/.agents/skills or contains a symlink.
# 2. Adds "bstack" to groups in the chezmoi config, so chezmoi stops managing the paths install.sh owns.
# 3. Moves ~/.claude/skills/<name> links for every bstack skill to ~/.bstack/cutover-backup/.
# Run install.sh right after it. Undo: move the links back and drop "bstack" from the groups.
set -euo pipefail

REPO=$(cd "$(dirname "$0")" && pwd)
BH=${BSTACK_HOME:-$HOME/.bstack}
CH=${CLAUDE_HOME:-$HOME/.claude}
CZ=${CHEZMOI_CONFIG:-$HOME/.config/chezmoi/chezmoi.toml}
DRY=0
[ "${1:-}" = --dry-run ] && DRY=1

run() { if [ "$DRY" = 1 ]; then echo "would: $*"; else "$@"; fi; }

bad_links=$(find "$REPO/skills" -type l)
bad_paths=$(grep -rnE '\.agents/skills/[a-z-]+/' "$REPO/skills" || true)
if [ -n "$bad_links$bad_paths" ]; then
  echo "BSTACK_CUTOVER_PATHS: skills still point outside the repo:" >&2
  printf '%s\n%s\n' "$bad_links" "$bad_paths" >&2
  echo "fix: replace them with \${CLAUDE_SKILL_DIR} or \${CLAUDE_PLUGIN_ROOT} paths" >&2
  exit 1
fi
echo "skills: no symlinks or ~/.agents/skills paths"

if grep -q '"bstack"' "$CZ"; then
  echo "chezmoi: bstack group already set in $CZ"
else
  grep -q '^groups = \[' "$CZ" || {
    echo "BSTACK_CUTOVER_CHEZMOI: no groups line in $CZ" >&2
    exit 1
  }
  run sed -i '' 's/^groups = \[\(.*\)\]/groups = [\1,"bstack"]/' "$CZ"
  echo "chezmoi: added bstack to groups in $CZ"
fi

stamp=$(date +%Y%m%d-%H%M%S)
dest=$BH/cutover-backup/$stamp
for d in "$REPO"/skills/*/; do
  name=$(basename "$d")
  link=$CH/skills/$name
  if [ -L "$link" ]; then
    run mkdir -p "$dest"
    [ "$DRY" = 1 ] || echo "$name -> $(readlink "$link")" >>"$dest/links.txt"
    run mv "$link" "$dest/$name"
  elif [ -e "$link" ]; then
    echo "BSTACK_CUTOVER_NOT_LINK: $link is a real folder, not a link. Move it aside by hand, then rerun." >&2
    exit 1
  fi
done
[ "$DRY" = 1 ] || [ ! -d "$dest" ] || echo "moved skill links to $dest (targets in links.txt)"

left=$(chezmoi managed 2>/dev/null | grep -E '^\.claude/(CLAUDE\.md|settings\.json|hooks)$' || true)
if [ "$DRY" = 0 ] && [ -n "$left" ]; then
  echo "BSTACK_CUTOVER_CHEZMOI: chezmoi still manages: $left" >&2
  echo "fix: check that ~/.dotfiles/.chezmoiignore has the bstack block" >&2
  exit 1
fi
echo "next: $REPO/install.sh --dry-run, then $REPO/install.sh"
