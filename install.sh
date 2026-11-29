#!/usr/bin/env bash
# Installs a tag of bstack as the live harness. Spec: docs/designs/bstack.md "Release 1".
#   install.sh [--dry-run] [--force-home] [<tag>]   no tag: tag main's HEAD live-YYYYMMDD-<sha7>
#   install.sh --rollback                           restore the newest backup
# Overrides for tests: BSTACK_HOME, CLAUDE_HOME, BSTACK_CLAUDE, BSTACK_TEST_FAIL_AFTER,
# BSTACK_TEST_CRASH_AFTER (step names: live, link, register, home, current).
set -euo pipefail

REPO=$(cd "$(dirname "$0")" && pwd)
BH=${BSTACK_HOME:-$HOME/.bstack}
CH=${CLAUDE_HOME:-$HOME/.claude}
CLAUDE=${BSTACK_CLAUDE:-claude}
LIVE=$BH/live
STATE=$BH/install.state
LOG=$BH/install.log
LOCK=$BH/install.lock
HOME_FILES="CLAUDE.md settings.json"
REG_FILES="plugins/installed_plugins.json plugins/known_marketplaces.json"

DRY=0 ROLLBACK=0 FORCE_HOME=0 TAG=""
for a in "$@"; do
  case $a in
    --dry-run) DRY=1 ;;
    --rollback) ROLLBACK=1 ;;
    --force-home) FORCE_HOME=1 ;;
    -h | --help)
      sed -n '2,6p' "$0"
      exit 0
      ;;
    -*)
      echo "unknown flag $a" >&2
      exit 2
      ;;
    *) TAG=$a ;;
  esac
done

log() {
  echo "$*"
  echo "$(date -u +%FT%TZ) $*" >>"$LOG"
}

# die CODE "what failed" "safe|not safe" "fix"
die() {
  {
    echo "$1: $2"
    echo "retry: $3"
    echo "log: $LOG"
    echo "fix: $4"
  } >&2
  echo "$(date -u +%FT%TZ) $1 $2" >>"$LOG"
  exit 1
}

mkdir -p "$BH"
chmod 700 "$BH"

take_lock() {
  if ! mkdir "$LOCK" 2>/dev/null; then
    local pid
    pid=$(cat "$LOCK/pid" 2>/dev/null || true)
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      die BSTACK_INSTALL_LOCKED "install.sh pid $pid holds $LOCK" "safe once it finishes" "wait for pid $pid to exit, then rerun"
    fi
    rm -rf "$LOCK"
    mkdir "$LOCK" || die BSTACK_INSTALL_LOCKED "could not take $LOCK" "safe" "rerun install.sh"
    log "BSTACK_LOCK_STALE_CLEARED: removed a lock left by dead pid ${pid:-unknown}"
  fi
  echo $$ >"$LOCK/pid"
  trap 'rm -rf "$LOCK"' EXIT
}

swap_link() {
  perl -e 'unlink "$ARGV[1].tmp"; symlink($ARGV[0], "$ARGV[1].tmp") or die $!; rename("$ARGV[1].tmp", $ARGV[1]) or die $!' "$1" "$2"
}

write_atomic() {
  cp "$1" "$2.tmp.$$" || return 1
  mv -f "$2.tmp.$$" "$2"
}

make_writable_rm() {
  [ -e "$1" ] || return 0
  chmod -R u+w "$1"
  rm -rf "$1"
}

backup() {
  local d
  d=$BH/backup/$(date +%Y%m%d-%H%M%S)-$$
  mkdir -p "$d/plugins"
  chmod 700 "$BH/backup" "$d"
  : >"$d/absent"
  for f in $HOME_FILES $REG_FILES; do
    if [ -e "$CH/$f" ] || [ -L "$CH/$f" ]; then
      cp -P "$CH/$f" "$d/$f"
      if [ -L "$CH/$f" ]; then echo "$f -> $(readlink "$CH/$f")" >>"$d/links"; fi
    else
      echo "$f" >>"$d/absent"
    fi
  done
  if [ -L "$LIVE/current" ]; then readlink "$LIVE/current" >"$d/current.target"; fi
  if [ -f "$BH/CURRENT" ]; then cp "$BH/CURRENT" "$d/CURRENT"; fi
  echo "$d"
}

restore() {
  local d=$1 f
  for f in $HOME_FILES $REG_FILES; do
    if grep -qx "$f" "$d/absent"; then
      rm -f "$CH/$f"
    else
      mkdir -p "$(dirname "$CH/$f")"
      if [ -L "$d/$f" ]; then
        rm -f "$CH/$f"
        cp -P "$d/$f" "$CH/$f"
      else
        write_atomic "$d/$f" "$CH/$f"
      fi
    fi
  done
  if [ -f "$d/current.target" ]; then
    swap_link "$(cat "$d/current.target")" "$LIVE/current"
  else
    rm -f "$LIVE/current"
  fi
  if [ -f "$d/CURRENT" ]; then
    write_atomic "$d/CURRENT" "$BH/CURRENT"
  else
    rm -f "$BH/CURRENT"
  fi
}

latest_backup() {
  { ls -1d "$BH"/backup/*/ 2>/dev/null || true; } | sort | tail -1 | sed 's#/$##'
}

if [ "$ROLLBACK" = 1 ]; then
  take_lock
  b=$(latest_backup)
  [ -n "$b" ] || die BSTACK_NO_BACKUP "no backup under $BH/backup" "safe" "install a tag with install.sh <tag> instead"
  restore "$b"
  log "rolled back to the state saved in $b (live tag: $(cat "$BH/CURRENT" 2>/dev/null || echo none))"
  echo "restart open sessions to pick it up"
  exit 0
fi

take_lock

if [ -f "$STATE" ]; then
  b=$(sed -n 's/^backup=//p' "$STATE")
  last=$(tail -1 "$STATE.steps" 2>/dev/null || true)
  restore "$b"
  rm -f "$STATE" "$STATE.steps"
  die BSTACK_RECOVERED "an earlier install stopped after step '${last:-none}'. Restored the state saved in $b" "safe" "rerun install.sh"
fi

git -C "$REPO" rev-parse --git-dir >/dev/null

if [ -z "$TAG" ]; then
  branch=$(git -C "$REPO" symbolic-ref --short -q HEAD || echo detached)
  if [ "$DRY" = 1 ]; then
    REF=HEAD
    TAG=live-$(date +%Y%m%d)-$(git -C "$REPO" rev-parse --short=7 HEAD)
    log "dry run of HEAD on $branch as $TAG"
  else
    [ "$branch" = main ] || die BSTACK_NOT_MAIN "$REPO is on $branch" "safe" "run install.sh from the main checkout, or pass a tag"
    [ -z "$(git -C "$REPO" status --porcelain)" ] || die BSTACK_DIRTY_MAIN "main has uncommitted changes" "safe" "commit or discard them, then rerun"
    TAG=live-$(date +%Y%m%d)-$(git -C "$REPO" rev-parse --short=7 HEAD)
    live_tag=$(cat "$BH/CURRENT" 2>/dev/null || true)
    if [ -n "$live_tag" ] && git -C "$REPO" rev-parse -q --verify "refs/tags/$live_tag" >/dev/null &&
      git -C "$REPO" diff --quiet "$live_tag" HEAD -- . ':(exclude)CHANGELOG.md'; then
      TAG=$live_tag
    fi
    if git -C "$REPO" rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
      log "using existing tag $TAG"
    else
      git -C "$REPO" tag "$TAG" HEAD
      log "tagged $TAG at $(git -C "$REPO" rev-parse HEAD)"
    fi
    REF=$TAG
  fi
else
  git -C "$REPO" rev-parse -q --verify "refs/tags/$TAG" >/dev/null || die BSTACK_NO_TAG "tag $TAG not found in $REPO" "safe" "git -C $REPO tag -l 'live-*' lists the tags"
  REF=$TAG
fi

STAGE=$BH/staging/$TAG
make_writable_rm "$STAGE"
mkdir -p "$STAGE"
git -C "$REPO" archive "$REF" | tar -x -C "$STAGE"
jq --arg v "$TAG" '.version = $v' "$STAGE/.claude-plugin/plugin.json" >"$STAGE/plugin.json.tmp"
mv "$STAGE/plugin.json.tmp" "$STAGE/.claude-plugin/plugin.json"

"$CLAUDE" plugin validate "$STAGE" >>"$LOG" 2>&1 || die BSTACK_INVALID_PLUGIN "claude plugin validate failed on $TAG" "safe" "run claude plugin validate $STAGE and fix the errors"

hook_names() { tr -d '"' | sed -E 's/^[^ ]*\///; s/[ ;].*$//'; }
dup=$(comm -12 \
  <(jq -r '.hooks // {} | .[][] | .hooks[]?.command' "$STAGE/home/settings.json" | awk '{print $1}' | hook_names | sort -u) \
  <(jq -r '.hooks // {} | .[][] | .hooks[]?.command' "$STAGE/hooks/hooks.json" | awk '{print $1}' | hook_names | sort -u))
[ -z "$dup" ] || die BSTACK_DUP_HOOK "hook in both home/settings.json and hooks/hooks.json: $dup" "safe" "remove it from home/settings.json"

chmod -R a-w "$STAGE"

home_diff() {
  local base=$1 f rc=0
  for f in $HOME_FILES; do
    if [ "$f" = settings.json ]; then
      diff -u <(jq -S . "$CH/$f" 2>/dev/null || true) <(jq -S . "$base/$f") --label "live $f" --label "$TAG $f" || rc=1
    else
      diff -u "$CH/$f" "$base/$f" --label "live $f" --label "$TAG $f" 2>/dev/null || rc=1
    fi
  done
  return $rc
}

PREV=$(cat "$BH/CURRENT" 2>/dev/null || true)

if [ -n "$PREV" ] && [ "$FORCE_HOME" = 0 ] && [ -d "$LIVE/$PREV/home" ]; then
  if ! home_diff "$LIVE/$PREV/home" >/dev/null; then
    TAG_SAVE=$TAG
    TAG=$PREV
    home_diff "$LIVE/$PREV/home" >&2 || true
    TAG=$TAG_SAVE
    die BSTACK_HOME_DRIFT "live home files changed since $PREV was installed (diff above, + is what $PREV wrote)" "safe" "copy the change into home/ and commit it, or pass --force-home to drop it"
  fi
fi

if [ "$DRY" = 1 ]; then
  echo "== home files: live vs $TAG"
  home_diff "$STAGE/home" || true
  jq -e '.bstack' "$CH/plugins/known_marketplaces.json" >/dev/null 2>&1 && echo "marketplace bstack: registered" || echo "marketplace bstack: would register at $LIVE/current"
  echo "live tag now: ${PREV:-none}"
  make_writable_rm "$STAGE"
  exit 0
fi

if [ "$PREV" = "$TAG" ] && [ "$(readlink "$LIVE/current" 2>/dev/null)" = "$TAG" ] && home_diff "$STAGE/home" >/dev/null; then
  make_writable_rm "$STAGE"
  log "$TAG is already live, nothing to do"
  exit 0
fi

B=$(backup)
echo "backup=$B" >"$STATE"
: >"$STATE.steps"

fail() {
  restore "$B"
  rm -f "$STATE" "$STATE.steps"
  die BSTACK_INSTALL_FAILED "step '$1' failed installing $TAG. Restored the state saved in $B" "safe" "read $LOG, fix the cause, rerun install.sh"
}

step_done() {
  echo "$1" >>"$STATE.steps"
  [ "${BSTACK_TEST_CRASH_AFTER:-}" = "$1" ] && kill -9 $$
  [ "${BSTACK_TEST_FAIL_AFTER:-}" = "$1" ] && fail "$1"
  return 0
}

step_live() {
  mkdir -p "$LIVE" || return 1
  if [ -d "$LIVE/$TAG" ]; then
    make_writable_rm "$STAGE" || return 1
  else
    chmod u+w "$STAGE" || return 1
    mv "$STAGE" "$LIVE/$TAG" || return 1
    chmod a-w "$LIVE/$TAG" || return 1
  fi
}

step_register() {
  if jq -e '.bstack' "$CH/plugins/known_marketplaces.json" >/dev/null 2>&1; then
    "$CLAUDE" plugin marketplace update bstack || return 1
  else
    "$CLAUDE" plugin marketplace add "$LIVE/current" || return 1
  fi
  if jq -e '.plugins["bstack@bstack"]' "$CH/plugins/installed_plugins.json" >/dev/null 2>&1; then
    "$CLAUDE" plugin update bstack@bstack || return 1
  else
    "$CLAUDE" plugin install bstack@bstack || return 1
  fi
}

step_home() {
  local f
  for f in $HOME_FILES; do
    write_atomic "$LIVE/$TAG/home/$f" "$CH/$f" || return 1
    chmod u+w "$CH/$f" || return 1
  done
}

step_current() {
  echo "$TAG" >"$BH/CURRENT.tmp" || return 1
  mv -f "$BH/CURRENT.tmp" "$BH/CURRENT" || return 1
}

step_live >>"$LOG" 2>&1 || fail live
step_done live
swap_link "$TAG" "$LIVE/current" >>"$LOG" 2>&1 || fail link
step_done link
step_register >>"$LOG" 2>&1 || fail register
step_done register
step_home >>"$LOG" 2>&1 || fail home
step_done home
step_current >>"$LOG" 2>&1 || fail current
step_done current
rm -f "$STATE" "$STATE.steps"
log "installed $TAG (was ${PREV:-none}); backup in $B"

changelog() {
  local since entry
  if [ -n "$PREV" ] && git -C "$REPO" rev-parse -q --verify "refs/tags/$PREV" >/dev/null; then
    since=$(git -C "$REPO" log --format='- %s' --invert-grep --grep='^CHANGELOG: install ' "$PREV..$TAG")
  else
    since="- first install"
  fi
  entry=$(printf '## %s (%s)\n%s\n' "$TAG" "$(date +%F)" "${since:-- same commit as $PREV}")
  if [ "$(git -C "$REPO" symbolic-ref --short -q HEAD)" = main ] && [ -z "$(git -C "$REPO" status --porcelain)" ]; then
    printf '\n%s\n' "$entry" >>"$REPO/CHANGELOG.md"
    git -C "$REPO" commit -q -m "CHANGELOG: install $TAG" -- CHANGELOG.md
    log "CHANGELOG.md entry committed on main"
  else
    log "main checkout not clean, so CHANGELOG.md was not updated. Entry:"
    echo "$entry"
  fi
}
changelog

prune() {
  local keep t
  keep=$( (
    echo "$TAG"
    echo "$PREV"
    ls -1td "$LIVE"/live-* 2>/dev/null | head -3 | xargs -n1 basename
  ) | sort -u)
  for t in "$LIVE"/live-*; do
    [ -e "$t" ] || continue
    t=${t##*/}
    echo "$keep" | grep -qx "$t" || {
      make_writable_rm "$LIVE/$t"
      log "removed old live tag $t"
    }
  done
  find "$BH/backup" -mindepth 1 -maxdepth 1 -type d -mtime +30 -exec rm -rf {} + 2>/dev/null || true
}
prune

echo "restart open sessions to pick up $TAG"
