---
name: lab-notebook
description: billy's lab notebook in ~/Projects/experiments, one dated folder per investigation or experiment with a checked NOTES.md. Open an entry before digging into any question that needs data, code or several sources, and write the answer there, not only in chat. Use for /lab-notebook, "lab notebook this", "did we look into X", "find that investigation", "write up the results", "share that entry". NOT for system knowledge (documentation/), one-line gotchas (billy-cookbook), or bstack's own A/B data (~/.bstack).
---

# lab-notebook

**Every investigation leaves an entry billy can find, cite and rerun months later.**

The notebook is `~/Projects/experiments`, a local git repo with no remote. Each entry is a folder `YYYY-MM-DD-slug/`. [`scripts/nb`](scripts/nb) creates, checks, indexes and searches entries; its docstring holds the header format. Call it as `${CLAUDE_PLUGIN_ROOT}/skills/lab-notebook/scripts/nb`.

1. Run `nb find <key words>` first. If an entry already asks the question, extend it: add a dated Log entry and update the answer. Don't open a second entry.
2. Otherwise run `nb new <slug> --question "<the question, as the asker would put it>" --asked-by <name> --tickets <keys> --tags <topics>`. Open it before the first query, so nothing lives only in a scratchpad.
3. Work inside the entry folder. Save every query and script that produces a number there. Small results go in `runs/`. Large pulls that can be fetched again go in `data/`, which git ignores.
4. Under `## Log`, add `### YYYY-MM-DD` entries, newest first, as you go: what you ran, what came back, and what it ruled out.
5. Before you report, fill the rest:
   - Header `answer`: one line with the number. Set `status` to `answered`, `abandoned`, or `superseded: <entry>`. Leave it `open` only while work continues.
   - **Answer**: the answer in two to five sentences, first sentence first.
   - **Evidence**: one bullet per claim, giving the number, n, the time window, and the file or query it came from.
   - **Method**: the definitions and the data. Name each table, filter and exclusion.
   - **Ruled out**: each hypothesis that failed, and the number that killed it.
   - **Rerun**: the exact commands, runnable from the entry folder.
   - **Open questions**: what you couldn't settle, and who could settle it.
6. Run `nb check <entry>` and fix each line it prints. Then run `nb index` and `git -C ~/Projects/experiments add -A <entry> INDEX.md && git -C ~/Projects/experiments commit -m "<entry>: <answer>"`.

Writing: apply the **unslop** and **technical-writing** skills. Every number names its source, its n and its window. Write so that the asker or a teammate can act on the Answer section with no other context.

Sharing: when billy asks to share an entry, publish its NOTES.md through the `superset:page` skill and add the page link to the Log. Never publish without that ask.

**Reply:** the answer line, the entry path, and `nb check`'s result.
