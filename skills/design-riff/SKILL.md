---
name: design-riff
description: "Riff on a design: build 4 wildly different real HTML variants of a page, UI or diagram in parallel, open them on a comparison board, let billy pick or mix, narrow over rounds, then apply the winner. Use for: /design-riff, riff on this design, give me a few different designs, I don't like how this looks, show me options for this page, try some layouts. NOT for paid AI image mockups (gstack /design-shotgun), a whole design system (/design-consultation), or polishing one chosen design (/design-review)."
---

# /design-riff

billy wants to see options before he commits to a look. The variants are real HTML built from the real content, so the winner can be ported straight into the code. Everything stays local. Don't ask before building a round.

Folder: `~/.bstack/design-riff/<topic>/round-<n>/`, where `<topic>` is a short slug for the thing being designed.

## 1. Write the brief

Write `round-1/BRIEF.md`. Every designer reads it, so it carries everything they need:
- What the thing is for and who reads it, in two or three sentences.
- The real content: a path to a JSON or data file, or the content pasted in. Mockups use real content, never lorem ipsum.
- Hard rules: libraries and pinned URLs the real code uses (for example Mermaid with ELK), light and dark, widths that must work, anything the final code can't do.
- What billy disliked about the current version, in his words.
- Verify step: each designer screenshots its page headlessly, looks at the PNG, and fixes what's broken before reporting:
  `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --window-size=1400,1800 --virtual-time-budget=20000 --screenshot=<png> file://<html>`
- Report format: path, the concept in one sentence, flags, under 80 words.

## 2. Pick 4 concepts

Round 1 needs 4 concepts (3 when there's a current design to keep as an option) that differ in **layout and structure**, not just color or font. A good set mixes metaphors and reading orders. Examples: a horizontal journey or map, a board of columns, a one-screen grid of tiles, horizontally scrolling panels, an editorial column with margin notes, a single big diagram with everything hung off it. Four is the cap because the pick question offers four options.

For diagrams, vary the layout direction, the grouping, what sits at the center, and how much detail each node carries.

## 3. Build in parallel

Spawn one general-purpose agent per concept in a single message, all in the background. Each prompt holds the brief path, the concept in 3-5 sentences of concrete layout, and the output path `round-<n>/<letter>-<name>.html`. Tell each agent to load the frontend-design skill if it's there.

When the riff is on an existing design, save a copy of the current one rendered from the same content as `round-<n>/0-current.html`, and list it first so billy can compare against it. When all of them report, write `round-<n>/variants.json` as `[{"file", "name", "concept"}]` and build the board:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/board.py ~/.bstack/design-riff/<topic>/round-<n> --open
```

The board shows each variant live, with tabs, a grid view (`g`), arrow keys and letter keys. Screenshot each variant yourself before asking. Fix or rebuild a broken one first, because billy shouldn't judge a design by its bugs.

## 4. Ask billy

Use AskUserQuestion with one option per variant (letter, name, concept). When the riff is on an existing design, make one option "keep the current design", because billy may decide the original was better after all. That means 3 new variants per round, not 4. Ask which one is closest, and ask for notes on what to keep from the others ("A's timeline with C's tiles"). He may answer with Other. Read what he actually says.

## 5. Narrow

Round 2 and later build 3 variants that stay close to his pick. They fold in the parts he named from the others and push in different directions on what's still open: density, color, type, and where secondary content sits. Each round gets a new folder and a new BRIEF.md that quotes his feedback. Repeat until he says it's done.

## 6. Apply

Port the winner into the real code (the template, component or page the riff was for). Keep the code's existing contracts, and rerun its tests. Note anything the winner needs that the data doesn't have (a missing field, for example) as its own ⚠ line in the report. The round folders stay as a record.
