---
name: bstack
description: Router for billy's bstack harness plugin. Picks the bstack skill or install command for a request. Use for: bstack, what tag is live, install bstack, roll back the harness, try a skill branch, which bstack skill. NOT for gstack skills (use /gstack).
---

# /bstack

bstack is billy's harness as one plugin. The repo is `~/Projects/bstack`. The live copy is `~/.bstack/live/current`, a symlink to a read-only folder per installed tag. Edits in the repo change nothing until `install.sh` runs.

Read the request and do the one matching row. If none matches, list the rows and ask.

| request | action |
|---|---|
| a named bstack skill (keats, envoy, harness-audit, closeout-session, diagnose, grill-me, tradeoffs, vault-research, gripe, harness-ab-test, show-and-tell, design-riff) | invoke `bstack:<skill>` with the rest of the request as arguments |
| what tag is live, what version | `cat ~/.bstack/CURRENT`, then the newest entry in `~/Projects/bstack/CHANGELOG.md` |
| what changed since tag X | `git -C ~/Projects/bstack log --oneline <X>..$(cat ~/.bstack/CURRENT)` |
| try a branch or an edit before installing | give billy `claude --plugin-dir <checkout path>`. That session loads the checkout in place of the installed bstack, under both `/<skill>` and `/bstack:<skill>`. Other sessions keep the installed tag |
| install, ship the harness | give billy `~/Projects/bstack/install.sh --dry-run` first, then `~/Projects/bstack/install.sh`. Both run from the main checkout with a clean tree |
| roll back | give billy `~/Projects/bstack/install.sh --rollback` (restores the last backup) or `~/Projects/bstack/install.sh <older tag>` |
| gripe, the harness misbehaved, open gripes | invoke `bstack:gripe` with billy's sentence, or run `bstack gripe list` |
| A/B test a skill edit, run a pair, score a pair | invoke `bstack:harness-ab-test` |

install.sh changes `~/.claude`, so hand billy the command and let him run it. Every error it prints starts with a `BSTACK_` code, and the last line of the message is the fix.
