# Agent loops: decisions from the 2026-11-27 grilling

Input for `/office-hours` and `/autoplan`. Nothing here is built yet.

## Loop 1: unattended goal loop on Augmodo repos

- Scope: Augmodo repos only. Pilot repo is `augmodo/holocron`. Personal whnisbett repos are out of scope.
- Coding agents run on billy's laptop in Paradev local workspaces. CI stays in GitHub Actions.
- Every goal has a metric. billy gives one, or billy and the agent explicitly agree on one before work starts.
- Driver: one Paradev automation per goal (`superset automations create --workspace <id> --continue-session --rrule ...`), every 30-60 min. Each tick does one bounded step: re-measure, pick a change, open or fix a PR, wait on CI.
- State lives in `GOAL.md` in the workspace (metric, baseline, history, budget, stop rule), so a dead session loses nothing. A new bstack skill holds the per-tick procedure.
- keats and envoy are not dependencies. Integrate them later if the loop works.
- Jira: one OBS ticket per goal, filed at handoff with `jira-ticket`. Every PR for the goal uses that key. One comment per merged PR with the metric change.
- CI fixes: the agent may change source code, add tests and fix lint. A PR that edits or deletes an existing test, `.github/**`, lint config or the benchmark script waits for billy. A flaky job may be re-run at most 2 times. Later idea: an outside LLM judge that clears CI edits that only repair broken CI.
- Limits per goal: deadline (default 24h), at most 2 open PRs, at most 10 PRs total, stop after 3 PRs in a row with no metric gain. Token estimate logged, not enforced.
- Reporting: one running Paradev page per goal, drawn with show-and-tell (in progress in worktree `develop-new-skill-skill-0ac6cd49`). Slack DMs from a new personal Slack app (bot token, `chat:write`, DMs billy only, posted by a `bstack notify` script from the laptop) for blockers and periodic updates. Augie is not used: it is a team bot that never DMs (`~/Projects/documentation/ops/augie_bot.md`).
- Branching (amended 2026-11-27): each goal gets `goal/<slug>` cut from main. Experiments branch off the goal branch, and agents merge winning experiments into it. Nothing merges to main until the end, when billy reviews the final metrics and approves one PR from the goal branch to main.
- Agents can merge into the goal branch without approval, because the org ruleset "Protect Main Branch" only covers `~DEFAULT_BRANCH`, `refs/heads/main` and `refs/heads/prod`. Claude Approvals is no longer needed.
- After each experiment merges, the agent re-measures the goal branch, because two wins can cancel out or conflict. The goal branch pulls in main regularly to keep the final PR mergeable.
- The goal page lists every merged experiment with its metric change, so billy can review the final PR one experiment at a time.
- Never name a goal branch `dev`: holocron `ci.yml` deploys to Cloud Run from `dev`. CI check and test run on a push to any branch, but the `pull_request` trigger only covers `main` and `dev`.
- Needs a CLAUDE.md rule 2 exception so agents may push `goal/*` branches and branches off them in Augmodo repos. Today the non-main push exception covers bstack only.
- Research (2026-11-27) on agent merges to main: no team lets agents merge on CI plus AI review alone, which fits billy approving the final PR.

### Facts found while grilling
- `superset automations trigger-options --group github` returns no repositories, so GitHub is not connected to Paradev. Schedule triggers work without it.
- holocron: 9 of the last 10 merged PRs show no approval despite the 1-review rule, so they were likely merged with admin override.
- All 4 checked repos have `allow_auto_merge: false`.

## Loop 2: skills from mid-work

- One command takes billy's sentence. If it names an existing skill (bstack, billy-cookbook or gstack), it is feedback and becomes an edit PR. Otherwise it is a new skill. A feedback edit also files a `/bstack:gripe`. `/gripe` itself stays a pure log.
- Capture returns in under 30s: a seed file with the sentence, transcript path, commands, files and repo. A background agent in its own worktree drafts with `/write-skill` and opens a PR. Its questions queue on the PR.
- Homes: skills that name an Augmodo system go to `augmodo/billy-cookbook/claude-skills`. Everything else goes to bstack. Feedback on a gstack skill makes a bstack skill of the same name that replaces it. The `~/.dotfiles/dot_agents/skills` copies retire.
- Every skill PR waits for billy's merge. A/B tests (`/bstack:harness-ab-test`) run only when billy asks.
- The asking session reads the draft SKILL.md from the worktree and uses it right away, and feedback from that run goes onto the same PR. Merging runs `install.sh` automatically.

## Open before building
- The wording of the CLAUDE.md rule 2 exception for `goal/*` pushes in Augmodo repos.
- Can billy create a Slack app in the Augmodo workspace, or does it need a workspace admin?
- How a gstack override in bstack wins over the gstack copy of the same name (TODOS.md "Plan how gstack skills move into bstack"; a `~/.claude/skills` skill beats a plugin skill, probe R1-3).
- How "install on merge" runs, given install.sh needs a clean main checkout and is the hard gate in `docs/designs/ci-gate.md`.
