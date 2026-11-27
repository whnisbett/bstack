# vault-research decisions

Not loaded into the prompt. Record of why the skill is shaped the way it is.

## 2026-10-30, decided with billy, status: built

- One note per topic in the subject folder, not a section in the hub note. The Note System doc prefers a heading per idea. Broken here because a blog-bound note grows past a section, carries its own sources, and billy wants to open it by name.
- Signal that the note is agent-written: `tags: [ai-assisted]` in frontmatter, matching the vault's existing tag style (`hub`, `runbook`, `playbook`). billy expects his own and agent writing to converge over time and wants the signal anyway.
- Sections: Topic (not "Claim", since it may be a question), Through line (added 2026-10-30 after the first run, because a post needs the argument's order and the takeaways alone did not give it), Takeaways with no fixed count, Open questions (kept provisionally), Sources (required).
- Voice: the plain output style, extended on 2026-10-30 with literal-over-figurative, subject-and-verb, and no-punch-sentence rules after billy rejected "high price tag" and "Nothing else stopped a reversal. The work did." as AI patterns.
- Write only at the end, on "write it up" or "finalize it", with a chat preview first. Rejected: keeping a draft on disk during the conversation, because every revision is a vault commit and append-only makes rewrites awkward.
- Research before the first reply, web by default, billy's view as the anchor. The agent argues and names the strongest objection.
- Later sessions may rewrite the note. billy's hand edits are found by diffing against the last `agent:` commit and kept verbatim.
- Separate Claude Code skill in `~/.agents/skills/` with a chezmoi-managed symlink in `~/.claude/skills/`. Rejected: a section in the Hermes `vault-filing` skill, because Hermes is for short captures and billy does not want Hermes able to run this. Rejected: AGENTS.md plus a template in `80 System`, because AGENTS.md is injected into every Hermes turn.
- No length cap in this mode.

## Out of scope

- Closing BILLY-30 or any originating task in Linear or Todoist.
- A QuickAdd template so billy can create the same note shape by hand.
- Dropping the preview step once the voice is stable.

## The fact that would flip the design

If billy wants to run this mode from a phone through a runtime other than Claude Code, the AGENTS.md-plus-template option travels with the vault and this skill does not.
