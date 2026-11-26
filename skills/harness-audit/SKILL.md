---
name: harness-audit
description: "Prune the Claude Code harness: run audit_harness.sh (CLAUDE.md size, skill symlink health, description lengths, 60-day invocation counts, hook wiring), then propose cuts — unused skills, over-cap descriptions, rules to delete or convert to hooks. billy approves every removal. Fires on 'harness audit', 'prune the harness', 'maintenance loop'."
---

# harness-audit

The measured failure mode of setups like this one is accumulation, not absence:
skills that never fire (Vercel: never invoked in 56% of eval cases), descriptions
taxing every session, advisory rules that decayed, hooks that silently broke. This
skill is the counterweight. It proposes cuts; it never adds.

## Procedure

1. **Collect.** Run `${CLAUDE_SKILL_DIR}/audit_harness.sh`
   (read-only; `WINDOW_DAYS=N` overrides the 60-day invocation window). Paste nothing
   raw — interpret.
2. **Judge, per finding class:**
   - **Zero-invocation skills** — candidate to retire or merge. Before proposing,
     check the description as a trigger: it should name the phrases, errors and paths
     billy would actually say, plus "NOT for X" exclusions. A good skill that never
     fires may have a bad trigger description; fixing the description is cheaper than
     deleting the skill. Say which fix you propose and why.
   - **Descriptions over 350 chars** — draft the trimmed version inline.
   - **CLAUDE.md** — per-line test: "would removing this line cause mistakes?" Lines
     that state must-happen behavior belong in hooks (via the update-config skill);
     domain knowledge belongs in skills or cookbook. Propose specific deletions and
     conversions, quoting each line.
   - **Broken symlinks, missing SKILL.md, dead hook paths** — list as straight fixes.
   - **Unwired hook scripts** — a file in `~/.claude/hooks/` that no settings entry
     runs is a rule nothing enforces. Propose wiring it or deleting it. Wiring a script
     that already exists is a fix and is allowed here.
   - **Overlapping skills** — two skills whose triggers collide get a merge proposal.
3. **Report.** One "you" list, each item self-contained: the exact line/skill/file,
   the proposed action, and the one-line reason. Nothing is removed without billy's
   yes — these are his tools.
4. **Apply** what he approves. Skills are git-tracked (bstack `skills/`, `~/.dotfiles/dot_agents/skills/` or
   billy-cookbook), so deletions are reversible; say so when proposing.
5. **Close the loop.** Re-date the harness-audit reminder line in
   `~/Projects/documentation/INDEX_ops.md` `## TODO`. If the audit surfaced a
   non-obvious gotcha, append it to `billy-cookbook/gotchas.md` with the date.

## Cautions

- Invocation counts come from transcript JSONL under `~/.claude/projects/` — they
  miss usage on other machines and anything older than the window. A zero is a
  prompt to ask billy, not proof of death.
- Skills invoked rarely but tied to rare events (incident runbooks) earn their keep by existing. Judge by expected value,
  not raw count.
- Do not propose adding anything. Additions have their own paths (rule of two,
  feature-flow); this skill only ever shrinks the harness.
