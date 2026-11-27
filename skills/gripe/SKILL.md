---
name: gripe
description: Log a harness misfire or gap locally, with a trace of this session and the raw transcript, so it can be fixed later. Use for /bstack:gripe, "gripe", "log this misfire", "note this gap in bstack for later", "the harness did X wrong", "bstack has no step for X", "what gripes are open". NOT for fixing the skill now (reflect, correct), bugs in billy's work repos (jira-ticket), or Claude Code product bugs.
---

# Gripe

Nothing leaves the laptop, so don't ask before filing.

1. Take billy's sentence from the argument. With no argument, write one sentence from the conversation: what the harness did or failed to do, naming the skill or playbook.
2. Run `${CLAUDE_PLUGIN_ROOT}/bin/bstack gripe new "<sentence>"`. It finds this session's transcript and writes `~/.bstack/gripes/<id>/`:
   - `summary.md`: the sentence, a context table (installed tag, model, skill, repo, HEAD) and a trace from the most recent skill call (or the last 50 steps), listing tool names, file paths, external writes and errors.
   - `raw/`: the full transcript and subagent transcripts.
   - `meta.json`: everything else, including the skill arguments.
3. Reply in one line: the gripe id and its folder.

To see open gripes: `bstack gripe list` (`--all` includes fixed ones). A gripe is fixed when a commit on bstack main mentions `gripe-<id>`, so put that in the fix commit's message. To work a gripe, read its `summary.md` first, then `raw/` for the full detail.

Errors start with a BSTACK_ code and end with the fix: NO_SESSION.
