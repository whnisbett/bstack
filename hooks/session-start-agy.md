<EXTREMELY_IMPORTANT>
You have bstack.

Read the `bstack-mode` skill's `SKILL.md` in full with `read_file` and follow its instructions when a task meets any of these:

- it touches more than one file, or changes a signature other files call
- it involves a design or architecture choice
- it is a bug whose cause is not yet known, or a performance issue

It routes to the right bstack skill from there. For smaller tasks, such as a contained change to one file with an obvious test, a question, or a one-line edit, work directly and verify on the real artifact.

When the intent is already specific, enter that skill directly: `tdd`, `architect`, `how`, `why`, `arena`, `interrogate`.

Resolve every Claude tool, model, and built-in skill a bstack skill names through the Antigravity mapping in the `bstack-mode` skill directory, `references/agy-tools.md`.

User instructions (`GEMINI.md`, `AGENTS.md`, direct requests) take precedence. Other session-start mandates still apply. Their skill checks run as before, and when a task meets the criteria above they route implementation through bstack-mode.
</EXTREMELY_IMPORTANT>
