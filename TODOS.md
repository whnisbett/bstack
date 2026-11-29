# TODOS

Releases 1 and 2 are built and live. Each item below waits on its trigger in "Depends on / blocked by".

## Turn a see-me note into an eval case (`bstack see-me promote`)
- **What:** `bstack see-me promote <id>` writes an eval case under `evals/<skill>/` from a `fix` note: the skill, its arguments (from `meta.json`), the repo and commit, and one check written from the gripe sentence. Then `bstack ab on` refuses a candidate that fails its skill's cases (the spec's eval gate, step 5 of "Starting a test").
- **Why:** billy wants checks in place instead of making decisions himself. A note that becomes a case means the same misfire can't come back unnoticed.
- **Pros:** Builds each skill's eval suite out of real failures, not invented ones.
- **Cons:** The check is written by hand or by an agent at promote time. A vague check passes everything.
- **Context:** Notes are local folders (`~/.bstack/see-me/<id>/`, renamed from gripes 2026-11-29). `claude plugin eval` runs `evals/**/case.yaml`. envoy has no cases yet.
- **Effort estimate:** human M / CC S
- **Priority:** P2
- **Depends on / blocked by:** the first real note.

## Spend caps for shadow pairs
- **What:** A cost cap per side and a cap on total spend per test, as the spec planned (BSTACK_SPEND_CAP).
- **Why:** Interactive shadows write no cost line, so a runaway pair is only noticed by watching.
- **Pros:** Unattended pairs become safe to run.
- **Cons:** It needs cost from transcript usage, priced per model, or a switch back to headless `-p` runs, which do report cost.
- **Context:** Deferred in the spec's 2026-11-26 amendment. Pair costs so far are small (minutes per side).
- **Effort estimate:** human S / CC S
- **Priority:** P3
- **Depends on / blocked by:** pairs running without billy watching (automatic hooks below).

## Automatic pairs on real invocations (lane C)
- **What:** The `ab-prompt` and `ab-shadow` hooks from the spec start a pair whenever billy runs a skill that is under test.
- **Why:** Pairs started by hand depend on billy and the orchestrator remembering to start them.
- **Pros:** More pairs per month without anyone thinking about it.
- **Cons:** Pairs then start without billy watching, and his session's repo state has to be snapshotted (the dirty-repo rules in the spec).
- **Context:** Gate decision d3b deferred this until starting pairs by hand turns out to limit the sample. envoy-slice has 1 pair.
- **Effort estimate:** human M / CC M
- **Priority:** P3
- **Depends on / blocked by:** envoy-slice stalling for lack of pairs.

## Give keats shadows the conversation before the skill call
- **What:** Pass the live session's earlier turns into a keats shadow run.
- **Why:** keats checkin depends on the day's context, which a shadow doesn't have (design doc Open Question 3).
- **Pros:** Makes keats testable in shadow mode.
- **Cons:** The transcript can hold a whole day of work data, so the prompt gets large and copies more of it into shadow folders.
- **Context:** Deferred by the autoplan CEO review on 2026-11-26 (E4). `/harness-ab-test` now works for envoy.
- **Effort estimate:** human L / CC M
- **Priority:** P3
- **Depends on / blocked by:** billy wanting to A/B test a keats edit.

## Plan how gstack skills move into bstack
- **What:** If billy later decides to replace gstack, decide how a cherry-picked skill replaces the gstack copy without two skills of the same name loading.
- **Why:** The autoplan gate (uc3b) took gstack replacement out of the bstack plan. Both installed at once would mean name clashes. A `~/.claude/skills` skill beats a plugin skill of the same name (probe R1-3).
- **Pros:** Lets the replacement happen one skill at a time.
- **Cons:** gstack updates keep landing in its copies, so cherry-picked skills drift from upstream.
- **Context:** Found by the autoplan CEO review on 2026-11-26.
- **Effort estimate:** human M / CC S
- **Priority:** P3
- **Depends on / blocked by:** billy deciding to replace gstack.

## Test CLAUDE.md, output style and hook changes
- **What:** A way to A/B test changes that act on every turn (CLAUDE.md, plain.md, hooks), not just skills.
- **Why:** These parts run on every turn, so they would give more samples and probably more effect than one skill (autoplan CEO review, Claude voice C4).
- **Pros:** Covers the parts of the harness used most.
- **Cons:** Needs whole-session shadows or replay, which costs much more than a skill shadow.
- **Context:** `/harness-ab-test` covers skills only. Replay of recorded sessions (gate decision d1) is the likely route.
- **Effort estimate:** human L / CC M
- **Priority:** P3
- **Depends on / blocked by:** envoy-slice reaching a verdict, and the replay decision.

## Codex reads stale copies of the moved skills
- **What:** Decide where Codex gets keats, envoy and the other moved skills: keep the `~/.agents/skills` copies in step with bstack, or retire them for Codex.
- **Why:** The cutover copied the 8 personal skills into bstack. Codex still reads `~/.agents/skills`, so the two copies drift apart with every bstack edit.
- **Pros:** One source of truth per skill.
- **Cons:** Codex may need different wording, and bstack is a Claude Code plugin.
- **Context:** Noted at the release 1 install, 2026-11-26.
- **Effort estimate:** human S / CC S
- **Priority:** P3
- **Depends on / blocked by:** billy using one of those skills from Codex.

## Nightly fuzz-and-review run on main
- **What:** A scheduled run on main that fuzzes `bin/bstack` with fresh seeds, runs `tests/sandbox.sh`, and sends bstack's `/interrogate` at the day's merged diff. It writes a short report for keats morning.
- **Why:** Once agents merge in parallel, two PRs that each passed can break together, and fixed-seed fuzz only covers known inputs.
- **Pros:** Catches problems after merge without slowing each PR.
- **Cons:** Tokens every night, and it finds problems after they land.
- **Context:** Deferred by the /autoplan CEO review on 2026-11-26 (design `docs/designs/ci-gate.md`, decision E2). Comes from debate design D3's verifier idea.
- **Effort estimate:** human M / CC S
- **Priority:** P3
- **Depends on / blocked by:** `bstack-merge` running and agents merging more than one PR a day.

## `bstack ci init`: copy the CI setup into another repo
- **What:** A command that copies `.pre-commit-config.yaml`, `script/`, `bin/bstack-merge`, `check.yml`, `.bstack/tiers` and the hook entries into another personal repo (origin under `whnisbett/`), with per-language checks.
- **Why:** billy wants the same hands-off CI in his other repos.
- **Pros:** One setup reused everywhere.
- **Cons:** Copied files drift with no update path, and one repo's 10 PRs don't prove the template.
- **Context:** Deferred at the /autoplan gate on 2026-11-26 (uc3b). Design in `docs/designs/ci-gate.md`.
- **Effort estimate:** human M / CC S
- **Priority:** P3
- **Depends on / blocked by:** a second repo that wants this setup.

## Small test and guard gaps from the PR #2 review

- **What:** `t_prune` in `tests/install_test.sh` checks for at most 4 live folders, so it passes when pruning deletes too much. It should check for exactly 4. `script/prose-guard` misses banned words wrapped in curly quotes.
- **Context:** Found in the PR #2 review on 2026-11-26 and left for later.
- **Effort estimate:** human S / CC S
- **Priority:** P3

## Hook that announces infra writes
- **What:** A PreToolUse hook on Bash that matches `gcloud`, `kubectl`, `terraform`, `alembic upgrade`, `bq`, `gsutil` and `git push` to main, and asks billy before running them.
- **Why:** On 2026-11-29 billy removed the prose rule ("state the exact commands, billy approves") from CLAUDE.md. It caused one-word approvals in every session and didn't reliably stop anything. If the guard is wanted, a hook enforces it.
- **Context:** recitation 2026-11-29, trend 1 and trend 8.
