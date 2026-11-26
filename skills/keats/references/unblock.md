# unblock <task>

`<task>` is a slug (BILLY-35) or a 1-based index into today's plan. With no task, list today's open items and ask which one.

First read the ticket, its comments and linked threads, and search billy's notes (`~/.chief-of-staff/`, the repo's `agent_docs/`) for an earlier answer. Then work out where the block is:
- **In billy's head** (a decision, a fuzzy first step): interview him one question at a time, each with a recommendation, until a draft or a next step exists. For a design call with options, use `/tradeoffs`. The output is a draft with the decision points marked. The item becomes `do-now`.
- **Needs outside input** (a requirement, a fact only someone else has): draft a targeted question to that person in billy's voice and save it in `drafts/`. billy sends it. Then set the mode to `waiting` with `waiting-on:<person>`, and store the permalink and the exact sent text in the plan file. Sending the question never closes the task.

When billy can't decide even with the full draft in hand, say so plainly and log it in the skill notes. Prep can't fix that kind of block.
