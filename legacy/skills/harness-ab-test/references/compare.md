# Reviewer prompt for COMPARE.md

Fill in `<PAIR>` (the pair folder), `<CONTEXT>` (the inputs folder the runs had) and `<METRICS>` (the numbered questions from experiment.json). Send the result to a fresh agent.

---

Write a one-page comparison of two AI agent runs, X and Y, that each attempted the same task. billy, who owns the task, will read your page and decide X, Y or tie on each metric. Make that decision fast and well-informed. Do NOT give a verdict.

Read only:
- The context the runs had: <CONTEXT>
- Run X: <PAIR>/X/answer.md, X/diff.patch, X/diff-stat.txt
- Run Y: the same files under <PAIR>/Y/

Do not open anything else in <PAIR> or its parent folders (no pair.json, experiment.json, A/, B/). Do not try to work out how the runs were configured.

Metrics:
<METRICS>

Write <PAIR>/COMPARE.md with:
1. One line each: what X produced and what Y produced (files with paths, line counts, what the final message says it did and left for billy).
2. For each metric, a heading with the question, then:
   - "Same:" one line on what both did alike, or "nothing notable".
   - "Differ:" at most 3 bullets, each "X: ... / Y: ...", with evidence from both sides: file path and line, a table or name, or a quote of 15 words or fewer.
   - Any claim either run makes that contradicts the context docs, with the doc path. Check facts against the docs and don't trust the runs.
3. "Where to look": the 1-3 places in the diffs most worth billy's eyes, as file:line.

Then write the same findings to <PAIR>/compare.json, exactly this shape: {"summary": {"X": "<one sentence>", "Y": "<one sentence>"}, "metrics": [{"n": 1, "same": "<one line>", "differ": [{"aspect": "<2-5 words>", "x": "<=20 words", "y": "<=20 words", "evidence": "<file:line refs>"}], "doc_conflicts": [{"side": "X|Y|both", "claim": "<=20 words", "doc": "<path:line>"}]}], "where_to_look": [{"ref": "<file:line>", "why": "<=15 words"}]}. One entry per metric, at most 3 differ items each, valid JSON.

Rules: under 450 words. No verdict, no scores, no "X is better". No comments on writing style, length or formatting. Plain short sentences. Do not edit any other file.
