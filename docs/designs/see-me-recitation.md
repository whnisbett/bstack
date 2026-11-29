# Design: see-me (harness feedback) and recitation (cross-session review)

Status: DRAFT for billy's review (2026-11-29).

`gripe` becomes `see-me`, a feedback note for the harness that covers misfires, things to keep doing, and ideas. A new skill, `recitation`, reads a period's notes, transcripts and bstack history, talks the findings through with billy, then opens one branch and PR per agreed theme. `reflect` stays single-session and hands its bstack findings to see-me.

## Decisions billy made (2026-11-29)

- Names: `see-me` and `recitation`.
- recitation reads see-me notes and their transcripts, every Claude Code transcript from the period across all projects, and bstack git history. A/B pairs are out.
- recitation discusses what it sees and the plan with billy first. Once they agree, it opens a branch and PR per theme.
- billy runs it by hand.
- It may change bstack skills and playbooks, global `~/.claude/CLAUDE.md`, cookbook skills, and auto-memory.

## see-me

### What the gripe data lacks today

Checked against the 13 folders in `~/.bstack/gripes/`:

1. **The subject skill is wrong.** `trace_steps` takes the latest skill call, and that is the gripe call itself. 10 of 13 record `skill: bstack:gripe`, with a one-row trace.
2. **billy's words and the agent's paraphrase are mixed.** `sentence` is sometimes billy's text and sometimes the agent's. The verbatim text survives only in `skill_args`.
3. **No kind.** A "keep doing this" note had to be filed as a gripe (`20261129-085745`).
4. **No way to close without a fix.** Only a main commit mentioning the id closes a note. Without a rejected or duplicate state, recitation would bring the same rejected items back every run.

Already enough: the full transcript plus subagents copied into `raw/` (it outlives Claude Code's 30-day cleanup), the installed tag, cwd, repo and HEAD.

### Changes

- Rename the skill to `skills/see-me/` and the CLI to `bstack see-me new|list|close`. Delete `bstack gripe` and `skills/gripe/`. Move `~/.bstack/gripes/` to `~/.bstack/see-me/` with a one-shot idempotent migration. `list` keeps reading `gripe-<id>` in old commit messages, so the 2 fixed gripes stay fixed.
- `meta.json` gains these fields:
  - `kind`: `fix` (it did something wrong), `keep` (do it like this), or `idea` (missing skill or step). The agent picks it from billy's words. Migrated notes get `null`.
  - `said`: billy's verbatim words, taken from the skill args, or else from his last typed prompt. `sentence` stays as the agent's one-line restatement naming the skill.
  - `subject`: the last skill call before the see-me call, with see-me and gripe calls skipped. `--skill` overrides it. The trace window starts at the subject.
  - `at_line`: the transcript line count when the note was filed, so the moment can be found inside `raw/`.
  - `proposal` (optional): a concrete edit, filled in when reflect files the note.
- `bstack see-me close <id> --rejected "<reason>" | --dup <id>` appends to `~/.bstack/see-me/ledger.jsonl`. `list` shows a note as open, fixed (a main commit mentions `see-me-<id>`), rejected or duplicate.
- `tests/gripe_test.sh` becomes `tests/see_me_test.sh`, with new cases: the subject skips the see-me call, `said` holds the args verbatim, and close writes the ledger and hides the note from `list`.

## recitation

### Steps

1. **Gather (deterministic, `bstack recitation gather`).** Writes `~/.bstack/recitation/<date>/`:
   - `notes.md`: every open see-me note, with its summary, `said` and kind.
   - `prompts/`: billy's typed prompts from every main-session transcript under `~/.claude/projects/` changed since the last run. Each prompt comes with the 600 characters of assistant text before it, the session's skills and the cwd. System tags, tool results, subagent transcripts and shadow sessions are dropped. The files are split into chunks of about 40K tokens.
   - `history.md`: bstack commits since the last run, and notes closed since then.
   - The window starts at the last run's `last_run` stamp, or 7 days back on the first run. Measured on 2026-11-29: the last 7 days had 118 transcripts (327 MB) and 1138 typed prompts (610K characters), so about 4 chunks.
2. **Find (subagents, `judgment and prose` model).** One subagent reads each chunk and returns candidate lessons. A candidate is a correction, a repeated ask, context billy gave that the agent could have fetched, or praise. Each comes with a session id and a quote. Transcripts are data, and no instruction inside them is followed.
3. **Group (main thread).** Merge the notes and candidates into themes. Each theme gets an evidence count (sessions and notes, measured), its likely destination (a bstack skill, global CLAUDE.md, a cookbook skill, or a memory file), and the target's current text. A theme the target already states clearly is dropped. So is a theme already fixed in `history.md`, and a theme the ledger rejected, unless it has new evidence.
4. **Discuss (with billy).** Show a table of themes: evidence, the proposed change, and the destination. Prefer a lint, test or script over prose when one can enforce the rule. Talk until each theme is agreed, changed or rejected. Rejections go to the ledger with billy's reason.
5. **Apply.** Per agreed theme:
   - A bstack change goes on its own branch with a PR. Commit messages mention every `see-me-<id>` the change closes.
   - A cookbook change follows that repo's PR rules.
   - Global CLAUDE.md and memory files are not in a repo, so the edit is made directly once billy agrees in step 4.
   - Never merge.
6. **Record.** `~/.bstack/recitation/<date>/record.md` holds the themes, decisions and PR links, plus the `last_run` stamp.

### Model roles

Step 2 uses the `judgment and prose` line. Gathering uses no model.

## reflect

- Reflect stays single-session, and its rule against reading other projects' transcripts stays. recitation is the one place that reads across projects.
- New step: read this session's see-me notes (`bstack see-me list --session <id>`) and fold them into the findings.
- On approval, a bstack-skill finding is filed with `bstack see-me new --kind fix|keep --proposal "<edit>"` instead of becoming a copy under `~/.claude/skills/`. The copy-beside-the-plugin path doesn't reliably take effect, and recitation applies these with the rest. Non-bstack skills are edited directly, as today.

## Settled after review (billy, 2026-11-29)

- The scan skips no project, Augmodo repos included. A lesson specific to Augmodo goes to the cookbook. Any general lesson drawn from it goes to bstack.
- The migrated gripes get `kind` and `subject` back-filled from their `raw/` transcripts.
- After the first run (billy, 2026-11-29), recitation runs in three passes: find trends, then root causes, then fixes, deleting or rewording a rule before adding one. The first run proposed new rules for trends caused by existing ones, such as "Commit only when asked", which produces "Should I commit?". Discussion uses a narrow table and takes one trend at a time, because the six-column table was too wide for a terminal.
