# Upstream

bstack's `skills/`, `agents/`, `hooks/` and `models.json` are a renamed copy of the pstack Claude Code port.

- Port: https://github.com/michael-denyer/pstack-claude @ 1ab6b82cbacb04897094e1a3870357882e1e616d (2026-11-26), path `plugins/pstack/`.
- Import commit in this repo: `e775ccc` (the copy before any local change). script/check-skills diffs the port against it to find unlisted forks.
- Original: https://github.com/cursor/plugins/tree/main/pstack (Lauren Tan), MIT.
- Licences and attribution: `LICENSE`, `LICENSE-thermos`, `LICENSE-cursor-team-kit`, `NOTICE.md`, `NOTICE-skills.md` in this folder. Keep them.
- Not copied: the port's other-harness folders (`grok/`, `omp/`, `opencode/`, `pi/`), its root `hooks.json` and `package.json`, and its `tools/` and `tests/`.
- Renames are applied by `script/rename-upstream` from `third_party/pstack/renames.tsv`. Rerun it after pulling a newer port.
- Local changes to copied files are listed in `third_party/pstack/forks.md`.
