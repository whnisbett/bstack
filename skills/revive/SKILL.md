---
name: revive
description: Bring part of billy's old harness (from before the pstack switch) back into bstack when bstack falls short. Takes an old skill or piece from legacy/ and the gap, picks the smallest fit (edit, playbook, principle or skill), writes it in bstack's format and opens a PR. Use for /bstack:revive grill-me "bstack never interrogates the plan", "bring back tradeoffs", "port my old keats skill". NOT for writing a brand-new skill with no legacy source (use bstack-mode's authoring-a-skill playbook) or for asking how to do an old thing in bstack (use bstack-help).
disable-model-invocation: true
---

# Revive

Arguments: `<old-piece> <gap>`. The old piece is a name from [`legacy/MAP.md`](../../legacy/MAP.md), such as `grill-me` or `slop_gate`. The gap is billy's sentence on what bstack failed to do. With no gap, ask for it once.

**You own the fit. Bring back only what closes the gap, in bstack's shape.**

1. Read the old piece's row in `legacy/MAP.md`, every file of the old piece under `legacy/`, and every bstack skill or playbook the row names. Read [`authoring-a-skill`](../bstack-mode/playbooks/authoring-a-skill.md) and [`bstack-mode`](../bstack-mode/SKILL.md).
2. Write down the gap in one sentence: the behavior billy wants that no bstack piece gives today. Drop the parts of the old piece bstack already covers.
3. Pick the smallest fit, in this order, and say why each earlier one doesn't hold:
   1. An edit to an existing bstack skill or playbook (a step, a rule, a trigger in its description).
   2. A new playbook in `skills/bstack-mode/playbooks/`, for a kind of task bstack-mode should route to. Add it to the Playbooks list in `bstack-mode/SKILL.md`.
   3. A new `principle-*` skill with `user-invocable: false`, for a rule many playbooks should apply. Add its one-line entry to the Principles index in `bstack-mode/SKILL.md`.
   4. A standalone skill in `skills/<name>/`, for a job outside engineering work (such as keats or vault-research) or one billy types by name.
4. Write it in bstack's format. A playbook has a bold "You own ..." line, numbered steps that name other skills in bold, and a `**Reply:**` line. A skill has `name` and a `description` with trigger phrases and a NOT-for clause. Link other skills by relative path and don't restate them. Copy scripts or references the piece needs from `legacy/` into the new location. Rewrite or drop anything that points at gstack, the `plain` output style, or another legacy piece that isn't revived.
5. Record it:
   - In `legacy/MAP.md`, set the row's Revived column to the new path and what came back.
   - If you edited a file copied from pstack, add a row to [`third_party/pstack/forks.md`](../../third_party/pstack/forks.md): path, what changed, why, date.
6. Check it. Run `script/check-skills`, `script/rename-upstream` (must exit 0) and `script/test`. When billy's current task can use the revived piece, run it on that task once and say what it did.
7. On a new branch named `revive-<old-piece>`, commit, push and open a PR with `gh pr create`. billy merges it. After the merge, `./install.sh` from the main checkout makes it live in new sessions.

**Reply:** the gap, the fit you picked and why the smaller fits didn't hold, the files changed, check results, the PR link, and the install command.
