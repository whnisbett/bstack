---
name: closeout-session
description: "Close out a Paradev/Superset session workspace so it can be deleted: find files living only in the session folder or referenced elsewhere by its path, move them to durable homes, rewrite references, report safe-to-delete or what blocks it. Fires on 'close out this session', 'can I delete this session', 'archive this session'. NOT /context-save (resume later)."
---

# Closeout a session workspace

Goal: after this runs, deleting the session folder loses nothing. Never delete the session yourself; billy deletes it.

## 1. Scan (deterministic)

```bash
python3 -I ${CLAUDE_SKILL_DIR}/scripts/scan.py <session-root>
```

`<session-root>` is the workspace to close (usually the cwd under `~/.paradev/sessions/<slug>`). The JSON reports, read-only:
- every session file with its hash, and `orphan: true` when no byte-identical copy exists under a durable root (~/.chief-of-staff, ~/.gstack/projects, ~/Projects/documentation, ~/Projects/billy-cookbook, ~/Projects/experiments, ~/.dotfiles),
- `references_to_session_path`: durable files that mention the session path and would dangle after deletion,
- `git`: dirty files, and local commits a deletion would destroy when the repo has no remote.

## 2. Sort the orphans (judgment)

For each orphan, decide: move, or junk. Junk needs nothing: generated scaffolding (CLAUDE.md routing blocks, lockfiles), review scratch, anything reproducible. For the rest, pick the durable home by what the file is, with the destination named before copying:

| Orphan is | Home |
|---|---|
| A design doc, review record or test plan for a project | `~/.gstack/projects/<slug>/` (cross-session discovery reads it there) |
| Chief-of-staff material (plans, drafts, review notes, TODOs) | the matching `~/.chief-of-staff/` subfolder, or append to the owning note |
| System knowledge worth keeping | `~/Projects/documentation` (via the area index), or the repo's `agent_docs/` when project-specific |
| A reusable script or template | `~/Projects/billy-cookbook/` |
| An experiment (code + notes + runs) | `~/Projects/experiments/<name>/` |
| Real code (unpushed commits, dirty files in `git`) | a real repo or a pushed branch; flag it, never guess |

Copy with `cp`, then re-run the scan or `cmp` to confirm the copy before calling the original covered.

## 3. Rewrite references

For each file in `references_to_session_path`, point the reference at the surviving copy (or delete the line when the referenced thing was junk). Exceptions:
- Tracker tickets (Superset/Linear/Jira) mentioning the session path: list them for billy with the exact replacement text; ticket writes need his approval.
- References inside the session folder itself: ignore, they die with it.

## 4. Report

End with one of:
- **Safe to delete** `<session-root>`: every orphan moved or junked (say which), every durable reference rewritten, no unpushed real code.
- **Blocked**: the list of what still only exists here, each with its proposed home or the question billy must answer.

Safety: this skill copies and rewrites references only; it never deletes files, never pushes, and nothing leaves the machine. Uncertain whether something matters: keep it and ask, one line per item.
