---
name: see-me
description: Leave the harness a feedback note (a misfire, a "keep doing this", or a missing skill) with this session's trace and raw transcript, for recitation to act on later. Use for /bstack:see-me, "see me", "gripe", "log this misfire", "do it like this from now on", "note this for the harness", "bstack has no step for X", "what notes are open". NOT for fixing the skill now (reflect, correct), bugs in billy's work repos (jira-ticket), or Claude Code product bugs.
---

# see-me

Nothing leaves the laptop, so don't ask before filing.

1. Pick the kind from billy's words: `fix` (the harness did something wrong), `keep` (do it like this), or `idea` (a missing skill or step).
2. Write one sentence that names the skill or rule and what happened. Pass billy's own words as `--said` only when they came in a prompt, not as the command's arguments; the command's arguments are read from the transcript.
3. Run `${CLAUDE_PLUGIN_ROOT}/bin/bstack see-me new "<sentence>" --kind <kind>`. Add `--skill <name>` when the subject is not the last skill called before this one. It writes `~/.bstack/see-me/<id>/` with `summary.md`, `raw/` (the full transcript and subagent transcripts) and `meta.json`.
4. Reply in one line: the note id and its folder.

`bstack see-me list` shows open notes (`--all` adds closed ones, `--session <id>` filters). A bstack main commit that mentions `see-me-<id>` fixes a note. `bstack see-me close <id> --rejected "<reason>"` or `--dup <id>` closes one without a fix. **recitation** works through the open notes.

Errors start with a BSTACK_ code and end with the fix: NO_SESSION, NO_NOTE.
