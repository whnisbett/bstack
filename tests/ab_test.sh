#!/usr/bin/env bash
# Fixture tests for bin/bstack ab: temp homes, a temp bstack repo with a live tag and candidate branches,
# a fake pane launcher, and fake transcripts.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=$SRC/bin/bstack
PASS=0 FAILS=0
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
ok() { PASS=$((PASS + 1)); echo "ok   $1"; }
bad() { FAILS=$((FAILS + 1)); echo "FAIL $1"; echo "     $2"; }
check() { if eval "$2"; then ok "$1"; else bad "$1" "$2"; fi; }

T=$(mktemp -d); trap 'chmod -R u+w "$T"; rm -rf "$T"' EXIT
export BSTACK_HOME=$T/bh BSTACK_REPO=$T/repo CLAUDE_HOME=$T/ch BSTACK_FAKE_LAUNCH=$T/fake-launch
mkdir -p "$T/bh" "$T/ch" "$T/repo/skills/envoy" "$T/repo/hooks" "$T/inputs"
cat > "$BSTACK_FAKE_LAUNCH" <<EOF
#!/usr/bin/env bash
echo "\$*" >> $T/launch.log
[ "\$1" = launch ] && echo "pane-\$2"
exit 0
EOF
chmod +x "$BSTACK_FAKE_LAUNCH"
R=$T/repo
echo "v1" > "$R/skills/envoy/SKILL.md"; echo '{}' > "$R/hooks/hooks.json"; echo "readme" > "$R/README.md"
git -C "$R" init -q -b main && git -C "$R" config core.hooksPath /dev/null && git -C "$R" add -A && git -C "$R" commit -qm base && git -C "$R" tag live-1
echo live-1 > "$T/bh/CURRENT"
git -C "$R" checkout -q -b cand && echo "v2" > "$R/skills/envoy/SKILL.md" && git -C "$R" commit -qam cand
git -C "$R" checkout -q -b wide main && echo "x" >> "$R/README.md" && echo "v3" > "$R/skills/envoy/SKILL.md" && git -C "$R" commit -qam wide
git -C "$R" checkout -q main
echo "ticket text" > "$T/inputs/ticket.md"
echo "/bstack:envoy BILLY-1" > "$T/prompt.txt"

out=$("$B" ab on envoy --branch cand 2>&1); rc=$?
check "on with no metrics exits 2 with BSTACK_NO_METRICS" "[ $rc = 2 ] && echo \"\$out\" | grep -q BSTACK_NO_METRICS"
out=$("$B" ab on envoy --branch wide --metric "judged:better?:higher" 2>&1)
check "a change outside the skill gives BSTACK_WIDE_CHANGE" "echo \"\$out\" | grep -q BSTACK_WIDE_CHANGE"
out=$("$B" ab on envoy --branch main --metric "judged:better?:higher" 2>&1)
check "no change gives BSTACK_NO_CHANGE" "echo \"\$out\" | grep -q BSTACK_NO_CHANGE"
out=$("$B" ab on envoy --branch cand --name t1 --metric "judged:Which plan holds up?:higher" --metric "judged:Which made more mistakes?:lower" --min-pairs 2 2>&1); rc=$?
E=$T/bh/experiments/t1
check "on builds A and B and records the manifest" "[ $rc = 0 ] && grep -q v1 $E/A/skills/envoy/SKILL.md && grep -q v2 $E/B/skills/envoy/SKILL.md && jq -e '.manifest.changed_files == [\"skills/envoy/SKILL.md\"]' $E/experiment.json >/dev/null"
check "plugin copies drop hooks.json and are read-only" "[ ! -e $E/A/hooks/hooks.json ] && [ ! -w $E/B/skills/envoy/SKILL.md ]"
out=$("$B" ab on envoy --branch cand --name t2 --metric "judged:q:higher" 2>&1)
check "a second test on the same skill gives BSTACK_TEST_ACTIVE" "echo \"\$out\" | grep -q BSTACK_TEST_ACTIVE"

out=$("$B" ab pair t1 --prompt-file "$T/prompt.txt" --copy "$T/inputs=context" --archive "$R@main:README.md=repo" 2>&1); rc=$?
P=$E/pairs/1
check "pair launches X then Y beside it" "[ $rc = 0 ] && grep -q 'launch X' $T/launch.log && grep -q 'launch Y' $T/launch.log && jq -e '.panes == {\"X\":\"pane-X\",\"Y\":\"pane-Y\"}' $P/pair.json >/dev/null"
check "pair output never prints the key" "! echo \"\$out\" | grep -qE 'X=?[AB]|Y=?[AB]'"
check "working copies hold the inputs and a baseline commit" "[ -f $T/bh/shadow/work-X/context/ticket.md ] && [ -f $T/bh/shadow/work-Y/repo/README.md ] && git -C $T/bh/shadow/work-X log --oneline | grep -q baseline"
check "the launch command carries the shadow flags" "grep 'launch X' $T/launch.log | grep -q -- '--allowedTools Edit,Write' && grep 'launch X' $T/launch.log | grep -q -- 'work-X/.bstack-plugin'"
check "the plugin copy sits read-only inside the working copy and out of git" "[ ! -w $T/bh/shadow/work-X/.bstack-plugin/skills/envoy/SKILL.md ] && [ -z \"\$(git -C $T/bh/shadow/work-X status --porcelain)\" ]"
out=$("$B" ab pair t1 --prompt-file "$T/prompt.txt" 2>&1)
check "a second pair while one runs gives BSTACK_LOCK_HELD" "echo \"\$out\" | grep -q BSTACK_LOCK_HELD && [ ! -d $E/pairs/2 ]"

write_transcript() {
  local tp=$1 text=$2
  mkdir -p "$(dirname "$tp")"
  printf '%s\n' "{\"type\":\"assistant\",\"timestamp\":\"2026-11-26T10:00:00Z\",\"message\":{\"id\":\"m1\",\"stop_reason\":\"tool_use\",\"content\":[{\"type\":\"tool_use\",\"name\":\"Read\",\"input\":{}}]}}" \
    "{\"type\":\"user\",\"message\":{\"content\":[{\"type\":\"tool_result\",\"is_error\":true,\"content\":\"denied\"}]}}" \
    "{\"type\":\"assistant\",\"timestamp\":\"2026-11-26T10:02:00Z\",\"message\":{\"id\":\"m2\",\"stop_reason\":\"end_turn\",\"content\":[{\"type\":\"text\",\"text\":\"$text\"}]}}" > "$tp"
  touch -t 202601010000 "$tp"
}
out=$("$B" ab collect t1 1 2>&1)
check "collect before both sides finish gives BSTACK_NOT_DONE" "echo \"\$out\" | grep -q BSTACK_NOT_DONE"
for L in X Y; do write_transcript "$(jq -r ".sessions.$L.transcript" $P/pair.json)" "final answer $L"; done
echo "new file" > "$T/bh/shadow/work-X/plan.md"
out=$("$B" ab status t1 1 2>&1)
check "status reads done, tool calls and errors from transcripts" "echo \"\$out\" | grep -q 'X done (1 tools, 1 errors); Y done'"
out=$("$B" ab collect t1 1 2>&1); rc=$?
check "collect writes answers, diffs and stats" "[ $rc = 0 ] && grep -q 'final answer X' $P/X/answer.md && grep -q plan.md $P/X/diff-stat.txt && [ ! -s $P/Y/diff.patch ] && jq -e '.api_calls == 2 and .tool_errors == 1' $P/X/stats.json >/dev/null"
check "collect closes both panes and frees the shadow lock" "grep -q 'close pane-X' $T/launch.log && grep -q 'close pane-Y' $T/launch.log && [ ! -d $T/bh/shadow/lock ]"

cat > $P/compare.json <<'J'
{"summary":{"X":"x made plan.md","Y":"y made nothing"},"metrics":[{"n":1,"same":"both read the ticket","differ":[{"aspect":"plan file","x":"wrote plan.md","y":"none","evidence":"X/diff.patch:1"}],"doc_conflicts":[{"side":"Y","claim":"skipped the doc","doc":"context/ticket.md:1"}]},{"n":2,"same":"nothing notable","differ":[],"doc_conflicts":[]}],"where_to_look":[{"ref":"X/diff.patch:1","why":"only file"}]}
J
"$B" ab card t1 1 >/dev/null 2>&1
check "card renders runs, files, differ rows and the skill edit as tables" "grep -q '| tool errors | 1 | 1 |' $P/CARD.md && grep -q '| \`plan.md\` | +1 −0 | — |' $P/CARD.md && grep -q '| 1 | plan file | wrote plan.md | none |' $P/CARD.md && grep -q '^+v2' $P/CARD.md"
out=$("$B" ab score t1 1 3=X 2>&1); rc=$?
check "a bad metric number exits 2 with BSTACK_BAD_SCORE" "[ $rc = 2 ] && echo \"\$out\" | grep -q BSTACK_BAD_SCORE"
"$B" ab score t1 1 1=X 2=X --minutes 4 >/dev/null 2>&1
out=$("$B" ab review t1 2>&1)
check "review before --final shows counts and no wins" "echo \"\$out\" | grep -q 'metric 1: 1 scored, 0 ties' && ! echo \"\$out\" | grep -qi 'won'"
out=$("$B" ab review t1 --final 2>&1); rc=$?
xs=$(jq -r '.key.X' $P/pair.json)
if [ "$xs" = B ]; then m1="B won 1, lost 0"; m2="B won 0, lost 1"; else m1="B won 0, lost 1"; m2="B won 1, lost 0"; fi
check "final maps X/Y through the key and flips lower-is-better" "[ $rc = 0 ] && echo \"\$out\" | grep -q '$m1' && echo \"\$out\" | grep -q '$m2'"
check "final with too few non-tie pairs is inconclusive" "echo \"\$out\" | grep -q 'inconclusive (too few non-tie pairs)'"
check "summary.json has no question text" "[ -f $R/experiments/t1/summary.json ] && ! grep -q 'plan holds up' $R/experiments/t1/summary.json"
"$B" ab review t1 --final --call revert >/dev/null 2>&1
check "rerunning final records the call without a second CHANGELOG line" "[ \$(grep -c '^- ab t1 (' $R/CHANGELOG.md) = 1 ] && grep -q 'call: revert' $R/CHANGELOG.md"
out=$("$B" ab score t1 1 1=Y 2>&1)
check "scores after the verdict give BSTACK_FROZEN" "echo \"\$out\" | grep -q BSTACK_FROZEN"

sign=$(python3 -c "
import importlib.machinery, importlib.util
import sys; sys.dont_write_bytecode = True; l = importlib.machinery.SourceFileLoader('b', '$B'); s = importlib.util.spec_from_loader('b', l); m = importlib.util.module_from_spec(s); l.exec_module(m)
print(m.verdict(7, 2, 8, 0.10)[0], m.verdict(8, 3, 8, 0.10)[0], m.verdict(2, 7, 8, 0.10)[0], m.verdict(0, 0, 8, 0.10)[0], round(m.binom_tail(7, 9), 4))
")
check "sign test: 7 of 9 keeps, 8 of 11 doesn't, 2 of 9 rejects, all ties inconclusive" "[ '$sign' = 'keep inconclusive reject inconclusive 0.0898' ]"

check "ruff passes on bin/" "ruff check --quiet $SRC/bin/bstack $SRC/bin/bstack-watch"
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
