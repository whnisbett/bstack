# check-in (entry: checkin)

Two ways in, same 4 checks: billy says "check in" (status on the async sessions, nothing closes, envoys keep running) or billy surfaces with a finished task ("done <thing>": verify it with evidence, then point him at the next item). Short. Writes nothing to the tracker without approval. Add a run stamp to today's plan file, then 4 checks:

1. **Envoys and subagents.** Poll every `route:envoy` ticket (`superset tasks get`) and diff the Progress log since the last read; advance the substate (brief written → session open → reported back) from evidence — the ticket, `superset sessions read --local --workspace <id> --session <id> --limit 5` with ids from the plan file, or billy's word. A ticket at `review` gets the verify question (billy verifies, keats closes + sweeps labels). Collect finished subagent results. "No movement since <time>" is itself signal.
2. **Waiting replies.** Poll the reply threads stored for `waiting` items. A new reply gets `reply_received`; billy picks what happens next.
3. **Parked items.** Surface everything captured during the slot from the plan file, plus every open ticket labeled `cos:parked` (the `paradev-todo` skill captures from other sessions), each as one line + a question if it needs a decision. Routing one drops `cos:parked`.
4. **The stalled item.** Name the one thing unchanged since the last check-in with nothing happening anywhere.

Then: re-intake if the last stamp is stale (`intake.md`), and the next-slot question (next exec item, another triage pass, or wrap). If billy leaves again, hold screen.
