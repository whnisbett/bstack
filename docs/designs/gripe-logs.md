# Plan: durable raw logs for bstack gripes

Status: DEFERRED (2026-11-26). Owner: billy. See "Outcome" at the end. Revisit when bstack runs on a second machine or cloud agents fix gripes.

## Problem

`bstack gripe` (bin/bstack, `cmd_gripe_new` / `cmd_gripe_post`) files a GitHub issue on the private repo `whnisbett/bstack` when the harness misbehaves. The issue holds a sentence, a context table (session, installed tag, model, skill, repo, HEAD) and an allowlisted trace of tool names and paths. The raw Claude Code transcript and subagent transcripts are copied only to `~/.bstack/gripes/<issue>/raw/` on the laptop that filed it. Claude Code deletes its own transcripts after 30 days.

So a gripe can be diagnosed only on that laptop. billy works on more than one machine and may hand gripes to cloud agents. The first real issue (#1) showed the trace alone is not enough to understand a misfire.

## Constraints

- Personal storage only. bstack is a personal harness, and nothing goes to employer-owned systems (billy, 2026-11-26). This reverses the design doc's "raw context never goes to personal storage" line. Transcripts from work sessions contain work data, and billy accepts that they land in his private personal storage.
- `gh` is authed as `whnisbett`. `bin/bstack` never prompts. The skill asks billy before anything is posted.
- `install.sh` installs a `git archive` of a tag of bstack main, so nothing committed to main may carry logs.
- Sizes: transcripts median 660 KB, p90 6 MB, max 67 MB raw, about 6x smaller gzipped. A few gripes a week.

## Proposal

Upload each gripe's raw context as GitHub release assets on a new private repo `whnisbett/bstack-logs`, one release per gripe (tag `g-<draft id>`). The issue links to the release. Nothing is cloned.

Write order in `gripe post`, keyed by the draft id (`draft-<ts>-<session8>`), because the issue number doesn't exist yet:
1. Gzip each transcript and write SHA256SUMS.
2. Create the release `g-<id>` or reuse it, then upload the assets with `--clobber`. Check the sizes.
3. Look for an existing issue: `meta.json` url, then the release notes, then a search for the hidden marker `<!-- bstack-gripe:<id> -->`.
4. If there is none, `gh issue create` with the marker and the release URL, and write the url to `meta.json` right away.
5. `gh release edit g-<id> --notes <issue url>`, then rename the local draft folder to the issue number.

Slim the issue to: the sentence, the context table, a link to the skill file at the installed tag, and the log release link. Drop the trace table (the raw transcript replaces it).

Cleanup: releases older than 7 days that have no issue url are orphans and may be deleted.

## Alternatives considered

- A separate logs repo that is cloned and committed to. Clones drift between machines, and history only grows.
- An orphan branch in bstack. Every bstack clone fetches the logs. Same drift as above.
- Releases on bstack itself. Gripe tags would sit next to `live-*` tags.
- Personal object storage (S3, R2, GCS). It adds a credential on every machine and costs money.
- Keep it local only (today). Other machines can't read it, and it's lost with the laptop.

## Open concerns

- billy's worry: bstack and the log store getting out of sync (an issue without logs, logs without an issue, double posts, differences across machines).
- GitHub may not secret-scan release assets. A token printed in tool output would be stored as it is.
- A cloud agent needs a token that can read the private logs repo.
- Transcripts from before the 30-day cleanup are the only copy, so a failed upload that goes unnoticed loses the context for good.

---

# /plan-eng-review of this plan (2026-11-26)

Target: `docs/designs/gripe-logs.md` (this file). Reviewer: Claude (plan-eng-review). The original plan is everything above the `---`.

## Binding decisions
- Personal storage only, never employer systems (billy, 2026-11-26, in this session). Work data in transcripts may land in private personal storage (billy chose personal storage after being told).
- Skills should finish work with checks, not route decisions to billy (memory `harness-autonomy-over-asking`).

## Scope Challenge
- Complexity: about 5 files (`bin/bstack`, `tests/gripe_test.sh`, `skills/gripe/SKILL.md`, `docs/designs/bstack.md`, `README.md`) and 1 new external resource (the `whnisbett/bstack-logs` repo). Under the gate, so no structure question.
- Existing: `cmd_gripe_post` (bin/bstack:902-929), `gh` 2.81.0 (`release create --notes`, `release upload --clobber`, `issue list --json/--search`, all checked with `--help`), gitleaks 8.30.1 is installed.
- Search (WebSearch, Aside not installed): assets must be under 2 GiB each, up to 1000 per release, no total cap (docs.github.com about-releases). Users report occasional 403 upload errors. The empty-repo release error and issue-search lag were not confirmed.

Findings:
1. [INFORMATIONAL] (confidence: 8/10) gripe-logs.md "Cleanup: releases older than 7 days that have no issue url ... may be deleted": nothing schedules this. An orphan release does no harm, and `gripe post` retries reuse it.

REALITY: premise-table finding 2 unverified (empty-repo release error, search index lag) gripe-logs.md:22
REALITY: already-done pass gripe code landed in d91f164; nothing newer bin/bstack:902
REALITY: surface-check pass gh release create/upload --clobber, issue list --search/--json exist in gh 2.81.0 bin/bstack:907
REALITY: binding-decisions pass personal-only respected by the plan; BSTACK_GRIPE_ARCHIVE (Augmodo Drive intent) must go bin/bstack:922
REALITY: numbers pass sizes [measured: 207 transcripts, ~/.claude/projects]; gzip 8.7 MB to 1.3 MB [measured: gripe 1] gripe-logs.md:24
REALITY: deferred-asks pass no linked issue gripe-logs.md:1
REALITY: pr-count pass one change set on main, no PR flow in this personal repo gripe-logs.md:1

## Section 1, Architecture
Two shapes. (a) The plan: release assets on a separate repo, no clone, linked from the issue. (b) A git-committed logs repo or orphan branch, rejected for clone drift and history growth. (a) hides more behind less: one `gripe post` call owns all of the state, and no copy of the logs has to be kept in sync.

```
gripe new ──> draft-<ts>-<s8>/ {issue.md, meta.json}
gripe post ─┬─> [scan] gitleaks on transcript copies ── hit ──> stop, nothing posted
            ├─> gzip + SHA256SUMS
            ├─> release g-<id> (create or reuse) ── upload --clobber ── sizes ok?
            ├─> existing issue for <id>?  yes ──> skip create
            ├─> issue create (marker, release link) ──> meta.json url
            └─> release notes <- issue url ──> rename draft-* to <issue>/
```

Findings:
2. [CRITICAL] (confidence: 9/10) bin/bstack:908 `url = gh(["issue", "create", ...` runs before bin/bstack:912-919 copy the raw logs. A crash leaves an issue with no logs, and a retry double-posts. The plan's upload-first order is the fix and is the plan baseline.
3. [CRITICAL] (confidence: 8/10) The plan has no secret check before upload, and GitHub may not scan release assets. A gitleaks run on gripe #1's transcript gave 314 `generic-api-key` hits, all one distinct 31-character value next to `oauth-2025-04-20`, an API beta flag name (0 hits for sk-ant-, ghp_, Bearer, AKIA, private keys). A plain gitleaks gate would block every gripe, so it needs an allowlist.
4. [INFORMATIONAL] (confidence: 6/10) gripe-logs.md step 3 "a search for the hidden marker" uses GitHub search, which may index new issues late (unverified). `gh issue list --label gripe --json number,body` reads the list endpoint directly.
5. [INFORMATIONAL] (confidence: 6/10) A release needs a commit to tag, so the new repo must start non-empty (`gh repo create whnisbett/bstack-logs --private --add-readme`). Factual note, unverified by search, check at build time.
6. [INFORMATIONAL] (confidence: 7/10) gripe-logs.md "Upload each gripe's raw context": the whole session plus subagents. This session is 8.7 MB with hours of unrelated work. A slice from the skill call to the gripe would be smaller and carry less work data, but might drop context the misfire depends on.

## Section 2, Code quality
7. [INFORMATIONAL] (confidence: 9/10) bin/bstack:922-928 `BSTACK_GRIPE_ARCHIVE` was meant for an Augmodo Drive folder, against the binding decision. The logs repo replaces it. Remove it (required by the binding decision, no question).
8. [INFORMATIONAL] (confidence: 7/10) bin/bstack `draft-{stamp}` is per second only. Two machines can collide, and release tags must be unique. The plan's `draft-<ts>-<session8>` fixes it (plan baseline).

## Decision ledger

### R1: secret check before upload
Finding: 3, CRITICAL, 8/10, gripe-logs.md Proposal, Claude
Plan baseline: no check (original proposal)
Runtime evidence: gitleaks 8.30.1 on gripe 1: 314 hits, 1 distinct value, a beta flag; 0 real-credential patterns
Comparison grid:
| choice | current | A | B | C |
|---|---|---|---|---|
| R1 secret check | none | gitleaks with an allowlist file in bstack; any hit stops the post and lists rule and line, no values | gitleaks with allowlist; hits are replaced with REDACTED in the uploaded copy and the post continues | none |
| R2 duplicate check | pending | pending | pending | pending |
| R3 upload scope | pending | pending | pending | pending |
| R4 orphan cleanup | pending | pending | pending | pending |
State: approved
Actual answer: A) Block on a hit (D1, billy, 2026-11-26)
Accepted scope: gitleaks 8.30.1 scan of the gzip inputs before any upload, with an allowlist file in bstack (covers the API beta-flag false positive). Any hit stops `gripe post` before anything reaches GitHub and prints rule ID, file and line only, never the value. Tests for both the hit and no-hit paths.
History: none

### R2: how a retry finds an existing issue
Finding: 4, INFORMATIONAL, 6/10, gripe-logs.md step 3, Claude
Plan baseline: meta.json url, then release notes, then GitHub search for the marker
State: approved
Actual answer: A) List labelled issues (D2, billy, 2026-11-26)
Accepted scope: retry lookup order is meta.json url, then the release notes, then `gh issue list --label gripe --limit 100 --json number,body` matched on `<!-- bstack-gripe:<id> -->`. No GitHub search. A test covers a crash after issue create followed by a retry that posts nothing new.

### R3: what gets uploaded
Finding: 6, INFORMATIONAL, 7/10, gripe-logs.md Proposal, Claude
Plan baseline: whole session transcript plus subagent transcripts
State: approved
Actual answer: A) Whole session (D3, billy, 2026-11-26)
Accepted scope: no change from the plan. Upload the full transcript and every subagent transcript, gzipped, after the D1 scan passes.

### R4: orphan release cleanup
Finding: 1, INFORMATIONAL, 8/10, gripe-logs.md Cleanup, Claude
Plan baseline: delete releases older than 7 days with no issue url
State: pending (moot: plan deferred before D4 was answered)
Actual answer: unanswered
Accepted scope: none

## Outcome

billy stopped the review at D4 and asked whether uploading is worth it at all. It isn't, today:
- bstack runs only on this laptop (gate decision d2a, docs/designs/bstack.md:83). Gripes are filed and fixed here, and `~/.bstack/gripes/<n>/raw/` is already readable here.
- A gripe's raw log matters until its fix ships. Cross-machine access would buy little, and it would cost a new repo, a secret gate, idempotent remote writes, orphan handling, and work data in personal GitHub.

Done instead, first: `gripe post` copied raw context locally before creating the issue, and a retry finds the issue it already created (the order bug from finding 2). The issue states where the raw context lives. `BSTACK_GRIPE_ARCHIVE` is removed (finding 7). Draft ids carry the session prefix (finding 8).

D1 to D3 stay on record above for when this plan is picked up again.

⚠ This laptop has no Time Machine destination (`tmutil destinationinfo`: no destinations), so `~/.bstack` is lost with the laptop. That belongs to laptop backup, not bstack.

Later the same day, billy dropped GitHub issues for gripes altogether. Gripes are local folders with an index, and nothing is posted (see the Gripes section of `docs/designs/bstack.md`). That removes the posting order bug and the retry logic, because there's no remote write left.
