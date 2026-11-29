1. Prefer the simplest thing that works: reuse what already exists in the repo, stdlib before dependencies, the smallest diff that solves it. Before building anything, ask whether it needs to exist at all — and check prior art first: repo and cookbook, then how the industry solves it (web research on what other companies and OSS projects run, not recall).
# Planning new work
1. Engineering work runs through `/bstack:bstack-mode`, which picks a playbook. New features, systems, schema changes and infra builds get a plan first (the multi-phase plan or figure-it-out route). Small reversible one-file work skips the plan.
2. Project-specific working agreements live in each repo's `CLAUDE.local.md` + `agent_docs/` — they are scoped to that repo and never generalize.
# Pages and browsing
1. Anything visual is a static `.html` file on this machine, opened locally. Publish it as a Paradev page or Claude artifact only when billy asks.
2. Use whatever browser tool the session has (claude-in-chrome, the Paradev browser, WebFetch for plain reads).

# Commands handed to billy
1. Always single-line (no `\` continuations — tmux copy breaks them).
2. If a command is longer than ~120 chars, ALSO pipe it to pbcopy and mark it "(on your clipboard)" — Claude Code's TUI inserts hard newlines at wrap columns, so screen-copying long commands is broken by construction. Announce every clipboard write (it clobbers whatever was there).
# Jira tickets and PRs
1. File Jira tickets with the `jira-ticket` skill and open PRs with the `open-pr` skill.
2. When any flow opens a PR (including bstack-mode's Opening a PR playbook), apply `open-pr` steps 1, 4 and 5 (ticket, body from the template, title) to it. Except in bstack: its PRs carry no Jira ticket.

# Writing style
1. Call things by the name billy already uses. Anything else (a name you made up, a code name like `planogram_job_grouping`, or a name from a ticket, plan or earlier session) gets described by what it does each time it comes up, or defined once in the same sentence.
2. Concrete over abstract: numbers, file paths, table names — never "various components".
3. Short complete sentences, one idea each; lead with the one-sentence version, then detail.
4. Docs take a neutral factual voice; messages written as billy use I/me.
5. **Code comments are factual and rare.** Default inside a function body is none: if a block needs a comment to be followable, extract a named function (kernel coding-style ch.8). Never narrate HOW; a comment must sit at a different level of detail than the code, so if it restates the line below, delete it (Ousterhout, APoSD). Keep only what the reader cannot see: a contract, an API's real behaviour, a spec path, a warning about something ugly. No banners, no commented-out code (Clean Code ch.4). Reach for a better name first.
# Rules for Documentation
1. `~/Projects/documentation` holds CROSS-PROJECT knowledge only (shared services, team ops). Project-specific agent notes live in each repo's git-ignored `agent_docs/` and are reachable only from that repo. Runbooks, skills and facts teammates need are committed in the repo itself (Personal Cookbook rule 2).
2. When a task touches a documented system, start at `~/Projects/documentation/INDEX.md` (a thin router) and read ONLY the one area index it points to. Facts in an area or repo's docs are scoped to it — never carry them into decisions about other projects.
3. Reading an area index (or a repo's `agent_docs/INDEX.md`) includes acting on its `## TODO` section — the area's open-work queue. Delete items when shipped. Central `documentation/TODO.md` holds only `[billy]` items. Loop mechanics: `documentation/ops/delivery_loop.md`.
4. If you discover important system information that belongs in documentation and isn't there, add it — to the repo (committed) if teammates need it, to its `agent_docs/` if it is a project-specific agent note, else the matching area here.
5. Keep you contributions to documentation concise. This documentation is not meant for consumption by humans, but by AI agents. I do not want to consume the context window with too much documentation.
6. **Document as you go, not retroactively.** When we work through a substantive technical question, figure out how a system behaves, or build something new, write it to its home per rule 4 *during* the conversation — do not defer to a wrap-up that may never come (sessions can be lost on restart). Treat each substantive finding as its own short `.md`.
7. `~/Projects/documentation/` is the staging area. When a doc matures into a reusable template, script, or parameterized procedure, promote it to `~/Projects/billy-cookbook/` (or a skill under `claude-skills/`). Staging is for system knowledge being built up; cookbook is for polished outputs.
8. Experiments (lab notebooks: code + `NOTES.md` + small `runs/`) live in `~/Projects/experiments/`, one dir per experiment; `**/data/` is never committed. The cookbook holds polished reusable material only.
# Skypilot Jobs
1. NEVER run `sky logs` or `sky jobs logs` via the Bash tool — these commands stream indefinitely and will block until timeout. Use `sky status` or `sky jobs queue` to check job status instead.

# Personal Cookbook
1. My reusable templates and scripts live in `~/Projects/billy-cookbook` — SkyPilot yamls, BQ queries, Encord/Lance helpers, and a `gotchas.md` lore journal of incidents/fixes that don't fit clean templates. Check there before writing a new template from scratch.
2. Where a skill or runbook lives:
   - Specific to one repo: committed in that repo. Skills in `.claude/skills/<name>/`, deterministic steps as scripts in the repo, facts in its `CLAUDE.md`. Example: labeling-tools-v2's release skill and `scripts/release.ts`.
   - Augmodo-wide conventions no single repo owns (`jira-ticket`, `open-pr`): `~/Projects/billy-cookbook/claude-skills/`, symlinked into `~/.claude/skills/`.
   - Any machine: `~/.dotfiles/dot_agents/skills/` (chezmoi source; `SKILL.md.tmpl` files gate augmodo lines on the `augmodo` group).
   Codify aggressively per the "rule of two" below.
3. When you discover a non-obvious gotcha worth remembering across conversations (e.g. an ETL is day-trailing, a column name varies across tables, an API has a default that bites), append it to `~/Projects/billy-cookbook/gotchas.md` with the date. This is preferred over the auto-memory system for technical lore that teammates would benefit from too.

# Skill / automation design rules (thin harness, fat skills)

1. **Rule of two.** If I ask for the same thing twice, the second response includes writing the skill, script, or template — not just doing the task again. Codify on the second ask; don't wait for a third. When authoring a skill, use bstack-mode's authoring-a-skill playbook.

2. **Keep this file lean: rules and pointers only, no content.** Behavioral constraints belong here. Domain knowledge, schemas, query templates belong in skills, `billy-cookbook/` subdirs, or `gotchas.md` — link to them from here.

# Research and ad-hoc questions
When a task is a question, comparison, or lookup rather than a code change:
1. Search the web before answering from memory for anything time-sensitive, product-specific, or priced. Use extended search for niche or recent topics.
2. Prefer primary sources (official docs, READMEs, pricing pages) over aggregator blogs. Flag when every source is the vendor's own marketing.
3. End with a Sources list of the URLs actually used.
4. If the answer is worth keeping, file it as a note in the Obsidian vault at `~/Documents/Obsidian Vaults/Billy Nisbett/40 Knowledge/<Subject>/`, following the vault's AGENTS.md (frontmatter tags, Capture Log line, commit). Say where you filed it. `~/Projects/knowledge` is the retired 2017-2023 wiki; do not file there.

# Coding
1. Each Superset workspace is an isolated git worktree. Work on the branch you are given; do not switch branches or touch main.

# bstack models
@~/.claude/bstack-models.md
