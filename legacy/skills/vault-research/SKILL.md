---
name: vault-research
description: Research a topic with billy as a sounding board, argue it through, then write one distilled note into the Obsidian vault for a later blog post. Use when billy says "research X", "help me think through this idea", "help me check what's happening in the industry about X", mentions writing a blog post, or hands over a task worded "think about and speak with Claude about X". Claude Code only, never Hermes.
---

# vault-research

A conversation first, one note at the end. billy's point of view is the anchor. The job is to stretch and refine it with what is actually out there, not to replace it with what is out there.

## Before the first reply

1. Confirm the working directory is the vault (AGENTS.md at the root names it). If `.git` at the root is a file rather than a directory, this is a Superset worktree: say so in the first reply and remind billy the note reaches Obsidian only after the branch merges to main.
2. Search the vault for what billy already holds: `rg -i -n "<terms>" --glob '!90 Archive/**' --glob '!99*/**' .` Read the matching sections, not whole files.
3. Search the web for who has written about the topic. Use extended search for niche topics. Prefer primary sources. Keep the URLs you actually opened, nothing else goes in Sources later.
4. Open with three short parts: what the vault already says, what the web says, your own view. End with one question or one claim for billy to push against.

## During the conversation

- Argue. Say where you disagree with billy and why. Name the strongest objection to billy's idea even when you agree with it.
- Flag every place where billy's idea and the published view diverge. billy may be arguing against the published view on purpose, so flag it, do not correct it.
- One question or one claim per turn. The first paragraph carries the point. Research findings arrive as a short list with links, not prose.
- No length cap in this mode. The voice rules below still apply to every turn.
- Write nothing to the vault until billy says "write it up" or "finalize it".

## When billy says "write it up" or "finalize it"

1. Draft the note in chat using the template below. Wait for a yes.
2. Path: `40 Knowledge/<Subject>/<Topic>.md`, where Subject is an existing folder in `40 Knowledge/`. If no folder fits, ask in one line which folder to use or create. Never guess.
3. Write the note. Hub bullet: append `- [[<Topic>]]: <one plain sentence saying what the note holds> (YYYY-MM-DD)` under `## Current understanding` in the subject's hub note (`40 Knowledge/<Subject>/<Subject>.md`, create it as a topic note if missing). Check the hub file ends with a newline before appending.
4. If billy called it a post idea during the session, append `- [[<Topic>]] (YYYY-MM-DD)` under `## Technical` in `00 Inbox/Ideas/Writing Ideas.md`.
5. Log: append `- YYYY-MM-DD HH:MM — research: <topic> → [[<Topic>]]` under `## Log` in `00 Inbox/Capture Log.md`. Take the time from `date "+%Y-%m-%d %H:%M"`.
6. Commit from the vault root: `git add -A && git commit -q -m "agent: wrote <Topic> from research session"`.
7. Reply in two lines: `Filed: [[<Topic>]] in 40 Knowledge/<Subject>/` and the hub bullet you added.

## Reopening a topic in a later session

The note is agent-written and tagged, so a full rewrite of Topic, Takeaways and Open questions is allowed. Sources only grow. Before rewriting, find billy's hand edits: `git log -1 --format=%H --grep='^agent:' -- "<path>"` gives the last agent commit, and `git diff <that sha> -- "<path>"` shows what changed since. Keep every changed line word for word and show them in the preview under a heading "Your edits, kept". Bump `updated:`. Commit as `agent: updated <Topic> from research session`.

## Note template

```markdown
---
tags: [ai-assisted]
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
# <Topic>

Written with Claude from a research conversation on YYYY-MM-DD.

## Topic
<One to three sentences. A thesis, a question, or the subject. Whatever billy is actually trying to work out.>

## Through line
<The order the argument runs in when written as a post. One numbered sentence per step, each step leading to the next. Written so billy can outline the post from this section alone.>

## Takeaways
<One bullet per key idea. The count comes from the ideas, not from a quota. Each bullet is one point sentence followed by at most one sentence of why or an example. The point sentence must make sense read on its own.>

## Open questions
<What the conversation did not settle, one bullet each, so the next session or billy's own writing starts there.>

## Sources
<One bullet per source actually opened: link, then one plain sentence on what it contributed.>
```

## Voice

The plain output style (`~/.claude/output-styles/plain.md`) is the voice, in the note and in every turn. The rules that matter most here:

- Plain words and concrete nouns. Replace abstract words (cost, complexity, constraint) with the specific thing they mean in that sentence.
- Literal over figurative. No image stands in for the thing itself. The only allowed metaphor is the term the topic is named after.
- Every sentence has a subject and a verb. No fragments, no list of nouns standing as a sentence, no short sentence dropped after a long one for punch.
- Written the way billy would write a paragraph to a colleague.
- No contrast-pair sentences ("X, not Y", "not X but Y", "X rather than Y"). State the claim on its own, and give a rejected alternative its own sentence if it matters.

Before and after, from billy's own rewrites:

- Not: "Most one-way doors were two-way doors with a high price tag." But: "Many decisions were called one-way doors only because undoing them would have taken weeks of engineering work."
- Not: "Nothing else stopped a reversal. The work did." But: "The work was the only thing stopping the reversal."

## Never

- Write to the vault before billy says "write it up" or "finalize it".
- Put a source in Sources that you did not open.
- Touch `50 Records`, `80 System`, `90 Archive`, `99 Temporary Holding - Existing Vault`, `.obsidian`, `Home.md`, `Obsidian Note System.md`, or `AGENTS.md`.
- Close the originating task in Linear or Todoist. That is out of scope.
