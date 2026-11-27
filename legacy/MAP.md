# Legacy map

Each piece of the pre-pstack harness, its nearest bstack piece today, and what the old piece did that the nearest one doesn't. `/bstack:bstack-help` reads this when billy names an old skill. `/bstack:revive` updates a row when it brings a piece back. Nothing in `legacy/` loads.

| Old piece | Nearest bstack piece | What only the old piece did | Revived |
|---|---|---|---|
| `skills/grill-me` | `in-your-own-words`, `sharpen`, `reframe` | Interviews billy one question at a time, each with a recommended answer, walking a plan's decision tree until shared understanding. The bstack skills restate or rewrite a prompt and don't interrogate. | no |
| `skills/tradeoffs` | Prototype playbook, `principle-exhaust-the-design-space`, `arena` | Writes a 2-3 option brief for one decision checked against code and tickets, for billy to pick. The bstack pieces settle a fork by building prototypes. | no |
| `skills/diagnose` | Bug fix, Perf issue, Runtime forensics, Trace forensics playbooks, `principle-fix-root-causes`, `tdd` | An explicit minimise step and a closing "what would have prevented this" question. Links to `grill-with-docs/DOMAIN-AWARENESS.md` and `/improve-codebase-architecture`, which don't exist. | no |
| `skills/harness-ab-test` (+ `bin/bstack ab`, still installed) | Eval playbook | Shadow pairs on billy's real tasks, his X/Y picks per pair, and a sign test across pairs. The Eval playbook runs one blinded bakeoff with an AI judge. | no |
| `skills/gripe` (+ `bin/bstack gripe`) | `reflect`, `correct` | Logs a misfire locally with a trace of the session and the raw transcript, for later review. `reflect` proposes skill edits from the current transcript. | `skills/gripe/` (2026-11-27): the whole skill, with its trigger widened from misfires to gaps ("bstack has no step for X") and the sentence written from the conversation when none is given. |
| `skills/harness-audit` | `correct` | Measures the harness: CLAUDE.md size, description lengths, 60-day invocation counts, hook wiring, then proposes cuts. Its counter only sees Skill tool calls, so playbooks and principles read by path count as unused. | no |
| `skills/keats` | none (`ketchup`, `recall` cover catch-up only) | billy's day orchestrator: Slack intake, Paradev take-stock, routing, ticket writes, envoy dispatch, end-of-day rollover. | no |
| `skills/envoy` | Autonomous run playbook, `worker.md` | Works one Paradev tracker ticket under the task-anatomy contract: interview at spawn, tiered gates, progress notes on the ticket. | no |
| `skills/closeout-session` | Worktree cleanup playbook, Pause safely playbook | Moves files that live only in a Paradev session folder to durable homes and rewrites references, so the folder can be deleted. Worktree cleanup prunes by merge state and disk use. | no |
| `skills/vault-research` | none (`why`, `how`, `teach` cover code) | Researches a topic with billy, argues it through, writes one note into the Obsidian vault. | no |
| `skills/bstack` (router) | `bstack-help` | Answers "what tag is live", install, rollback and try-a-branch questions for this repo. | no |
| `skills/show-and-tell` | `ketchup`, `show-me-your-work` | Draws a local HTML page of the session (goal, done/now/next, diagrams, decisions, warnings), optionally every N turns. `ketchup` replies in chat about changes since billy's last message. | no |
| `skills/design-riff` | `principle-exhaust-the-design-space`, Prototype playbook, `arena` | Builds 4 different real HTML variants of a page, UI or diagram in parallel, opens them on a local comparison board (`scripts/board.py`), lets billy pick or mix, narrows over rounds, then applies the winner. The bstack pieces compare prototypes without a board for billy. | no |
| `hooks/slop_gate/` | `deslop`, `no-comments` + `comment-sicko` agent | Checks Claude's own edits on every turn against 27 rules (dead code, broad fallbacks, comment noise, lint gaming). The bstack skills run as passes when a playbook calls them. | no |
| `hooks/chezmoi-drift.sh`, `hooks/todo-seed.sh` | none | SessionStart: warns on chezmoi drift, seeds TODOs from `~/Projects/documentation/TODO.md`. | no |
| `output-styles/plain.md`, `script/prose-guard` | `unslop`, `technical-writing`, bstack-mode's reply rules | billy's reply format (done/you sections, ⚠ rule, length budgets) and banned word list, checked in CI. | no |
| `script/skill-lint` | none | Fails a SKILL.md whose description lacks a trigger phrase or a "NOT for" clause. | no |
