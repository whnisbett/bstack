---
name: show-and-tell
description: "Draw billy a local HTML page of what this session has done: the goal, a done/now/next timeline, system diagrams and flow charts, decisions, assumptions and warnings. Use for: /show-and-tell, show me what you've done, visualize where you're at, I paused the loop and I'm lost, draw me a picture of this, --every 5 to refresh it during a loop. NOT for data charts or dashboards (dataviz), standalone diagrams (/diagram), or teammate-facing pages (superset:page)."
---

# /show-and-tell

billy paused you and can't tell what's going on from the terminal. Build him a page he can take in at a glance. Everything stays on the laptop, so don't ask before writing it.

Arguments: none for a one-off page. `--every N` also turns on auto refresh every N turns. `--stop` turns it off.

## 1. Gather what happened

Use your own context first. For anything it no longer holds (early steps lost to summarization), check:
- `git log --oneline` and `git diff --stat` since the session started, in each repo you touched.
- Your own transcript: `~/.claude/projects/*/$CLAUDE_CODE_SESSION_ID.jsonl`. Grep it for tool calls (file paths, commands, errors). Don't read it whole.
- The last page's content, if one exists: `~/.bstack/show-and-tell/$CLAUDE_CODE_SESSION_ID.content.json`.

## 2. Write the content JSON

Write it to `~/.bstack/show-and-tell/$CLAUDE_CODE_SESSION_ID.content.json`:

```json
{
  "title": "Short name for the work",
  "goal": "One sentence: what we're trying to get done and why.",
  "context": ["Background a newcomer needs: which repo, which system, what started this."],
  "done": [{"step": "What happened, with its outcome", "status": "done|failed|retried|skipped", "ref": "path, command or PR"}],
  "now": {"doing": "The step in progress right now", "blocked": null},
  "next": ["Planned steps, in order"],
  "diagrams": [{"title": "What this shows", "mermaid": "flowchart LR\n  a[...] --> b[...]"}],
  "decisions": [{"what": "The call you made", "why": "The reason in one clause"}],
  "assumptions": ["Things you took as true without checking"],
  "warnings": ["Anything guessed, worked around, skipped or broken"]
}
```

Only `goal`, `now.doing` and the lists you have content for are needed. `now.blocked` holds a string when you are stuck on billy or on something outside your control.

Writing rules:
- Write for a smart college student who has never seen this repo. Each bullet is one short complete sentence. Name real files, tables and commands. Leave out internal jargon, or explain it once.
- Group `done` into steps billy would care about (5 to 15 of them). One tool call is not a step.
- Put every guess, skip, workaround and failure in `warnings`. A clean page over work that hit a wall misleads him.

Diagram rules:
- Add one when parts connect: a system diagram of the files, services or tables involved, or a flow chart of the process. One to three per page.
- Write only the flowchart body. The renderer adds ELK layout and elbow lines. Use `flowchart LR` for pipelines and `flowchart TB` for hierarchies.
- Keep each diagram to about 12 nodes. Wrap related nodes in a `subgraph`. Draw arrows only for the main flow.
- Mark what changed this session with `classDef changed stroke-width:3px` and `class <ids> changed`.
- Skip `{decision}` diamonds, which draw very large. Put the condition on the arrows: `q[--csv passed?] -- yes --> w`.
- Quote labels that hold punctuation: `a["parse (v2)"]`.

## 3. Render

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py render ~/.bstack/show-and-tell/$CLAUDE_CODE_SESSION_ID.content.json --open
```

It checks the JSON, keeps the old page as `<session>.<n>.html` and writes `<session>.html`. A `SHOW_BAD_CONTENT` error lists every bad field. Fix them and rerun.

For `--every N`, run `python3 ${CLAUDE_SKILL_DIR}/scripts/render.py watch --every N` before the render so the first page already reloads itself. The bstack Stop hook then asks you to refresh the page every Nth turn, and an open tab reloads itself every 30 seconds. On that refresh, skip `--open`. For `--stop`, run `render.py unwatch`.

## 4. Reply

One line: the page path. If you turned on auto refresh, say how often.
