# Intake (shared by morning, checkin, re-intake and the eod audit)

Window: since the last run stamp in the latest plan file. On the first run, or after a weekend, start from the beginning of the last workday.

Use the Slack connector's `slack_search_public_and_private`, with `sort: timestamp` and `response_format: concise`. billy's Slack id is U09HZT3G6TY.
1. `filters: to:<@U09HZT3G6TY> after:<date>`: DMs and group DMs to billy.
2. `keywords: ["<@U09HZT3G6TY>"], filters: after:<date>`: mentions of billy in channels.
3. `filters: from:<@U09HZT3G6TY> after:<date>`: billy's own messages. Use them to mark a request answered, and to catch his promises ("I'll chat to you in a few hours").
4. Linear: `list_comments` on every ATL/Linear ticket billy commented on in the window. Slack search misses these.

For each hit, decide whether it's a request for billy (an ask, a review, a question). Then:
- If it's answered by a later billy message or an emoji reaction, mark it handled and drop it.
- If it matches an open task (the task description carries the source permalink), drop it as a duplicate.
- Otherwise propose a task with its title, priority, `waited-on-by:<requester>` and the permalink.

Output: a short list of new requests, handled ones, and duplicates. Proposed tasks get filed in the next write batch.
