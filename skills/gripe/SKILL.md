---
name: gripe
description: Log a moment where billy's harness misbehaved as a GitHub issue on whnisbett/bstack, with an allowlisted trace of this session and the raw context kept locally. Use for: gripe, /gripe envoy opened the PR without tests, the harness did X wrong, log this misfire. NOT for bugs in billy's work repos (use jira-ticket) or Claude Code product bugs.
---

# /gripe

billy types one sentence (the argument). You do the rest. The spec is `docs/designs/bstack.md` under "Gripes".

1. Run `${CLAUDE_PLUGIN_ROOT}/bin/bstack gripe new "<sentence>"`. It finds this session's transcript, starts the trace at the most recent skill call (or the last 50 steps if no skill ran), and prints the draft folder path and then the issue body. The issue holds tool names, error flags, file paths and the system and action of external writes. It never holds message text, tool output or skill arguments. Those stay in the draft's `meta.json`.
2. Show billy the title and a 3-line summary of the trace (skill, step count, any errors or external writes). Ask once with AskUserQuestion whether to post it (recommended: post). Posting puts it on GitHub, so it needs his yes every time.
3. On yes, run `bstack gripe post <draft folder>`. It creates the `gripe` label if needed, posts with billy's personal gh token (`whnisbett`, whichever gh account is active), adds comments if the trace is too long for one issue, copies the raw transcript (plus subagent transcripts) locally before it creates the issue, and moves everything to `~/.bstack/gripes/<issue>/`. If it fails partway, rerun the same command: it finds the issue it already created and doesn't post twice. Reply with the issue URL.
4. On no, leave the draft. Say where it is, in one line.

`bstack gripe list` shows the open gripes. A commit message with "fixes #<n>" closes one when pushed.

Errors start with a BSTACK_ code and end with the fix: NO_SESSION, NO_DRAFT, GH_AUTH, GH_FAILED.
