# bstack

billy's Claude Code harness as one plugin repo, installed from tags of main. Editing a checkout changes nothing in running sessions. A new session picks up a change only after `install.sh` installs a new tag. The design is in `docs/designs/bstack.md`, and the release 1 probe results are in `docs/probes-release-1.md`.

## Layout

- `skills/` holds the personal skills (keats, envoy, harness-audit, closeout-session, diagnose, grill-me, tradeoffs, vault-research, show-and-tell, design-riff) and the `/bstack` router. They load as `/bstack:<name>`, and `/<name>` also works when no `~/.claude/skills/<name>` exists.
- `hooks/hooks.json` wires `chezmoi-drift.sh` and `todo-seed.sh` on SessionStart.
- `hooks/slop_gate/` is the slop gate: Stop-time checks of Claude's own edits, advisory until a rule's replay labels clear the bar. `hooks.json` wires it on UserPromptSubmit, Pre/PostToolUse (edit tools), Stop and SessionEnd. Rules are in `hooks/slop_gate/RULES.md`, and the operator page is `~/Projects/billy-cookbook/slop-gate.md`.
- `output-styles/plain.md` loads as `bstack:plain`.
- `home/CLAUDE.md` and `home/settings.json` are copied to `~/.claude/` by install.sh, because a plugin can't carry them.

## Use

- Try a branch: `claude --plugin-dir <checkout>`. That session loads the checkout in place of the installed plugin.
- Install: `./install.sh --dry-run`, then `./install.sh` from the main checkout with a clean tree. It tags HEAD `live-YYYYMMDD-<sha7>`, copies the tag to the read-only `~/.bstack/live/<tag>`, points `~/.bstack/live/current` at it, writes the home files, and commits a CHANGELOG.md entry.
- Roll back: `./install.sh --rollback` restores the newest backup. `./install.sh <tag>` installs an older tag.
- The live tag is in `~/.bstack/CURRENT`.
- If you change `~/.claude/settings.json` by hand (or a tool like gstack does), the next install stops with BSTACK_HOME_DRIFT. Copy the change into `home/` first, or pass `--force-home` to drop it.

## A/B tests of a skill edit

The `/bstack:harness-ab-test` skill drives `bin/bstack ab`. An agent acts as the orchestrator. It starts each pair, which opens two shadow sessions (X and Y) in a Paradev tab. It watches them with `bstack ab status`, collects them, and has a neutral reviewer write `COMPARE.md`. Then billy picks X, Y or tie per metric. `bstack ab review --final` maps the picks to A and B and runs an exact sign test per metric. The candidate branch must start from the live tag. Shadows run in `~/.bstack/shadow/work-X` and `work-Y`, one pair at a time. Run `bstack ab doctor` after a Claude Code upgrade. `bin/bstack-watch` is a terminal view of headless `stream-json` runs.

## Gripes

`/bstack:gripe <what went wrong>` files a gripe locally in `~/.bstack/gripes/<id>/`, with a summary of this session's trace and the raw transcript. Nothing is posted anywhere. `bstack gripe list` shows the open ones, and a bstack main commit that mentions `gripe-<id>` closes one.

## Tests

`tests/install_test.sh` (install.sh), `tests/ab_test.sh` (bin/bstack ab, plus ruff) and `tests/watch_test.sh` (bin/bstack-watch) and `tests/gripe_test.sh` (bin/bstack gripe) `tests/show_and_tell_test.sh` (the show-and-tell renderer and Stop hook) and `tests/design_riff_test.sh` (the design-riff board) run against temp folders and fakes. `uv run --with pytest pytest tests/slop_gate` covers the slop gate.

## First install on a machine

Run `./cutover.sh --dry-run`, then `./cutover.sh`, then install. Cutover adds the `bstack` chezmoi group (the ignore block lives in `~/.dotfiles/.chezmoiignore`) and moves the old `~/.claude/skills/<name>` links to `~/.bstack/cutover-backup/`.
