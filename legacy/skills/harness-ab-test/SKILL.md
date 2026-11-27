---
name: harness-ab-test
description: Run an A/B test of a bstack skill edit on real work. The orchestrating agent launches shadow pairs in Paradev panes, collects them, has a neutral reviewer write COMPARE.md, records billy's X/Y/tie picks and computes the verdict. Use for: a/b test a skill, start an ab test on envoy, run a pair, score this pair, harness experiment verdict. NOT for one-off skill edits (try them with claude --plugin-dir) or reviewing code.
---

# /harness-ab-test

You are the orchestrator. `bin/bstack ab` (in `${CLAUDE_PLUGIN_ROOT}/bin/bstack`, or `~/Projects/bstack/bin/bstack`) does all the counting, copying and launching. You do the judgment steps and talk to billy. Never read `pair.json` `key` fields or tell billy which side is A before `review --final`.

## Start a test
1. The skill edit must be committed on a branch of `~/Projects/bstack` cut from the live tag (`cat ~/.bstack/CURRENT`), not from main. Main usually has moved on, and `on` refuses any branch that changes files outside `skills/<skill>/` compared with the live tag. Make the branch in a temporary worktree (`git worktree add -b <branch> <dir> <live tag>`), so you never switch billy's checkout.
2. Metrics come from a reviewer agent that sees only real ticket context, not the edit (so you can't steer them). Ask it for 3-5 one-line X/Y/tie questions about the quality of the work product. billy approves them.
3. `bstack ab on <skill> --branch <ref> --metric "judged:<q>:higher" ...`. Each error starts with a BSTACK_ code and ends with the fix.

## Run a pair
1. Pick a real task with billy. Write the prompt to a file: the slash command (`/bstack:<skill> ...`) plus where the inputs are in the working copy. Shadows have no tracker, Bash, or MCP, so copy the ticket text and docs in.
2. `bstack ab pair <name> --prompt-file <f> --copy <dir>=context --archive <repo>@<rev>:<path>=<dest>`. It opens a Paradev tab, X left and Y right. The first ever run may stop at a folder-trust prompt in a pane. Tell billy to accept it.
3. Watch with Monitor: loop `bstack ab status <name> <pair>` every 5 s and emit a line only when a side's state changes (done, asking, stalled, errors). Say nothing otherwise.
4. Both done: `bstack ab collect <name> <pair>`. That closes the panes and frees the shadow folders.
5. Spawn a fresh reviewer agent with `references/compare.md`, filled in with the pair folder and metric list. It writes `<pair>/COMPARE.md` and `<pair>/compare.json`.
6. `bstack ab card <name> <pair>` turns compare.json, the run stats and the diffs into `<pair>/CARD.md`, which is tables only. Point billy at CARD.md, not at the prose. Ask him for X/Y/tie per metric and his minutes. Do NOT give your own read until he has answered. In pair 2 that anchored him.
7. `bstack ab score <name> <pair> 1=X 2=tie ... --minutes <m>`.
A failed or broken pair (both sides crippled by a setup problem) is `bstack ab drop <name> <pair> --reason "..."`, never scored.

## Finish
`bstack ab review <name>` shows counts only. After billy says stop, or after `min_pairs` non-tie pairs: `bstack ab off <name>`, then `bstack ab review <name> --final`. It reveals the key, runs the exact sign test per metric, writes `experiments/<name>/summary.json` and a CHANGELOG line in `~/Projects/bstack`. Ask billy for keep, revert or undecided and rerun with `--call <c>`. One pair is one vote, so expect "inconclusive" until about 8 non-tie pairs.

## Before a new test
Run `bstack ab doctor` after any Claude Code upgrade. It costs three short calls and checks that writes stay in the working copy, that the plugin copy is readable but not writable, and that `--plugin-dir` loads under `--restricted`.

## Errors
Every code is printed by `bin/bstack` with its fix on the last line: BSTACK_NO_METRICS, BAD_METRIC, TEST_ACTIVE, EXISTS, NO_CHANGE, WIDE_CHANGE, NOT_INSTALLED, NO_EXPERIMENT, NO_PAIR, LOCK_HELD, NO_PARADEV, BAD_INPUT, ARCHIVE_FAILED, TEST_OFF, NOT_RUNNING, NOT_DONE, NOT_COLLECTED, BAD_SCORE, FROZEN, UNSCORED, PAIR_RUNNING, PROBE_<n>_FAILED.
