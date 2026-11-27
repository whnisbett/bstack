# pstack architecture (reference for the bstack migration)

Read 2026-11-27 from `cursor/plugins/pstack` @ b7b93c3 (v0.15.48, MIT) and the Claude port `michael-denyer/pstack-claude` @ 1ab6b82.

## Layers
1. **Entry: one mode skill.** `skills/poteto-mode/SKILL.md` (110 lines) holds the non-negotiable triggers, a one-line index of all principles, the autonomy rules, subagent and model rules, reply style, and the list of 22 playbooks. It matches the task to a playbook and copies that playbook's steps into the todo list.
2. **Playbooks.** `skills/poteto-mode/playbooks/<title>.md`, 8 to 25 lines each. Format: a bold one-line ownership statement ("You own the metric..."), numbered steps that name other skills in **bold**, and a `**Reply:**` line saying what the final message must contain. `opening-a-pr` closes every code playbook. Cross-cutting, unattended, or unmatched work goes to the `figure-it-out` skill, which designs a playbook for it.
3. **Workflow skills.** Things a playbook step calls: swarm, arena, interrogate, architect, show-me-your-work, benchmark-checklist, reflect, correct, and others. Each is a folder with SKILL.md plus `references/` and `scripts/` only when needed (6 of 59 skills have extra files).
4. **Principles.** 24 `principle-*` leaf skills, each one rule with "Apply when..." in its description. The mode file indexes them. An agent reads a leaf in full before applying it, and must name in its reply each principle that changed a decision.
5. **Worker contract.** `skills/poteto-mode/worker.md`. The first line of every spawned agent's kickoff is `Read <path>/worker.md`. It carries the operator rules down: never ask a person a question, the bar in the kickoff is the whole bar, stop only for deploys, deleted data, force-push to shared branches, or outside messages, and a fixed PR title and body format.
6. **Agents.** `agents/poteto-agent.md` (background delegate that reads poteto-mode first) and `agents/comment-sicko.md` (comment reviewer). The port adds two thermo-nuclear review agents.
7. **Model roles.** `/setup-pstack` writes a sheet (`~/.claude/rules/pstack-models.md` in Claude Code), one line per role (`hillclimb`, `bug-fix`, `swarm workers`, `arena runners`, `interrogate reviewers`, ...). Skills pick a role, never a model. The port lists the roles in `plugins/pstack/models.json`.
8. **Scripts.** Deterministic helpers inside the owning skill: `poteto-mode/scripts/watch-pr` (PR watcher for babysit), `worktree-audit.sh`, `show-me-your-work/scripts/log.sh`, the statechart checker.
9. **Docs.** `docs/guide/01-10` (setup through overnight runs and "make it yours") and `docs/harness/claude-code.md`, a Cursor-to-Claude-Code name table that upstream's Claude install reads at runtime.

## Invocation model
- 58 of 59 skills set `disable-model-invocation: true`. Only `setup-pstack` is model-invocable. Users type `/poteto-mode` (or a specific skill). Inside a run, skills are reached by reading `../<name>/SKILL.md` by path, never through the Skill tool.
- One skill uses `paths:` frontmatter (`typescript-best-practices` on `**/*.ts`).
- The Claude port adds a SessionStart hook (`hooks/session-start.sh` → `session-start-context.md`) that tells every session to invoke `pstack:poteto-mode` for multi-file, design, unknown-cause bug, or perf work. `PSTACK_SESSION_HOOK=off` disables it.

## Improvement loop
- `reflect`: transcript → proposed edits to existing skills (Accepted, Rejected, Backlog), waits for approval, never opens a PR.
- `correct`: repeated mistakes → architecture, then types or lint, then test, then docs. Keeps a rule-to-enforcer table.
- `automate-me`: mines transcripts into a personal `<name>-mode` skill and opens a PR. This is pstack's intended way to customize.
- Eval playbook: blinded candidates plus one judge on another model family.

## How the port tracks upstream
- `tools/upstream.json`: upstream remote, pinned SHA, include and exclude paths.
- `tools/forks.json`: every locally changed file with `kind`, `why`, `since`, and `upstream` (proposed or not).
- `tools/sync.mjs`, `tools/generate.mjs --check` in CI, `tools/substitutions.json` for name rewrites. 54 test files, including `check-playbooks` and `validate-skills`.
