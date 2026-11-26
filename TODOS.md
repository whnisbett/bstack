# TODOS

## Give keats shadows the conversation before the skill call
- **What:** Pass the live session's earlier turns into a keats shadow run.
- **Why:** keats checkin depends on the day's context, which a shadow doesn't have (design doc Open Question 3).
- **Pros:** Makes keats testable in shadow mode.
- **Cons:** The transcript can hold a whole day of work data, so the prompt gets large and leaks more into pair folders.
- **Context:** Deferred by the autoplan CEO review on 2026-11-26 (E4). Envoy goes first and doesn't need this.
- **Effort estimate:** human L / CC M
- **Priority:** P3
- **Depends on / blocked by:** /harness-ab-test working for envoy.

## Plan how gstack skills move into bstack
- **What:** If billy later decides to replace gstack, decide how a cherry-picked skill replaces the gstack copy without two skills of the same name loading.
- **Why:** The autoplan gate (uc3b) took gstack replacement out of the bstack plan. Both installed at once would mean name clashes.
- **Pros:** Lets the replacement happen one skill at a time.
- **Cons:** gstack updates keep landing in its copies, so cherry-picked skills drift from upstream.
- **Context:** Found by the autoplan CEO review on 2026-11-26. Out of scope for the first build.
- **Effort estimate:** human M / CC S
- **Priority:** P2
- **Depends on / blocked by:** the plugin install from Next Step 3.

## Test CLAUDE.md, output style and hook changes
- **What:** A way to A/B test changes that act on every turn (CLAUDE.md, plain.md, hooks), not just skills.
- **Why:** These parts run on every turn, so they would give more samples and probably more effect than one skill (autoplan CEO review, Claude voice C4).
- **Pros:** Covers the parts of the harness used most.
- **Cons:** Needs whole-session shadows or replay, which costs much more than a skill shadow.
- **Context:** v1 of /harness-ab-test covers skills only. Replay of recorded sessions (gate decision d1) is the likely route.
- **Effort estimate:** human L / CC M
- **Priority:** P2
- **Depends on / blocked by:** the first envoy test, and the replay decision.

## Shadow runs for repos with uncommitted changes
- **What:** An opt-in `--dirty=stash` mode that copies uncommitted changes into the shadow's worktree with `git stash create`.
- **Why:** Pairs from a dirty repo are skipped today, which loses some of the scarce envoy runs.
- **Pros:** More usable pairs per month.
- **Cons:** The live and shadow starting states can still differ in ignored files.
- **Context:** Raised by the autoplan DX review on 2026-11-26. The default stays "skip".
- **Effort estimate:** human S / CC S
- **Priority:** P3
- **Depends on / blocked by:** the hook and close routine (Next Step 4).

## Live view of shadow pairs
- **What:** The release 2 supervisor assigns X/Y at launch, writes each side's `--output-format stream-json --verbose` to `stream-X.jsonl`/`stream-Y.jsonl`, and the orchestrating agent watches them with Monitor for stalls, errors and finish. `bin/bstack-watch <pair dir>` shows both sides in one terminal; `--blind` shows counts only.
- **Why:** billy wants to watch shadows work. Headless `-p` runs have no screen.
- **Pros:** Stalls show up within minutes instead of at the timeout.
- **Cons:** The full view shows behavior that can give away which side is which. It writes `unblinded` in the pair dir, and review must report that pair as not blind.
- **Context:** Tried on 2026-11-26 in `~/Projects/experiments/bstack-ab-pair-1/run_pair.sh` (headless, stream files) and `~/Projects/experiments/bstack-watch-demo/run_panes.sh` (interactive `claude --session-id <id>` per side in a Paradev tab, X left and Y right). billy prefers the panes: they show the real Claude UI. Pair 2 (`~/Projects/experiments/bstack-ab-pair-2/`) ran this way end to end with `--allowedTools Edit,Write`, the plugin copy read-only under `--add-dir`, and fixed shadow folders. Paradev's agent-state badges stay at `starting` under `--restricted`, because they come from notify hooks in user settings, so done-detection reads the transcript (last assistant message `end_turn` plus 10 s quiet).
- **Effort estimate:** human S / CC S
- **Priority:** P2
- **Depends on / blocked by:** `bin/bstack-shadow-run` (release 2 lane B).
