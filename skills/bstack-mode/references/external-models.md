# External models

A role runs on a model outside Claude when the user names it in the request ("thermos, use codex", "interrogate with codex and opus"). The named model replaces the role's value for that run only. The override sheet takes Claude models only. This file says how to run each one from a Claude Code session.

## Which roles

An external model takes leaf roles whose work is files and the shell: reviewers, adversaries, judges, arena runners, swarm workers. It does not take a role that dispatches subagents of its own or needs Claude's MCP tools. For such a role, say so and run the role's own value.

## The brief

Give it the brief a Claude subagent in that role would get, written to a file:

- When the role is a defined agent, such as `bstack:thermo-nuclear-review-subagent`, open the brief with `Read <bstack>/agents/<agent>.md in full, and the skill it names, then follow them.`, with `<bstack>` the plugin root. Its tools are its own CLI's.
- When the role is a `bstack-agent`, open with `Read <bstack-mode-dir>/worker.md before anything else.`
- Inline the diff or file contents a Claude subagent would get, or name the files and the command that produces them.
- End with the report the calling skill expects.

## Modes

- **Read-only**, for a role that only reads, such as a thermos reviewer. Run in the repo with a read-only sandbox.
- **Worktree**, for a role that runs code, such as an interrogate adversary or an arena runner. Give it its own worktree as the calling skill would. Clone in the ignored dependencies its tests need, such as `node_modules` or generated clients (`cp -cR` on APFS). Leave the worktree out of any shared checkout.

Run it in the background, read only its report file, and treat the report like any subagent's. Findings still go through the calling skill's verification.

## Models

| Name | Check | Run | Report | Effort | Notes |
|---|---|---|---|---|---|
| `codex` | `codex login status` | Read-only: `codex exec -s read-only -C <dir> -o <report.md> - < <brief.md>`. Worktree: `-s workspace-write` in place of `-s read-only`. | `<report.md>`. The run log is large; skip it. | `codex @high` adds `-c model_reasoning_effort=high`. | `codex:<model>` adds `-m <model>`; plain `codex` uses the Codex config's model. Add `-c sandbox_workspace_write.network_access=true` when the role reaches a local service, such as a database. |

When the check fails or the CLI is missing, say so and run the role's own value.
