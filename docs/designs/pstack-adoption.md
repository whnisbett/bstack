# Adopt pstack wholesale as bstack (plan, 2026-11-27)

billy's call: bstack becomes a renamed copy of the pstack Claude Code port. Old bstack skills are quarantined and not loadable. gstack and the `plain` output style are removed. Old skills come back one at a time, only when pstack falls short. No /autoplan for this change (billy, 2026-11-27).

## Source
- `michael-denyer/pstack-claude` @ 1ab6b82 (MIT; keep `LICENSE`, `LICENSE-thermos`, `LICENSE-cursor-team-kit`). Upstream `cursor/plugins/pstack` @ b7b93c3.
- 68 skills, 4 agents, SessionStart routing hook, `models.json`, `tools/` (upstream.json, forks.json, substitutions.json, sync), bun tests. Drop non-Claude harness folders (grok, opencode, pi, kimi, copilot, muse, minimax, agy).

## Steps (one commit each, one branch)
1. Quarantine to `legacy/` (not loaded): `skills/*` (11 incl. show-and-tell once merged), `output-styles/plain.md`, `hooks/` (slop gate, chezmoi-drift, todo-seed), `script/prose-guard` and its CI step. Keep `bin/bstack`, `install.sh`, `tests/`, `script/setup`, `script/test`, CI.
2. Write `legacy/MAP.md`: each old skill → nearest bstack skill/playbook or "none", plus what it did that bstack lacks.
3. Import the port's plugin tree to the repo root plus `tools/` and tests. Pin 1ab6b82 in `tools/upstream.json`.
4. Rename through `tools/substitutions.json` so syncs reapply it: pstack→bstack, poteto-mode→bstack-mode, poteto-agent→bstack-agent, poteto-help→bstack-help, setup-pstack→setup-bstack, PSTACK_→BSTACK_. Gate: `rg -i 'pstack|poteto'` empty outside LICENSE/NOTICE/upstream tracking. About 1,100 occurrences in 167 files at 1ab6b82.
5. Add "Coming from the old stack" to `bstack-help`: read `legacy/MAP.md` and `legacy/skills/<name>/SKILL.md`, hand over the bstack prompt, name the gap, offer `/bstack:revive`.
6. Write `/bstack:revive <old-skill> <gap>`: read the legacy skill and its bstack counterparts, pick the smallest fit (edit, playbook, principle, standalone skill), write it in pstack anatomy, log it in `tools/forks.json` (kind, why, since), run tests, open a PR for billy to merge.
7. Remove gstack: drop its 4 hooks from `home/settings.json` (destructive-guard, timeline-stop, skill-contract-stop, skill-route), move gstack's ~55 skills out of `~/.claude/skills/` to a backup folder (keep the 13 billy-cookbook skills), rewrite the 6 gstack mentions in `home/CLAUDE.md`, fix cookbook skills that name gstack commands.
8. Remove plain: drop `outputStyle` from `home/settings.json`, drop CLAUDE.md lines that point at it.
9. Test: port's bun tests on the renamed tree, `tests/*.sh`, then `claude --plugin-dir <branch>` on a small task. Run `/bstack:setup-bstack` for the model sheet.
10. Install: `./install.sh --dry-run`, `./install.sh`. Rollback: `./install.sh --rollback`.

7b. Browsing and pages in `home/CLAUDE.md` (billy, 2026-11-27): delete the `/browse` rule and the claude-in-chrome ban, so Claude uses whatever browser tool the session has. Add: never publish Claude artifacts. For a visual page, write a local `.html` file and open it, or publish a Paradev page (`superset pages publish`) when that is more convenient or the session runs on a remote machine.

## Open
- In-flight work that assumed the old harness: `agent-loops-decisions.md` (goal loop, skill loop), show-and-tell worktree.
