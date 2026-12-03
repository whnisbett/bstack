# bstack

billy's Claude Code harness as one plugin repo, installed from tags of main. Editing a checkout changes nothing in running sessions. A new session picks up a change only after `install.sh` installs a new tag. The design is in `docs/designs/bstack.md`, and the release 1 probe results are in `docs/probes-release-1.md`.

## Layout

- `skills/`, `agents/`, `hooks/` and `models.json` are a renamed copy of pstack (Lauren Tan's skill pack, via the michael-denyer/pstack-claude port). Start engineering work with `/bstack:bstack-mode`, which picks one of 22 playbooks in `skills/bstack-mode/playbooks/`. `/bstack:bstack-help` answers "which skill fits" questions. `hooks/hooks.json` runs the SessionStart routing hook. Source, licences and the rename table are in `third_party/pstack/`. `script/rename-upstream` reapplies the renames after copying a newer port.
- `legacy/` holds the harness from before the switch (old skills, the slop gate, the plain output style, prose-guard, skill-lint). Nothing there loads. `legacy/MAP.md` maps each old skill to its nearest bstack skill. `/bstack:revive <old-skill> <gap>` brings one back in pstack's format.
- `home/CLAUDE.md` and `home/settings.json` are copied to `~/.claude/` by install.sh, because a plugin can't carry them.

## Use

- Try a branch: `claude --plugin-dir <checkout>`. That session loads the checkout in place of the installed plugin.
- Install: `./install.sh --dry-run`, then `./install.sh` from the main checkout with a clean tree. It tags HEAD `live-YYYYMMDD-<sha7>`, copies the tag to the read-only `~/.bstack/live/<tag>`, points `~/.bstack/live/current` at it, writes the home files, and commits a CHANGELOG.md entry.
- Roll back: `./install.sh --rollback` restores the newest backup. `./install.sh <tag>` installs an older tag.
- The live tag is in `~/.bstack/CURRENT`.
- If you change `~/.claude/settings.json` by hand (or a tool like gstack does), the next install stops with BSTACK_HOME_DRIFT. Copy the change into `home/` first, or pass `--force-home` to drop it.

## A/B tests of a skill edit

`bin/bstack ab` runs the pairs. Its driving skill, `harness-ab-test`, is in `legacy/` until it is revived. An agent acts as the orchestrator. It starts each pair, which opens two shadow sessions (X and Y) in a Paradev tab. It watches them with `bstack ab status`, collects them, and has a neutral reviewer write `COMPARE.md`. Then billy picks X, Y or tie per metric. `bstack ab review --final` maps the picks to A and B and runs an exact sign test per metric. The candidate branch must start from the live tag. Shadows run in `~/.bstack/shadow/work-X` and `work-Y`, one pair at a time. Run `bstack ab doctor` after a Claude Code upgrade. `bin/bstack-watch` is a terminal view of headless `stream-json` runs.

## see-me and recitation

`bstack see-me` (and its skill, `/bstack:see-me`) files a harness feedback note locally in `~/.bstack/see-me/<id>/`. A note is one of three kinds: `fix`, `keep` or `idea`. It holds billy's words, the skill it is about, a trace and the raw transcript. Nothing is posted anywhere. `bstack see-me list` shows the open notes. A bstack main commit that mentions `see-me-<id>` fixes one, and `bstack see-me close <id> --rejected "<reason>"` closes one without a fix.

`/bstack:recitation` goes over the open notes, every session since the last recitation and bstack history with billy, then opens one PR per agreed theme. `bstack recitation gather` collects the inputs. Design: `docs/designs/see-me-recitation.md`.

## majordomo

`/bstack:majordomo` keeps billy's list on his Paradev task board, as tasks labelled `majordomo`. Each run scans the sources in `~/.bstack/majordomo/sources.md` (kept out of this repo; template in `skills/majordomo/sources.example.md`), files new asks as tasks, and closes tasks it finds evidence for. `skills/majordomo/scripts/board.py show` prints what's left without an agent. For each PR review and each investigation, `skills/majordomo/scripts/agent.py` starts a bot in a Paradev workspace linked to the task. A review bot leaves a pending GitHub review, and an investigation bot writes a lab-notebook entry. Each one pops a desktop notification and DMs billy when it's done. A task links to Jira only when billy chooses. keats, which it replaces, stays in `legacy/`.

## lab-notebook

`/bstack:lab-notebook` keeps billy's investigations and experiments in `~/Projects/experiments`, one `YYYY-MM-DD-slug/` folder each, with a NOTES.md whose header and sections `skills/lab-notebook/scripts/nb check` enforces. `nb find` searches it and `nb index` rewrites its INDEX.md. The investigation playbook opens an entry before it digs.

## Tests

`tests/install_test.sh` (install.sh), `tests/ab_test.sh` (bin/bstack ab, plus ruff), `tests/watch_test.sh` (bin/bstack-watch), `tests/see_me_test.sh` (bin/bstack see-me and recitation), `tests/majordomo_test.sh` (majordomo's board.py and agent.py), `tests/lab_notebook_test.sh` (lab-notebook's nb), `tests/merge_eligible_test.sh` (script/merge-eligible), `tests/check_playbooks_test.sh` (project playbook checker) and `tests/skills_test.sh` (script/check-skills and script/rename-upstream) run against temp folders and fakes.

## First install on a machine

Run `./cutover.sh --dry-run`, then `./cutover.sh`, then install. Cutover adds the `bstack` chezmoi group (the ignore block lives in `~/.dotfiles/.chezmoiignore`) and moves the old `~/.claude/skills/<name>` links to `~/.bstack/cutover-backup/`.
