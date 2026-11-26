# bstack

billy's Claude Code harness as one plugin repo, installed from tags of main. Editing a checkout changes nothing in running sessions. A new session picks up a change only after `install.sh` installs a new tag. The design is in `docs/designs/bstack.md`, and the release 1 probe results are in `docs/probes-release-1.md`.

## Layout

- `skills/` holds the personal skills (keats, envoy, harness-audit, closeout-session, diagnose, grill-me, tradeoffs, vault-research) and the `/bstack` router. They load as `/bstack:<name>`, and `/<name>` also works when no `~/.claude/skills/<name>` exists.
- `hooks/hooks.json` wires `chezmoi-drift.sh` and `todo-seed.sh` on SessionStart. `comment-guard.sh` and `infra-guard.sh` are carried but not wired, matching the setup before bstack.
- `output-styles/plain.md` loads as `bstack:plain`.
- `home/CLAUDE.md` and `home/settings.json` are copied to `~/.claude/` by install.sh, because a plugin can't carry them.

## Use

- Try a branch: `claude --plugin-dir <checkout>`. That session loads the checkout in place of the installed plugin.
- Install: `./install.sh --dry-run`, then `./install.sh` from the main checkout with a clean tree. It tags HEAD `live-YYYYMMDD-<sha7>`, copies the tag to the read-only `~/.bstack/live/<tag>`, points `~/.bstack/live/current` at it, writes the home files, and commits a CHANGELOG.md entry.
- Roll back: `./install.sh --rollback` restores the newest backup. `./install.sh <tag>` installs an older tag.
- The live tag is in `~/.bstack/CURRENT`.
- If you change `~/.claude/settings.json` by hand (or a tool like gstack does), the next install stops with BSTACK_HOME_DRIFT. Copy the change into `home/` first, or pass `--force-home` to drop it.

## Tests

`tests/install_test.sh` runs install.sh against temp folders and a fake `claude`.

## First install on a machine

Run `./cutover.sh --dry-run`, then `./cutover.sh`, then install. Cutover adds the `bstack` chezmoi group (the ignore block lives in `~/.dotfiles/.chezmoiignore`) and moves the old `~/.claude/skills/<name>` links to `~/.bstack/cutover-backup/`.
