# Plan: /show-and-tell, a visual page of what an agent has done

Status: APPROVED to build (2026-11-27, settled in a /grill-me session). Owner: billy.

## Problem

billy runs agents on long loops (`/loop`, envoys). When he pauses one midway, the terminal scrollback does not tell him what the goal is, what got done, where the agent is now or what comes next. Text on a screen is not enough. He wants a page with pictures.

## Decisions

- Name: `/show-and-tell`, in `skills/show-and-tell/`.
- The agent that did the work builds the page from its own context. Steps it lost to context summarization come from `git log` and `git diff` since the session started, and from grepping its own transcript under `~/.claude/projects/<slug>/<session-id>.jsonl`.
- Page sections (a guide, not fixed): what we're working on (goal and context), what's done, where we are now, where we're going (timeline), system diagrams and flow charts, then decisions, assumptions and warnings. Bullets are short and readable by a college student.
- Build: the agent writes only content as JSON. `scripts/render.py` (stdlib) validates it and fills a fixed HTML template. Same look every run, few tokens per refresh, and the script is testable.
- Output: local only, `~/.bstack/show-and-tell/<session-id>.html`. Each run rewrites it and keeps the previous version as `<session-id>.<n>.html`. Nothing is sent to an external service.
- Diagrams: Mermaid with `layout: elk`, `flowchart.curve: step` and subgraphs, about 12 nodes per diagram at most. The default dagre layout drew spaghetti (billy, 2026-11-27). The render script adds the ELK config, so the agent writes only the flowchart body.
- Libraries load from jsdelivr at pinned versions (mermaid 11.4.1, @mermaid-js/layout-elk 0.1.7). Without internet the page shows the Mermaid text. Vendoring was dropped: both files exceed the 500 KB pre-commit cap, and ELK ships only as split ES modules, which Chrome refuses to load from a `file://` page.
- Files per session in `~/.bstack/show-and-tell/`: `<session-id>.html` (the page), `<session-id>.content.json` (the JSON it was built from), `<session-id>.<n>.html` (snapshots), `<session-id>.watch.json` (opt-in for auto refresh).
- Triggers: manual `/show-and-tell` runs `open` on the page once. `/show-and-tell --every N` writes `<session-id>.watch.json`. A Stop hook counts turns only for sessions with that file and asks the agent to refresh the page every Nth turn. Sessions without the file pay nothing. The page reloads itself every 30s, so auto refreshes never steal focus.

## Tests (gate the PR)

- pytest for `render.py`: sample JSON renders, bad JSON fails with a clear message, user text and Mermaid source are escaped, snapshots rotate.
- Hook tests: silent with no opt-in file, fires on exactly every Nth turn when opted in.
- Headless browser opens a sample page and confirms every Mermaid block drew an SVG with no error box.
- One real run on a paused loop, reviewed with billy before merge.
