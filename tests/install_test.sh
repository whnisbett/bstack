#!/usr/bin/env bash
# Fixture tests for install.sh: temp home dirs, a fake claude CLI, a temp copy of this repo on main.
# Run: tests/install_test.sh
set -uo pipefail

SRC=$(cd "$(dirname "$0")/.." && pwd)
PASS=0 FAILS=0
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t

setup() {
  T=$(mktemp -d)
  export BSTACK_HOME=$T/bh CLAUDE_HOME=$T/ch BSTACK_CLAUDE=$T/bin/claude
  unset BSTACK_TEST_FAIL_AFTER BSTACK_TEST_CRASH_AFTER FAKE_CLAUDE_FAIL
  mkdir -p "$T/ch/plugins" "$T/bin" "$T/repo"
  echo "old claude md" >"$T/ch/CLAUDE.md"
  echo '{"model":"old"}' >"$T/ch/settings.json"
  echo '{"version":2,"plugins":{}}' >"$T/ch/plugins/installed_plugins.json"
  echo '{}' >"$T/ch/plugins/known_marketplaces.json"
  cat >"$BSTACK_CLAUDE" <<'EOF'
#!/usr/bin/env bash
if [ -n "${FAKE_CLAUDE_FAIL:-}" ] && [[ "$*" == *"$FAKE_CLAUDE_FAIL"* ]]; then echo "fake failure: $*" >&2; exit 1; fi
K=$CLAUDE_HOME/plugins/known_marketplaces.json I=$CLAUDE_HOME/plugins/installed_plugins.json S=$CLAUDE_HOME/settings.json
edit() { jq "${@:2}" "$1" > "$1.t" && mv "$1.t" "$1"; }
case "$*" in
  "plugin validate "*) [ -f "$3/.claude-plugin/plugin.json" ] ;;
  "plugin marketplace add "*)
    edit "$K" --arg p "$4" '.bstack = {source: {source: "directory", path: $p}}'
    edit "$S" --arg p "$4" '.extraKnownMarketplaces.bstack = {source: {source: "directory", path: $p}}' ;;
  "plugin install bstack@bstack")
    edit "$I" '.plugins["bstack@bstack"] = [{scope: "user"}]'
    edit "$S" '.enabledPlugins["bstack@bstack"] = true' ;;
  "plugin marketplace update bstack"|"plugin update bstack@bstack") ;;
  *) echo "fake claude: unexpected $*" >&2; exit 1 ;;
esac
EOF
  chmod +x "$BSTACK_CLAUDE"
  (cd "$SRC" && git ls-files -co --exclude-standard | rsync -a --files-from=- . "$T/repo/")
  [ -f "$T/repo/CHANGELOG.md" ] || echo "# CHANGELOG" >"$T/repo/CHANGELOG.md"
  git -C "$T/repo" init -q -b main && git -C "$T/repo" config core.hooksPath /dev/null && git -C "$T/repo" add -A && git -C "$T/repo" commit -qm base
  INSTALL=$T/repo/install.sh
}

teardown() {
  chmod -R u+w "$T" 2>/dev/null
  rm -rf "$T"
}

fingerprint() {
  local f
  for f in CLAUDE.md settings.json plugins/installed_plugins.json plugins/known_marketplaces.json; do
    if [ -e "$CLAUDE_HOME/$f" ]; then shasum "$CLAUDE_HOME/$f" | cut -c1-40; else echo "absent $f"; fi
  done
  readlink "$BSTACK_HOME/live/current" 2>/dev/null || echo "no link"
  cat "$BSTACK_HOME/CURRENT" 2>/dev/null || echo "no CURRENT"
}

ok() {
  PASS=$((PASS + 1))
  echo "ok   $1"
}
bad() {
  FAILS=$((FAILS + 1))
  echo "FAIL $1"
  [ -n "${2:-}" ] && echo "     $2"
}
check() { if eval "$2"; then ok "$1"; else bad "$1" "$2"; fi; }

new_commit() {
  echo "$1" >>"$T/repo/home/CLAUDE.md"
  git -C "$T/repo" commit -qam "$1"
}

t_fresh_install() {
  setup
  out=$("$INSTALL" 2>&1)
  rc=$?
  tag=$(cat "$BSTACK_HOME/CURRENT" 2>/dev/null)
  check "fresh install exits 0" "[ $rc = 0 ]"
  check "CURRENT holds a live tag" "[[ '$tag' == live-* ]]"
  check "current link points at the tag" "[ \"\$(readlink $BSTACK_HOME/live/current)\" = '$tag' ]"
  check "CLAUDE.md is the repo copy" "cmp -s $CLAUDE_HOME/CLAUDE.md $T/repo/home/CLAUDE.md"
  check "settings.json is the repo copy" "[ \"\$(jq -S . $CLAUDE_HOME/settings.json)\" = \"\$(jq -S . $T/repo/home/settings.json)\" ]"
  check "marketplace registered at the link" "jq -e '.bstack.source.path == \"$BSTACK_HOME/live/current\"' $CLAUDE_HOME/plugins/known_marketplaces.json >/dev/null"
  check "plugin.json version stamped" "jq -e '.version == \"$tag\"' $BSTACK_HOME/live/$tag/.claude-plugin/plugin.json >/dev/null"
  check "live folder read-only" "[ ! -w $BSTACK_HOME/live/$tag/install.sh ]"
  check "CHANGELOG entry committed" "grep -q '## $tag' $T/repo/CHANGELOG.md && [ -z \"\$(git -C $T/repo status --porcelain)\" ]"
  check "home CLAUDE.md writable" "[ -w $CLAUDE_HOME/CLAUDE.md ]"
  teardown
}

t_twice_same_tag() {
  setup
  "$INSTALL" >/dev/null 2>&1
  before=$(fingerprint)
  nb=$(ls "$BSTACK_HOME/backup" | wc -l)
  cl=$(shasum "$T/repo/CHANGELOG.md")
  tag=$(cat "$BSTACK_HOME/CURRENT")
  out=$("$INSTALL" "$tag" 2>&1)
  rc=$?
  check "second install of the same tag exits 0" "[ $rc = 0 ]"
  check "second install changes nothing" "[ \"$before\" = \"\$(fingerprint)\" ] && [ $nb = \$(ls $BSTACK_HOME/backup | wc -l) ] && [ '$cl' = \"\$(shasum $T/repo/CHANGELOG.md)\" ]"
  teardown
}

t_fail_after_each_step() {
  local s
  for s in live link register home current; do
    setup
    before=$(fingerprint)
    out=$(BSTACK_TEST_FAIL_AFTER=$s "$INSTALL" 2>&1)
    rc=$?
    check "fail after '$s' exits non-zero with BSTACK_INSTALL_FAILED" "[ $rc != 0 ] && echo \"\$out\" | grep -q BSTACK_INSTALL_FAILED"
    check "fail after '$s' leaves state as it was" "[ \"$before\" = \"\$(fingerprint)\" ]"
    check "fail after '$s' leaves no state file" "[ ! -e $BSTACK_HOME/install.state ]"
    teardown
  done
}

t_fail_over_previous_install() {
  setup
  "$INSTALL" >/dev/null 2>&1
  new_commit "second"
  before=$(fingerprint)
  out=$(FAKE_CLAUDE_FAIL="plugin update" "$INSTALL" 2>&1)
  rc=$?
  check "failed upgrade exits non-zero" "[ $rc != 0 ]"
  check "failed upgrade keeps the previous tag live" "[ \"$before\" = \"\$(fingerprint)\" ]"
  teardown
}

t_crash_and_rerun() {
  local s
  for s in link register home; do
    setup
    before=$(fingerprint)
    BSTACK_TEST_CRASH_AFTER=$s "$INSTALL" >/dev/null 2>&1
    check "crash after '$s' leaves a state file" "[ -f $BSTACK_HOME/install.state ]"
    out=$("$INSTALL" 2>&1)
    rc=$?
    check "rerun after crash at '$s' reports BSTACK_RECOVERED" "[ $rc != 0 ] && echo \"\$out\" | grep -q BSTACK_RECOVERED"
    check "rerun after crash at '$s' restores the old state" "[ \"$before\" = \"\$(fingerprint)\" ]"
    out=$("$INSTALL" 2>&1)
    rc=$?
    check "third run after crash at '$s' installs" "[ $rc = 0 ]"
    teardown
  done
}

t_rollback() {
  setup
  "$INSTALL" >/dev/null 2>&1
  t1=$(cat "$BSTACK_HOME/CURRENT")
  fp1=$(fingerprint)
  new_commit "second"
  "$INSTALL" >/dev/null 2>&1
  t2=$(cat "$BSTACK_HOME/CURRENT")
  check "second install moves to a new tag" "[ '$t1' != '$t2' ]"
  check "second install CHANGELOG lists the new commit" "grep -A2 '## $t2' $T/repo/CHANGELOG.md | grep -q -- '- second'"
  check "second install CHANGELOG leaves out the first install's own commit" "! sed -n '/## $t2/,\$p' $T/repo/CHANGELOG.md | grep -q -- '- CHANGELOG: install'"
  "$INSTALL" --rollback >/dev/null 2>&1
  check "rollback restores the first tag's state" "[ \"$fp1\" = \"\$(fingerprint)\" ]"
  teardown
}

t_errors() {
  setup
  out=$("$INSTALL" --rollback 2>&1)
  check "rollback with no backup gives BSTACK_NO_BACKUP" "echo \"\$out\" | grep -q BSTACK_NO_BACKUP"
  mkdir -p "$BSTACK_HOME/install.lock"
  sleep 300 &
  echo $! >"$BSTACK_HOME/install.lock/pid"
  out=$("$INSTALL" 2>&1)
  check "held lock gives BSTACK_INSTALL_LOCKED" "echo \"\$out\" | grep -q BSTACK_INSTALL_LOCKED"
  kill %1 2>/dev/null
  wait 2>/dev/null
  out=$("$INSTALL" 2>&1)
  rc=$?
  check "lock of a dead pid is cleared" "[ $rc = 0 ] && grep -q BSTACK_LOCK_STALE_CLEARED $BSTACK_HOME/install.log"
  echo dirty >>"$T/repo/README.md"
  out=$("$INSTALL" 2>&1)
  check "dirty main gives BSTACK_DIRTY_MAIN" "echo \"\$out\" | grep -q BSTACK_DIRTY_MAIN"
  git -C "$T/repo" checkout -q README.md
  out=$("$INSTALL" no-such-tag 2>&1)
  check "unknown tag gives BSTACK_NO_TAG" "echo \"\$out\" | grep -q BSTACK_NO_TAG"
  echo '{"model":"changed by hand"}' >"$CLAUDE_HOME/settings.json"
  new_commit "third"
  before=$(fingerprint)
  out=$("$INSTALL" 2>&1)
  check "edited live settings give BSTACK_HOME_DRIFT and change nothing" "echo \"\$out\" | grep -q BSTACK_HOME_DRIFT && [ \"$before\" = \"\$(fingerprint)\" ]"
  out=$("$INSTALL" --force-home 2>&1)
  rc=$?
  check "--force-home installs over the drift" "[ $rc = 0 ]"
  teardown

  setup
  jq '.hooks.SessionStart += [{hooks: [{type: "command", command: "/x/.claude/hooks/session-start.sh"}]}]' "$T/repo/home/settings.json" >"$T/s" && mv "$T/s" "$T/repo/home/settings.json"
  git -C "$T/repo" commit -qam dup
  before=$(fingerprint)
  out=$("$INSTALL" 2>&1)
  check "hook in both files gives BSTACK_DUP_HOOK and changes nothing" "echo \"\$out\" | grep -q BSTACK_DUP_HOOK && [ \"$before\" = \"\$(fingerprint)\" ]"
  teardown
}

t_dry_run() {
  setup
  before=$(fingerprint)
  git -C "$T/repo" checkout -q -b feature
  out=$("$INSTALL" --dry-run 2>&1)
  rc=$?
  check "dry run on a branch exits 0 and prints the diff" "[ $rc = 0 ] && echo \"\$out\" | grep -q '^+++ live-'"
  check "dry run changes nothing and makes no tag" "[ \"$before\" = \"\$(fingerprint)\" ] && [ -z \"\$(git -C $T/repo tag)\" ]"
  out=$("$INSTALL" 2>&1)
  check "real install off main gives BSTACK_NOT_MAIN" "echo \"\$out\" | grep -q BSTACK_NOT_MAIN"
  teardown
}

t_prune() {
  setup
  local i
  for i in 1 2 3 4 5; do
    new_commit "c$i"
    "$INSTALL" --force-home >/dev/null 2>&1
    sleep 1
  done
  n=$(find "$BSTACK_HOME/live" -mindepth 1 -maxdepth 1 -name 'live-*' | wc -l | tr -d ' ')
  check "keeps at most 4 live folders (current, previous, newest 3)" "[ $n -le 4 ] && [ -d $BSTACK_HOME/live/\$(cat $BSTACK_HOME/CURRENT) ]"
  teardown
}

t_fresh_install
t_twice_same_tag
t_fail_after_each_step
t_fail_over_previous_install
t_crash_and_rerun
t_rollback
t_errors
t_dry_run
t_prune
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
