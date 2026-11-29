# Local changes to files copied from pstack

Renames from `renames.tsv` are not listed. When pulling a newer port, reapply each row by hand.

| Path | What changed | Why | Date |
|---|---|---|---|
| `skills/bstack-help/SKILL.md` | Description names legacy skills. New option and section "Do something my old stack did" reads `legacy/MAP.md` and offers `/bstack:revive`. | billy asks how to do old-stack jobs in bstack. | 2026-11-27 |
| `skills/bstack-help/SKILL.md` | Table row and arena close call for `/design-shotgun`. | billy asked twice for layout options to pick from and nothing routed there (gripe-20261128-165953-bba24705). | 2026-11-29 |
| `skills/reflect/SKILL.md` | Folds in this session's see-me notes; accepted bstack findings become see-me notes for recitation instead of a skill copy under `~/.claude/skills/`. Description points multi-session work to recitation. | The copy beside the plugin may never be invoked, and billy reviews feedback in batches (docs/designs/see-me-recitation.md). | 2026-11-29 |
| `skills/bstack-help/SKILL.md` | Table rows for `/majordomo` and the nine kit skills (deslop, fix-ci, fix-merge-conflicts, get-pr-comments, make-pr-easy-to-review, thermos, thermo-nuclear-review, thermo-nuclear-code-quality-review, what-did-i-get-done). | script/check-skills fails when a skill is missing from bstack-help. | 2026-11-29 |
| `skills/bstack-mode/playbooks/authoring-a-skill.md` | First line reads `### Authoring a skill` (was `### Authoring or modifying a skill`). | It must equal the name in bstack-mode's Playbooks list; script/check-skills enforces that. | 2026-11-29 |
| `skills/bstack-mode/playbooks/multi-phase-plan.md` | First line reads `### Multi-phase plan` (was `### Multi-phase or multi-PR plan`). | It must equal the name in bstack-mode's Playbooks list; script/check-skills enforces that. | 2026-11-29 |
| `skills/bstack-mode/playbooks/worktree-cleanup.md` | First line reads `### Worktree cleanup` (was `### Worktree and simulator cleanup`). | It must equal the name in bstack-mode's Playbooks list; script/check-skills enforces that. | 2026-11-29 |
| `skills/arena/SKILL.md`, `skills/bstack-mode/SKILL.md`, `skills/interrogate/SKILL.md`, `skills/no-comments/SKILL.md`, `skills/setup-bstack/SKILL.md`, `skills/swarm/SKILL.md`, `skills/thermos/SKILL.md`, `skills/setup-bstack/scripts/sheet.awk` | The Models text and the awk comment say role defaults come from `models.json` at the repo root, not from `plugins/bstack/models.json` and `tools/generate.mjs`, which don't exist here. | The old text sent readers to a generator this repo lacks. | 2026-11-29 |
| `skills/unslop/SKILL.md` | Rule 11 says use the name the reader already uses and describe anything new by what it does. Rule 13 allows parentheses. | In 45 real cases billy could not follow a name an agent made up or a code name he had not seen; parentheses are the cheapest place for a short definition. | 2026-11-29 |
| `skills/technical-writing/SKILL.md` | Keeps the real identifier but says what it does the first time it appears. | The old rule forbade describing the thing, which pushed code names into replies. | 2026-11-29 |
| `skills/bstack-mode/SKILL.md` | "Writing the reply" drops the dash and colon rules that repeat unslop, and renders playbook reply items in the user's words, not the playbook's. | Playbook terms reached billy as unexplained names. | 2026-11-29 |
