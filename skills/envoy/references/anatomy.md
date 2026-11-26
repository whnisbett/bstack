# Task anatomy (the contract between keats and envoy)

Pinned 2026-11-13; design + external review: ~/.chief-of-staff/review/2026-11-13-task-anatomy-brief.md.

## Status line
First line of the ticket description: `Status: <triaged | specifying | awaiting-spec-approval | planning | awaiting-plan-approval | executing | blocked | review | done>`. Envoy updates it at every transition. Missing status → infer from the deepest missing required artifact, write it back.

## Sections (ticket description, in this order)
| Section | Holds | Writer |
|---|---|---|
| Goal | why + done-when, one paragraph; a budget line (time/token cap) when subagent research is expected | keats at triage |
| Acceptance | testable criteria + the command or check that verifies each | keats, sharpened by envoy at spawn |
| Context | links, prior art, permalinks, related tickets, requester, review-by date | keats at triage |
| Out of scope | don't-touch list | keats at triage |
| Open questions | what keats/billy couldn't answer; envoy's mid-run questions append here | both |
| Spec | precise what, constraints, interfaces (heavy tier only) | envoy |
| Plan | steps, risks, checkpoints | envoy |
| Progress log | dated notes, appended only | envoy |
| Report | final, template below | envoy |

Long Spec/Plan (>~30 lines) live as files (repo docs, or ~/.chief-of-staff/research/), ticket carries the link + a 3-line summary.

## Tiers
- quick: Goal required. No gates.
- standard: Goal + Plan. One gate: plan approval.
- heavy: Goal + Spec + Plan. Two gates: spec approval, then plan approval.
Envoy may upgrade the tier with one logged line. Downgrades and bounces only for missing Goal/Context.

## Approval stamps
In the Progress log, written when billy approves: `2026-11-13 Spec v2 (rev <date or hash>) approved by billy`. An edit to a stamped section voids the stamp, log the void and re-seek. Timeout-approve (4h, reversible work only, `hold` disables) logs as `timeout-approved` with the window.

## Spec lite template (research/doc tasks)
```
## Spec
Sharpened goal: <one sentence, tighter than the Goal>
Sources: <where answers live>
Done when: <observable end state>
Out of scope: <explicitly not this>
```

## Report template
```
## Report (<date>)
Status: <done-pending-verification | blocked | partial>
What changed: <2-5 bullets, impact not mechanism>
Evidence: <links: PR, file, permalink, query + number>
Open items: <what remains, each with why>
Next action: <one line> — owner: <billy | keats | name>
```

## Progress note format
`<date HH:MM> <note>` — milestones, decisions (with the default taken when unblocked by assumption), stops. Link artifacts, never paste their contents.
