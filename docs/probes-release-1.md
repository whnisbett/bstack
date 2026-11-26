# Release 1 probes (2026-11-26, Claude Code 2.1.332)

Run on a toy plugin. R1-1, R1-2 and R1-4 used an empty `CLAUDE_CONFIG_DIR`. Session checks used the real config at `--scope local` in a scratch project, or `--plugin-dir`.

| probe | result |
|---|---|
| R1-1 | `plugin validate`, `plugin tag --dry-run`, `plugin marketplace add <path>`, `plugin install` all exit 0. `plugin tag` makes `{name}--v{version}` tags, so install.sh tags with plain `git tag` instead. |
| R1-2 | A `directory` marketplace loads skills in place from its source path. `install` also copies to `plugins/cache/<mkt>/<plugin>/<version>/`, but sessions ignore that copy. An edit to the source showed in the next session with no reinstall. The marketplace stores a symlinked path unresolved, and swapping the symlink switched the skill for new sessions with no CLI call. A changed `version` makes `plugin update` write a new cache folder. An unchanged version is a no-op. |
| R1-3 | A `~/.claude/skills/<name>` skill beats a plugin skill of the same name for typed `/<name>` and for model Skill calls. `/<plugin>:<name>` still reaches the plugin. With no clash, `/<name>` resolves to the plugin skill. So the cutover must remove the symlinks, and then `/envoy BILLY-NN` keeps working. |
| R1-4 | `plugins/installed_plugins.json`, `plugins/known_marketplaces.json`, and the keys `extraKnownMarketplaces` and `enabledPlugins` in `~/.claude/settings.json` (written by `marketplace add` and `install`). |
| R1-5 | A plugin-root `CLAUDE.md` is not loaded. Plugin `settings.json` was not tested further. install.sh copies both home files. |
| output style | A plugin output style is named `<plugin>:<name>`, so settings needs `"outputStyle": "bstack:plain"`. A bare `plain` did not select it. |
| --plugin-dir | A `--plugin-dir` copy of an installed plugin (same name) wins for that session under both `/<name>` and `/<plugin>:<name>`. |
| --restricted | `--restricted` ignores user settings, so the installed bstack plugin does not load and `/bstack:<skill>` is an unknown command. Every shadow passes `--plugin-dir`, side A included. A headless run without it still exits `success`, having answered without the skill. |
| shadow writes | With `--permission-mode dontAsk`, tools listed in `--tools` are available but denied until `--allowedTools` names them. `--allowedTools Edit,Write` lets a `--restricted` session write inside its working directory, while the parent folder and `/tmp` are still refused. |
| shadow plugin reads | `--restricted` also confines Read to the working directory, so a skill can't read its own `references/`. Pass the plugin copy with `--add-dir` and `chmod -R a-w` it: reads work and writes fail with EACCES. |
| folder trust | Interactive sessions ask for folder trust per new folder, even under a trusted parent. Trust is stored per path in `~/.claude.json`, which running sessions rewrite, so don't edit it. Run shadows in fixed folders (`~/.bstack/shadow/work-X`, `work-Y`) and accept once. |
| skill paths | In a plugin SKILL.md, `${CLAUDE_SKILL_DIR}` and `${CLAUDE_PLUGIN_ROOT}` are substituted. Reference files under `references/` are read as plain files, so they use paths relative to themselves. |

Design consequence: the marketplace points at `~/.bstack/live/current`, a symlink to the frozen `~/.bstack/live/<tag>`. Install and rollback swap the symlink. Registration runs once.
