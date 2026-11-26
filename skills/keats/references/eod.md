# wrap (entry: eod)

billy always runs this himself. Nothing posts to Slack. Set `Phase: wrap`. 6 steps, each a formatted question where a decision exists:

1. **verify.** Each item marked done in today's plan needs evidence: a permalink, a merged PR, or billy's words. Without it, the item stays open. `route:envoy` items at `review` get verified here if no check-in caught them; on billy's yes, keats sets Done and sweeps labels.
2. **audit.** Run `intake.md` from the morning stamp to now. List every request with no task, including billy's own promises. Propose them as tasks for tomorrow, all approved at once.
3. **rollover.** Open committed items carry to tomorrow: read labels, write back with `rolled:<n+1>`, one line from billy on why (recorded verbatim). Envoys still out stay `delegated` and appear in tomorrow's plan.
4. **voice.** Append each message billy sent today to `voice.md`, exact text from Slack/Linear search, plus new traits. Keep the most recent 30.
5. **summary.** Into the plan file: verified, carried + reason, audit findings, tasks filed. Label sweep: strip `cos:today` and `route:` from every Done task. Then `osascript -e 'display notification "<counts>" with title "keats: wrap <date>"'`.
6. **meta review** (while the skill is iterating): read today's skill notes, write `review/<date>-meta-review.md` (how the phases ran, what worked, proposed edits labeled A, B, C). Ask billy the decisions one at a time, apply approved edits to the spec body only (above the `<!-- autoplan-baseline` comment). Never change billy's CLAUDE.md without his OK.
