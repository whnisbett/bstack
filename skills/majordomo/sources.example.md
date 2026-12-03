# majordomo sources

Copy to `~/.bstack/majordomo/sources.md` and fill in. majordomo scans every source listed here.

Default window: since the start of the last workday.

## Chat: <connector name>
- My user id: <id> (bots also DM this id when they finish)
- Searches, each since the window:
  - messages to me (DMs and group DMs)
  - mentions of me in channels
  - my own messages (for promises, and to mark asks handled). Fetch them in full: a channel or DM read may leave out thread replies, and a short search result cuts the text.

## Tickets: <tracker name>
- Search: <query for open issues assigned to me or mentioning me, changed since the window>
- File new tickets with: <skill name> (only for tasks billy chooses to track in Jira)
- Comments and status changes with: <connector or CLI>

## Code: <forge, e.g. GitHub via gh>
- Waiting on me: <query for open PRs requesting my review>. Read the current state, not the window.
- Mine: <query for my open PRs>, with review and check state. Keep the ones that need me: failing checks, changes requested, or no reviewer.
