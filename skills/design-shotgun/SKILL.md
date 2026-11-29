---
name: design-shotgun
description: "Show 3-4 genuinely different layouts of one output side by side, each rendered with the user's real data in the medium it ships in, so they can pick one or mix. Use for /design-shotgun, 'design shotgun', 'show me a few options', 'different ways to format this', 'mock up variants', 'what could this report/message/table look like'. NOT for building code candidates and merging them (arena), full UI mockups or design systems, or polishing one chosen format."
---

# Design shotgun

1. Say what the output must convey, in one to three lines: who reads it, what they must learn or do. Every variant is judged against this.
2. Pick 3-4 structures that differ in shape: what is grouped, what leads, one table or many, one line per item or two. Spacing, emoji and wording swaps are not variants.
3. Render each one with the user's real rows, 2-6 of them, in the medium it ships in. Terminal output goes in Markdown. Slack goes in mrkdwn inside a code block. Use HTML only when the output is visual, and follow the user's rules for pages. Label the variants A, B, C, D.
4. Under each, give one line on its tradeoff.
5. Recommend one and say why, in one sentence.
6. List defects you spotted in the current version along the way, such as a missing field, a wrong sort or an unclear owner.
7. End with "Pick one, or mix (e.g. A's header with C's rows)." Ask in the reply text.
8. After the pick, apply it to the real artifact (the template, skill, script or bot code), run its tests, and show one real render.
