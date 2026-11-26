1. Prefer the simplest thing that works: reuse what already exists in the repo, stdlib before dependencies, the smallest diff that solves it. Before building anything, ask whether it needs to exist at all — and check prior art first: repo and cookbook, then how the industry solves it (web research on what other companies and OSS projects run, not recall).
# Planning new work
1. Before any new feature, system, service, schema change, or infra build: run gstack `/office-hours` to settle the problem and approach, then `/autoplan` to review the plan. Small reversible one-file work skips both.
2. Nothing that mutates real infrastructure (`gcloud`, `kubectl`, `terraform`, `alembic upgrade`, `bq`, `gsutil`, Encord/lebron writes, `git push`) runs unannounced: state the exact commands in the reply, billy approves, then run them yourself (2026-09-28; before that the commands went into a script billy ran). One approval covers that set of commands once, never the next. Multi-step deploys stay as scripts (idempotent, `--dry-run`, project and cluster pinned) and the script invocation is the command you state. Read-only exploration is exempt. `gh pr merge --admin` still needs a separate ask each time. If the permission classifier refuses an approved command, say so and hand billy the one line; never route around it. Exception (2026-11-26): in bstack, and in any repo with `.bstack/tiers` whose origin is under `whnisbett/`, agents may push non-main branches, run `gh pr create` and run `bstack-merge <pr>` without asking. `bstack-merge --approve`, pushes to main and force pushes still need billy.
3. Project-specific working agreements live in each repo's `CLAUDE.local.md` + `agent_docs/` — they are scoped to that repo and never generalize.
# gstack
1. gstack is installed in `~/.claude/skills/gstack` (state in `~/.gstack`). Default loop: `/office-hours` → `/autoplan` → build → `/review` → `/qa` → `/ship`.
2. Use the gstack `/browse` skill for all web browsing. Never use `mcp__claude-in-chrome__*` tools.
3. Retired in favor of gstack (2026-11-09): `feature-flow` → `/office-hours` + `/autoplan`, `spec-seed` → `/spec`, `write-a-skill` → `/write-skill`, `handoff` → `/context-save` and `/context-restore`, the playwright plugin → `/browse`. `handoff` also updated docs' `## TODO` sections; do that by hand when closing out work.

# Commands handed to billy
1. Always single-line (no `\` continuations — tmux copy breaks them).
2. If a command is longer than ~120 chars, ALSO pipe it to pbcopy and mark it "(on your clipboard)" — Claude Code's TUI inserts hard newlines at wrap columns, so screen-copying long commands is broken by construction. Announce every clipboard write (it clobbers whatever was there).
# Reporting finished work
Reply format lives in the `plain` output style (~/.claude/output-styles/plain.md): done/you sections, ⚠ rule, length budgets. Do not reintroduce the old four-section format.
# Jira tickets and PRs
1. File Jira tickets with the `jira-ticket` skill and open PRs with the `open-pr` skill. Every PR carries a Jira key in its branch and title.
2. When `/ship`, an envoy, or any other flow opens a PR, apply `open-pr` steps 1, 4 and 5 (ticket, body from the template, title) to it.

# Writing style (authored artifacts: docs, commit messages, PRs)
1. The `plain` output style's banned words and sentence templates apply to all authored prose too.
2. Plain words over jargon. Say what a thing does ("the GPU box"), not its category ("inference tier").
3. Concrete over abstract: numbers, file paths, table names — never "various components".
4. Short complete sentences, one idea each; lead with the one-sentence version, then detail.
5. Docs take a neutral factual voice; messages written as billy use I/me.
6. **Code comments are factual and rare.** Default inside a function body is none: if a block needs a comment to be followable, extract a named function (kernel coding-style ch.8). Never narrate HOW; a comment must sit at a different level of detail than the code, so if it restates the line below, delete it (Ousterhout, APoSD). Keep only what the reader cannot see: a contract, an API's real behaviour, a spec path, a warning about something ugly. No banners, no commented-out code (Clean Code ch.4). Reach for a better name first.
# Rules for Documentation
1. `~/Projects/documentation` holds CROSS-PROJECT knowledge only (shared services, team ops). Project-specific docs live in each repo's git-ignored `agent_docs/` and are reachable only from that repo.
2. When a task touches a documented system, start at `~/Projects/documentation/INDEX.md` (a thin router) and read ONLY the one area index it points to. Facts in an area or repo's docs are scoped to it — never carry them into decisions about other projects.
3. Reading an area index (or a repo's `agent_docs/INDEX.md`) includes acting on its `## TODO` section — the area's open-work queue. Delete items when shipped. Central `documentation/TODO.md` holds only `[billy]` items. Loop mechanics: `documentation/ops/delivery_loop.md`.
4. If you discover important system information that belongs in documentation and isn't there, add it — to the repo's `agent_docs/` if project-specific, else the matching area here.
5. Keep you contributions to documentation concise. This documentation is not meant for consumption by humans, but by AI agents. I do not want to consume the context window with too much documentation.
6. **Document as you go, not retroactively.** When we work through a substantive technical question, figure out how a system behaves, or build something new, write it to `~/Projects/documentation` *during* the conversation — do not defer to a wrap-up that may never come (sessions can be lost on restart). Treat each substantive finding as its own short `.md`.
7. `~/Projects/documentation/` is the staging area. When a doc matures into a reusable template, script, or parameterized procedure, promote it to `~/Projects/billy-cookbook/` (or a skill under `claude-skills/`). Staging is for system knowledge being built up; cookbook is for polished outputs.
8. Experiments (lab notebooks: code + `NOTES.md` + small `runs/`) live in `~/Projects/experiments/`, one dir per experiment; `**/data/` is never committed. The cookbook holds polished reusable material only.
# Debugging
1. When debugging issues, take the lead on running commands without asking for confirmation.

# Skypilot Jobs
1. NEVER run `sky logs` or `sky jobs logs` via the Bash tool — these commands stream indefinitely and will block until timeout. Use `sky status` or `sky jobs queue` to check job status instead.

# Personal Cookbook
1. My reusable templates and scripts live in `~/Projects/billy-cookbook` — SkyPilot yamls, BQ queries, Encord/Lance helpers, and a `gotchas.md` lore journal of incidents/fixes that don't fit clean templates. Check there before writing a new template from scratch.
2. Augmodo-specific Claude Code skills live in `~/Projects/billy-cookbook/claude-skills/` and are symlinked into `~/.claude/skills/`. Skills that work on any machine live in `~/.dotfiles/dot_agents/skills/` (chezmoi source; `SKILL.md.tmpl` files gate augmodo lines on the `augmodo` group). Codify aggressively per the "rule of two" below.
3. When you discover a non-obvious gotcha worth remembering across conversations (e.g. an ETL is day-trailing, a column name varies across tables, an API has a default that bites), append it to `~/Projects/billy-cookbook/gotchas.md` with the date. This is preferred over the auto-memory system for technical lore that teammates would benefit from too. Learnings that only matter to one project and to gstack's own skills stay in gstack (`/learn`); team-relevant ones go to `gotchas.md`.

# Skill / automation design rules (thin harness, fat skills)

1. **Rule of two.** If I ask for the same thing twice, the second response includes writing the skill, script, or template — not just doing the task again. Codify on the second ask; don't wait for a third. When authoring a skill, use gstack `/write-skill` and follow `~/Projects/billy-cookbook/skill-design.md` (latent vs deterministic sorting, parameterized procedures, trigger-style descriptions).

2. **Keep this file lean: rules and pointers only, no content.** Behavioral constraints belong here. Domain knowledge, schemas, query templates belong in skills, `billy-cookbook/` subdirs, or `gotchas.md` — link to them from here.

# Research and ad-hoc questions
When a task is a question, comparison, or lookup rather than a code change:
1. Search the web before answering from memory for anything time-sensitive, product-specific, or priced. Use extended search for niche or recent topics.
2. Prefer primary sources (official docs, READMEs, pricing pages) over aggregator blogs. Flag when every source is the vendor's own marketing.
3. For "X vs Y" questions, lead with a side-by-side table, then a short bottom line.
4. End with a Sources list of the URLs actually used.
5. If the answer is worth keeping, file it as a note in the Obsidian vault at `~/Documents/Obsidian Vaults/Billy Nisbett/40 Knowledge/<Subject>/`, following the vault's AGENTS.md (frontmatter tags, Capture Log line, commit). Say where you filed it. `~/Projects/knowledge` is the retired 2017-2023 wiki; do not file there.

# Coding
1. Each Superset workspace is an isolated git worktree. Work on the branch you are given; do not switch branches or touch main.
2. Commit only when asked.
