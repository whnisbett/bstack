---
name: bro
description: Rewrite your last reply so billy can follow it, swapping each name he never typed for what the thing does and keeping every fact. Use for /bro, "say it plainly", "I don't follow", "what is X", or "/bro I know <term>" to add a term he knows.
---

# bro

Rewrite your last reply so billy can follow it. Change the names he can't follow and leave the rest alone.

## Arguments

- None: rewrite the last reply.
- `I know <term>`: append `<term>` as one line to `~/.bstack/known-terms.txt`, creating the file if needed. Skip it if the file already lists it, ignoring case. Say so in one line and stop. Do not rewrite.
- Any other text is a phrase billy could not follow. Rewrite the last reply and explain that phrase, even if it reads as plain English.

## Rewrite

Read `~/.bstack/known-terms.txt`. Each line is a name billy already uses. Lines that start with `#` are comments. A missing file means no known names.

Before you write, list in your thinking every name in your last reply that billy never typed, and beside each one what the thing does. A name you built around billy's words is still your name: if he wrote "review queue" and you wrote "the queue cap", list it. Then rewrite, changing only the names on your list.

1. A name is any word or phrase that points at one specific thing: names you made up, code names, identifiers, and names taken from tickets, plans or files. Ordinary words used as the name of one specific thing (a setting, a check, a group, a page) count too, such as "the fast lane" or "the cleanup flag".
2. Replace each name with what the thing does, or what changes when it is used. Its properties alone don't count: "the fast lane is capped at 50 tasks" says how big it is, not what happens to a task sent there. If the reply uses a name several times, explain it once, then use a short plain phrase for it.
3. Keep the known names as they are. Keep real file paths, numbers and ticket keys exactly as written.
4. Add no facts that are not in your original reply, except what a named thing does. Take that from what this session already shows. Read a file only when the session doesn't say, and bring back nothing else from it. Never guess.
5. Change only what needs changing. Keep the order, the structure, the recommendations and the questions. Stay within about 20% of the original length.

Send only the rewritten reply.
