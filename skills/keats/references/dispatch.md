# dispatch: triage and exec phases

Two phases after plan. Update the `Phase:` line, the plan table and the ticket as each item moves. Interrupts in any phase run the interrupt loop (SKILL.md) and return here. No durations or time framing anywhere.

## triage
Set `Phase: triage`, announce it. Internal order is fixed:
1. **Delegations first.** Every `route:envoy` item gets its anatomy brief (sections per `../../envoy/references/anatomy.md` (relative to this file): Status, tier, reversible flag, Goal, Acceptance, Context, Out-of-scope, Open-questions) written to the ticket in ONE batch, then billy gets the spawn lines as one block (`/envoy BILLY-NN`, pbcopy if long). As he opens each session, mark `delegated / session open`. Fire every `route:subagent` item as background subagents at the same time.
2. **Quick wins** while the envoys hum: each `route:keats` item done now and closed with evidence (drafts via voice.md; billy sends, permalink closes it).
3. **Deep items:** each `route:billy` item gets its place confirmed in the exec order (order only, no timings).
End: re-intake (`intake.md` since the last stamp), billy picks the exec order, announce "triage done". If billy leaves (envoy interviews, exec, a meeting), print the hold screen.

New asks mid-triage get filed inline (one approval) and triage carries on.

## exec ×N
Set `Phase: exec — <item>` and log the start in the plan file. One `route:billy` item; billy works it, keats holds. While he's gone, keats advances its own queue in parallel (subagent results in, drafts prepped, briefs readied) — surfacing everything at the check-in, interrupting nothing, writes still batched for approval. Interrupts get captured ("captured: <item> → <where>"), parks surface at the check-in. The slot ends when billy surfaces; then: evidence into the table, run the check-in (`checkin.md`), then the next exec slot or wrap.

## Working rules for items in either phase
- **Research:** primary sources. `research/<date>-<topic>.md` with sources, ending in concrete proposed changes. Link it from the ticket.
- **Drafts for others:** in `drafts/`, voice.md first. billy's [gaps] get filled with 2-3 versions of the open parts. pbcopy on request (announced). After billy says sent, find the permalink by Slack search and close with it.
- **Notion docs:** `creation_mode: draft` (private), billy moves/shares. Fetch before every edit. Look up user ids first. Cite sources next to company-status facts.
- **billy pastes raw notes:** log to the plan file, then route each line (doc content → doc, scope → ticket, actions/questions → billy). Sensitive lines stay out of shared docs.
- **Blocked item:** `unblock.md`.

Item done = evidence in the plan table: a merged PR, a permalink that is itself the outcome, or billy's word. A `route:envoy` item is done only at `reported back` + billy's verification; keats then closes it, sets Done, and sweeps `cos:today`, `route:` and stale labels (the envoy never cleans up after itself).
