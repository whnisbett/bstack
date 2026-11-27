---
name: tradeoffs
description: Lay out 2-3 concrete options for ONE design decision, checked against the actual code and tickets, with what each trades off and a recommendation, so the user can pick. Fires on "what are the tradeoffs", "lay out the options", "which should we pick", "A or B", "pros and cons", "weigh these", or an open question on a ticket that needs a design call (e.g. "new v0 or v6 on top of v5"). NOT for a whole new product or feature (/office-hours), reviewing a written plan (/plan-eng-review), or scoring vendors on weighted criteria.
---

# Tradeoffs

One decision in, one brief out. The user decides; you never post the decision anywhere.

## 1. Frame

State the decision in one sentence, then the drivers: what the outcome must protect (data kept, work for other teams, how hard it is to undo). Take drivers from the ticket, thread or docs, quoting who said each. Ask the user only for a driver you can't find, one question at a time. With no user to ask, put it under "Ask others".

## 2. Check the facts

Read the code, ticket comments and docs each option touches, including other repos (find them with `gh search code` and clone read-only into a scratch dir, never into the user's projects). Search the user's own notes and drafts for an earlier answer to the same question. Every claim cites `repo/path:line`, a ticket comment or command output, with each repo's commit named once. A claim or estimate you could not check is marked `[unverified]`.

## 3. Options

Come up with more options than you keep. Drop the ones that the drivers or the existing code rule out. Keep 2-3 that differ in kind. Include "defer" only if waiting doesn't quietly pick an option anyway. For each kept option, say concretely what the data, calls or history look like after it ships.

## 4. Brief

Write it as plain markdown, not a code block. Save it to a file in the scratch dir, and show it in chat.

- **Decision** (number it after the ticket's question, e.g. Q2, otherwise D1, D2 in session order), and an ELI10 of 2-4 plain sentences on what goes wrong if the pick is wrong.
- **Drivers**, each with its source.
- **What the code says**: facts that change how the user framed the question (a path that already exists, a "loss" that doesn't happen, an earlier draft that already answers it). Leave this out if there are none.
- **Recommendation**: the option, and one reason tied to a driver.
- **Options**, one subsection each. Use "Good, because ..." and "Bad, because ..." bullets with citations, then the undo cost for the code and for the data separately.
- **Dropped**: each dropped option and the one reason it was dropped.
- **Net**: one line on what is really being traded.
- **Flips if**: the one fact that would change the recommendation.
- **Ask others**: questions only named people can answer, with who. Say so if a person's role is unknown.

Then wait for the pick. After it, offer a short decision record (decision, options, why) wherever the user names it. Anything addressed to other people goes back to the user as a draft.
