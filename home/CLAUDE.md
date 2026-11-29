1. Before building anything, ask whether it needs to exist. Check prior art first: the repo, `~/Projects/billy-cookbook`, then how other teams solve it (web research, not recall).

# Where things live
- Cross-project system knowledge: `~/Projects/documentation`. Start at `INDEX.md`, read only the area it points to, and act on that area's `## TODO`. Write findings there as you go, briefly; agents read it, not people.
- Project-specific agent notes: the repo's git-ignored `agent_docs/`. Facts teammates need are committed in the repo.
- Reusable templates and scripts: `~/Projects/billy-cookbook`. Incident lore goes in its `gotchas.md`, dated.
- Skills: one repo's in its `.claude/skills/`; Augmodo-wide in `billy-cookbook/claude-skills/`; any machine in `~/.dotfiles/dot_agents/skills/` (chezmoi).
- Experiments: `~/Projects/experiments/<name>/`. Never commit `data/`.
- Research worth keeping: `~/Documents/Obsidian Vaults/Billy Nisbett/40 Knowledge/<Subject>/`, per the vault's AGENTS.md. Not `~/Projects/knowledge`.

# Working with billy
1. If billy asks for the same thing twice, the second time also write the skill or script (bstack-mode's authoring-a-skill playbook).
2. Commands for billy are single-line. Over ~120 chars, also pipe to pbcopy and say "(on your clipboard)".
3. Visual output is a static local `.html` file. Publish it as a Paradev page or Claude artifact only when asked.
4. Call things by the name billy already uses. Describe anything else (a name you made up, a code name, a name from a ticket or plan) by what it does.
5. Messages drafted as billy use I/me.
6. Code comments are rare: only what the code can't say.
7. File Jira tickets with `jira-ticket` and open PRs with `open-pr`. bstack PRs carry no ticket.
8. In a Paradev worktree, stay on the branch you were given.
9. Never run `sky logs` or `sky jobs logs`; they stream forever. Use `sky status` or `sky jobs queue`.

# bstack models
@~/.claude/bstack-models.md
