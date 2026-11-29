#!/usr/bin/env bash
# Fixture tests for bin/bstack see-me and recitation: fake transcripts, temp BSTACK_HOME and a temp bstack repo.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=$SRC/bin/bstack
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
export BSTACK_HOME=$T/bh CLAUDE_HOME=$T/ch BSTACK_REPO=$T/bstack
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
mkdir -p "$T/bh" "$T/ch/projects/p/s1abcdefg/subagents" "$T/repo" "$T/bstack"
echo live-9 >"$T/bh/CURRENT"
git -C "$T/repo" init -q && git -C "$T/repo" commit -q --allow-empty -m base
git -C "$T/bstack" init -q -b main && git -C "$T/bstack" config core.hooksPath /dev/null && git -C "$T/bstack" commit -q --allow-empty -m base
echo '{"x":1}' >"$T/ch/projects/p/s1abcdefg/subagents/agent-1.jsonl"
TR=$T/ch/projects/p/s1abcdefg.jsonl
{
  echo "{\"type\":\"user\",\"cwd\":\"$T/repo\",\"timestamp\":\"2026-11-26T10:00:00Z\",\"message\":{\"content\":\"EARLY-PROMPT\"}}"
  echo '{"type":"user","timestamp":"2026-11-26T10:01:00Z","message":{"content":"<command-name>/bstack:envoy</command-name><command-args>BILLY-42 SECRET-ARGS</command-args>"}}'
  for i in 1 2 3; do echo "{\"type\":\"assistant\",\"message\":{\"model\":\"m-1\",\"content\":[{\"type\":\"tool_use\",\"id\":\"e$i\",\"name\":\"Edit\",\"input\":{\"file_path\":\"$T/repo/src/a$i.py\",\"new_string\":\"SECRET-CODE\"}}]}}"; done
  echo '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"e3","content":"SECRET-RESULT"}]}}'
  echo '{"type":"user","message":{"content":"<system-reminder>SECRET-REMINDER</system-reminder>"}}'
  echo '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"s1","name":"mcp__claude_ai_Slack__slack_send_message","input":{"text":"SECRET-SLACK"}}]}}'
  echo '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"s1","is_error":true,"content":"denied"}]}}'
  echo '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"b1","name":"Bash","input":{"command":"git -C /x push origin main"}}]}}'
  echo '{"type":"assistant","timestamp":"2026-11-26T10:09:00Z","message":{"content":[{"type":"text","text":"SECRET-REPLY"}]}}'
  echo '{"type":"user","message":{"content":"<command-name>/compact</command-name><command-args></command-args>"}}'
  echo '{"type":"user","timestamp":"2026-11-26T10:10:00Z","message":{"content":"<command-name>/bstack:see-me</command-name><command-args>you opened the PR without tests</command-args>"}}'
} >"$TR"

out=$("$B" see-me new "envoy opened the PR without running tests" --kind fix --transcript "$TR" 2>&1)
rc=$?
G=$(echo "$out" | head -1)
S=$G/summary.md
ID=$(basename "$G")
check "new files a note folder and prints its summary" "[ $rc = 0 ] && [ -f $S ] && echo \"\$out\" | grep -q 'envoy opened the PR'"
check "the note id carries the session prefix" "echo $ID | grep -qE '^[0-9]{8}-[0-9]{6}-s1abcdef$'"
check "raw transcript and subagents are copied into the note" "[ -f $G/raw/s1abcdefg.jsonl ] && [ -f $G/raw/subagents/agent-1.jsonl ] && [ ! -e $G/raw.tmp ]"
check "the index gets one line" "[ \$(wc -l < $T/bh/see-me/index.jsonl) = 1 ] && grep -q '\"id\": \"$ID\"' $T/bh/see-me/index.jsonl"
check "the subject is the skill before the see-me call, built-in commands skipped" "grep -q '| subject | bstack:envoy (typed) |' $S && grep -q '\"subject\": \"bstack:envoy\"' $G/meta.json"
check "the trace starts at the subject and leaves out the see-me call" "grep -q '| 1 | typed /bstack:envoy |' $S && ! grep -q 'see-me |' $S"
check "said holds billy's see-me args verbatim" "grep -q '\"said\": \"you opened the PR without tests\"' $G/meta.json && grep -q '> you opened the PR without tests' $S"
check "kind and filing line are stored" "grep -q '\"kind\": \"fix\"' $G/meta.json && grep -q '\"at_line\": 13' $G/meta.json"
check "repeats collapse by folder" "grep -q '| 2 | Edit ×3 | \`$T/repo/src/\` |' $S"
check "external writes show system and action, errors flagged" "grep -q 'external: claude_ai_Slack: slack_send_message | error' $S && grep -q 'external: git push' $S"
check "no tool output, agent text or subject args in the summary" "! grep -q SECRET $S"

out=$("$B" see-me new "keep the claim-first bullets" --kind keep --skill bstack:unslop --said "do it like this" --transcript "$TR" 2>&1)
K=$(basename "$(echo "$out" | head -1)")
check "--skill and --said override the transcript" "grep -q '\"subject\": \"bstack:unslop\"' $T/bh/see-me/$K/meta.json && grep -q '\"said\": \"do it like this\"' $T/bh/see-me/$K/meta.json"

out=$("$B" see-me list 2>&1)
check "list shows open notes with kind" "echo \"\$out\" | grep -q \"$ID  fix   open\""
check "list --session filters by session" "! \"$B\" see-me list --session other | grep -q $ID && \"$B\" see-me list --session s1abcdefg | grep -q $ID"
"$B" see-me close "$K" --rejected "already in unslop" >/dev/null
check "close --rejected writes the ledger and hides the note" "grep -q 'already in unslop' $T/bh/see-me/ledger.jsonl && ! \"$B\" see-me list | grep -q $K"
check "close refuses an unknown id" "! \"$B\" see-me close nope --rejected x 2>/dev/null"
git -C "$T/bstack" commit -q --allow-empty -m "envoy: run tests before the PR (fixes see-me-$ID)"
out=$("$B" see-me list 2>&1)
check "a main commit mentioning see-me-<id> fixes it" "echo \"\$out\" | grep -q 'no open notes'"
out=$("$B" see-me list --all 2>&1)
check "list --all shows fixed and rejected" "echo \"\$out\" | grep -q \"$ID  fix   fixed in \" && echo \"\$out\" | grep -q 'rejected: already in unslop'"

O=$T/bh/gripes/20261101-000000-oldsess1
mkdir -p "$O/raw"
echo '{"id":"20261101-000000-oldsess1","at":"x","sentence":"old gripe","skill":"bstack:gripe","trigger":"typed","skill_args":"my words","session":"oldsess1"}' >"$O/meta.json"
M=$T/bh/gripes/20261102-000000-oldsess2
mkdir -p "$M"
echo '{"id":"20261102-000000-oldsess2","at":"x","sentence":"model-filed","skill":"bstack:gripe","trigger":"model","skill_args":"AGENT WORDS","session":"oldsess2"}' >"$M/meta.json"
echo '{"id":"20261101-000000-oldsess1"}' >"$T/bh/gripes/index.jsonl"
out=$("$B" see-me list 2>&1)
check "old gripes fold into see-me with the self-skill dropped" "[ ! -e $T/bh/gripes ] && grep -q '\"subject\": null' $T/bh/see-me/20261101-000000-oldsess1/meta.json && grep -q '\"said\": \"my words\"' $T/bh/see-me/20261101-000000-oldsess1/meta.json && echo \"\$out\" | grep -q 'old gripe'"
check "a model-filed gripe keeps no agent words as said" "grep -q '\"said\": null' $T/bh/see-me/20261102-000000-oldsess2/meta.json"

mkdir -p "$T/ch/projects/q"
{
  echo "{\"type\":\"user\",\"cwd\":\"$T/repo\",\"timestamp\":\"2026-11-20T09:00:00Z\",\"message\":{\"content\":\"TOO-OLD\"}}"
  echo '{"type":"assistant","timestamp":"2026-11-27T09:00:00Z","message":{"content":[{"type":"text","text":"I put it in dataops-hub."}]}}'
  echo '{"type":"user","timestamp":"2026-11-27T09:01:00Z","message":{"content":"no, that is the wrong repo"}}'
  echo '{"type":"user","timestamp":"2026-11-27T09:02:00Z","message":{"content":[{"type":"text","text":"[Request interrupted by user]"}]}}'
  echo '{"type":"user","timestamp":"2026-11-27T09:03:00Z","message":{"content":"<system-reminder>HIDDEN</system-reminder>"}}'
  echo '{"type":"user","timestamp":"2026-11-27T09:04:00Z","message":{"content":"wtf do you mean the grouping switch?"}}'
  echo '{"type":"user","timestamp":"2026-11-27T09:05:00Z","message":{"content":"<command-name>/bstack:bro</command-name><command-args></command-args>"}}'
  echo '{"type":"user","isCompactSummary":true,"timestamp":"2026-11-27T09:06:00Z","message":{"content":"COMPACT-SUMMARY billy asked what is a pool?"}}'
} >"$T/ch/projects/q/sess2.jsonl"
mkdir -p "$T/ch/projects/shadow"
echo "{\"type\":\"user\",\"cwd\":\"$T/bh/shadow/work-X\",\"timestamp\":\"2026-11-27T09:00:00Z\",\"message\":{\"content\":\"SHADOW-PROMPT\"}}" >"$T/ch/projects/shadow/sh.jsonl"
echo '{"type":"user","entrypoint":"sdk-cli","timestamp":"2026-11-27T09:00:00Z","message":{"content":"HEADLESS-PROMPT"}}' >"$T/ch/projects/q/headless.jsonl"
out=$("$B" recitation gather --since 2026-11-25T00:00:00Z 2>&1)
R=$(echo "$out" | head -1)
P=$(cat "$R"/prompts/*.md)
check "gather writes notes, prompts, history and window" "[ -f $R/notes.md ] && [ -f $R/history.md ] && [ -f $R/window.json ] && ls $R/prompts/01.md >/dev/null"
check "prompts carry the agent text before them" "echo \"\$P\" | grep -q 'agent: I put it in dataops-hub.' && echo \"\$P\" | grep -q 'billy: no, that is the wrong repo'"
check "interrupts are kept, harness tags and old prompts dropped" "echo \"\$P\" | grep -q 'billy interrupted' && ! echo \"\$P\" | grep -q HIDDEN && ! echo \"\$P\" | grep -q TOO-OLD"
check "shadow and headless sessions are skipped" "! echo \"\$P\" | grep -q SHADOW-PROMPT && ! echo \"\$P\" | grep -q HEADLESS-PROMPT"
check "compact summaries are not prompts" "! echo \"\$P\" | grep -q COMPACT-SUMMARY"
check "gather counts confusion prompts over typed prompts" "echo \"\$out\" | grep -qF 'confusion prompts: 2 of 6 (33.3 per 100)' && grep -q '\"raw_candidates\": 2' $R/window.json"
check "notes.md lists open notes and closed-without-fix ones" "grep -q 'old gripe' $R/notes.md && grep -q 'Closed without a fix' $R/notes.md"
"$B" recitation "done" "$R" >/dev/null
check "done starts the next window at this gather's end" "[ \"\$(cat $T/bh/recitation/last_run)\" = \"\$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))[\"until\"])' $R/window.json)\" ]"
echo "$PASS passed, $FAILS failed"
[ "$FAILS" = 0 ]
