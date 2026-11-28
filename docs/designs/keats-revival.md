# keats revival: notes

Investigation only. keats stays in `legacy/skills/keats/` until these notes settle into a design. Started 2026-11-28.

## billy's direction (2026-11-28)

1. Linear is being phased out. Jira and Slack are the main tools.
2. Writing every item into the Paradev tracker often feels like an extra step. Its value is a tracker for billy's agents only, not for other people.
3. envoy has not earned its place. The real need is to spawn Paradev workspaces running bstack for long tasks or tasks that need a plan. billy is not ready to let keats write those prompts and launch them unreviewed. He launches bstack engineering sessions himself until keats proves itself.
4. Rename keats to something that says what it does.
5. keats sits above bstack-mode. It orchestrates the whole day, not only engineering. Useful bstack skills should plug into it.
6. keats owns Jira ticket management. bstack-mode sessions may update tickets too, but billy routes ticket requests mainly through keats.
7. If revived, it uses bstack's skill style and abstractions: a router plus playbooks, links to bstack skills, no restated rules.
8. Decouple from gstack.
9. The tests and the A/B tooling may be junk. Check them before they come back.
10. Move rules out of prose into deterministic checks.

## What exists today

- `legacy/skills/keats/`: `SKILL.md` (110 lines) as a router, plus `references/{morning,checkin,dispatch,eod,unblock,intake}.md` (10-24 lines each) and `scripts/{take_stock,tickets}.py`.
- About 60 of the 110 lines are formatting rules: the D-question format, the day map, report cards and the hold screen.
- `~/.chief-of-staff/spec.md` is the gstack `/office-hours` design doc. The skill says the spec wins wherever the two differ.
- `~/.chief-of-staff/test/` is a manual fixture day. `reset.sh` creates 6 `cos-test` tracker tasks, then billy walks the flow by hand. Nothing in it asserts anything automatically.
- gstack links appear only in envoy (`/office-hours`, `/spec`, `/autoplan`) and in the spec. keats links to the legacy `/tradeoffs` from `unblock.md`.
- The latest real run was 2026-11-24. Unfolded lessons from 11-24: re-read the thread right before drafting, ask writes that bypass a system of record as their own question, and resolve a pasted id before acting on it.

## Investigation notes

- Core value to keep: intake from Slack (and Jira) plus the end-of-day audit stop dropped requests. The plan file records the day. Unblock handles avoided work.
- Paradev tracker: envoy polling and `paradev-todo` parking were its main uses. With envoy gone, try Jira for anything others see, the plan file for today, and Paradev tasks only for private parks.
- envoy replacement: keats drafts a kickoff prompt for a bstack-mode workspace (goal, Jira key, links, acceptance). billy reviews and launches it. Graduation could be measured, for example after N drafts billy launched unedited, keats may run `superset ws create` itself.
- Candidate bstack hooks: `ketchup` (check-in catch-up), `what-did-i-get-done` (wrap summary), `gripe` (replaces `review/*-skill-notes.md`), `reflect` (replaces the custom meta review), `unslop` (drafts), `paradev-todo` (parks), cookbook `jira-ticket` (filing), and the prove-it-works and never-block-on-the-human principles.
- Candidate deterministic checks:
  - A renderer script for the day map and hold screen.
  - A plan-file validator: `Phase:` line, table columns, and evidence on every done row.
  - A label and ticket invariant check run at check-in and wrap.
  - A settings `deny` on Slack send tools instead of the "never send Slack" prose.
- Open: the name, whether Jira writes need approval, and whether `spec.md` is retired.

## Decisions and follow-ups (2026-11-28, round 2)

- **Process: billy reviews every design decision before it is committed.** Check in often. Notes in this file are fine. Skill files, renames and PRs wait for his review.
- **Home: bstack, with no Augmodo content in it.** Slack ids, Jira projects, connectors and work-specific steps live outside the repo. Options are below.
- **The Paradev tracker gets its own session.** billy wants a private place for interim work, even when it concerns a shared task. What reaches Jira is curated. This is tied to how agents document work in general.
- **The name is open.** Simple names (`day`, `chief-of-staff`) were rejected. Taken names to avoid: `steward` (Claude Code built-in), `standup` (superset), `recall`, `ketchup`.

### Ways to keep Augmodo out of the bstack skill

- **A. Config file.** `~/.<name>/config.toml` holds ids, the Jira project and the tracker CLI. This is simple, but config can't express a different procedure.
- **B. Source scripts.** The skill defines two interfaces: intake sources (`<source> --since DATE` printing JSON request records) and a ticket backend. The Augmodo Slack and Jira scripts live in billy-cookbook, and config lists them. The skill never names Slack or Jira.
- **C. Extension playbooks.** Reuse bstack-mode's project-playbook mechanism (`extends:` plus `**After** "..."` anchors, checked by `check-playbooks.mjs`). Augmodo steps live as extension playbooks in billy-cookbook, symlinked into `~/.agents/playbooks/`. This needs the mechanism widened past bstack-mode's bundled playbooks.
- **Decided (2026-11-28): B for data, C for procedure.** Config shrinks to the list of source scripts.

### Agenda (agreed order)

1. Phase model: keep plan, triage, exec and wrap with D-questions and the hold screen, or slim the day down.
2. Approvals: which Jira and Slack writes majordomo makes alone.
3. envoy replacement: the kickoff draft for a bstack workspace, and when majordomo may launch one itself.
4. State: `~/.bstack/majordomo/`, the plan-file format, the validator.
5. Tests: which `~/.chief-of-staff/test/` fixtures become recorded test data.
6. Last: Paradev tasks, agent documentation in general, and Jira. This covers what stays private, what gets curated onto Jira, and where interim work lives. It may run in its own session.

### Topic 1: phase model (in progress)

Leaning B: entry points, no phase machine. billy's core requirements (2026-11-28):

1. Pull every message and request from the sources at the start.
2. Find work left open from before that wasn't finished.
3. Lay out all the options and help plan the day.
4. During exec, return to majordomo at any time and see what is left on today's list. This is the keats exec/hold screen in a better format.

Proposal under review:
- `/majordomo` with no argument prints the board. It is read-only, asks nothing, and is rendered by `scripts/render` from the plan file.
- `checkin` is the board plus a refresh.
- The morning close-out handles rollover, so wrap may become optional.

### Interrogate findings (2026-11-28, one Opus adversary, each rerun)

1. **Extensions to majordomo playbooks fail `check-playbooks.mjs` in every repo.** The checker resolves bases only in `skills/bstack-mode/playbooks/` and always scans `~/.agents/playbooks/`. One majordomo extension there breaks the pre-apply check in every bstack-mode session. bstack-mode would also open a majordomo extension whose `when:` fits. Option C needs its own folder or a scoping field, plus a checker that resolves majordomo bases.
2. **No script on this machine can reach Slack or Jira.** There is no CLI, and Paradev plugins offer Slack (not connected) but no Jira. Both work today only as claude.ai connectors inside a session. Option B's `<source> --since` contract has to allow sources the agent runs itself, or credentials get set up.
3. **The board's RUNNING WITHOUT YOU section has no data source.** Of 25 Paradev workspaces, 3 have a `taskId` and 2 carry a Jira-like key in their name or branch. Agent state is coarse and stale. Subagents can't be seen from a script. A launch step must record the workspace-to-ticket link, or a naming convention must be agreed.
4. **Carry-over work lives in the deferred Paradev tracker.** There are 46 open tasks, 8 of them waited-on-by someone. Without a tracker source or a move into Jira, morning misses the oldest promises. This forces the tracker question (agenda 6) to be answered before cutover.
5. **Wrap's meta review is tied to gstack.** It writes above `/autoplan`'s `<!-- autoplan-baseline` marker in `spec.md` (`eod.md:10`). Retiring the spec removes the tie.

### Premise critique (2026-11-28, one Opus critic, from the keats track record 11-09..11-24)

Verdict: build about a fifth of the design.

- **Earned its keep:** the Slack scan plus the audit (including billy's own messages) caught unrecorded requests on most days. No existing tool auto-detects asks. Slack To-dos, Sunsama and Akiflow all need manual flagging.
- **Did not work:** `unblock` was never run as a command (checked by grep). BILLY-54 rolled for 6 days and moved only when billy worked it in a dedicated agent session. Several "avoided" items are 5-minute chores. Proposed cure: a forced choice in the morning for anything rolled 3+ times: do it first with an agent, cut it to a first step, or drop it.
- **Caused most corrections:** the phase machine and formatting (day map, D-numbers, hold screen, report cards). Wrap has a heading in only 5 of 10 plan files.
- **Root of the "extra step":** three stores (plan file, Paradev tracker, Jira) plus labels used as a database. Stale `cos:today` labels remain, and label writes caused 4 separate bugs. Of 46 open tasks, 24 are an old backlog.
- **The board needs no agent:** a script printing today's table is enough. `superset:standup` already covers agent status.
- **Prior art to reuse:** the Anthropic `morning` skill's Slack method (thread replies and reactions mark an ask handled), `jira-ticket`, `superset:standup`, and `superset:automate` for an unattended scan.
- **Smallest version:**
  - `/majordomo`: Slack scan, Jira JQL, yesterday's unfinished rows, one proposed list, the forced choice on rolled items, then write `~/.bstack/majordomo/YYYY-MM-DD.md` and offer Jira tickets. Running it again rescans since the last stamp, which replaces the eod audit.
  - `majordomo board`: a script that prints the table.
- **Cut:** phases, D-questions, the day map, the hold screen, report cards, routing buckets, envoy, the `cos:`/`route:`/`rolled:` labels, take_stock, voice.md, the meta review, weekly anchors, the `unblock` command, the validator and kickoff drafting.
- **Before cutover:** sort the 46 open Paradev tasks once.

### Name

- **Decided (2026-11-28): `majordomo`.** Usage: `/majordomo morning|checkin|wrap|unblock`. Considered: adjutant, switchboard, watch-officer, dispatcher, quartermaster.

## Built (2026-11-28, uncommitted, awaiting billy's review)

billy picked the smallest version after the day mock (`majordomo-day-mock.html`). keats stays in `legacy/` to revert to.
- `skills/majordomo/SKILL.md`: 7 steps, the same for every run.
- `skills/majordomo/scripts/day.py`: `start` (carry plus scan window), `stamp`, `board`.
- `skills/majordomo/sources.example.md`: the source template. billy's copy is `~/.bstack/majordomo/sources.md` (Slack id, JQL, jira-ticket), outside the repo.
- `tests/majordomo_test.sh`: 12 checks.
- Not yet decided: the shell alias for `board`, the one-time sort of the 46 Paradev tasks, and the first real run.
