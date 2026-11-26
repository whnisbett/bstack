"""Deletion critic: given billy's prompts and a diff, propose up to 5 removals.

Usage: critic.py --prompts FILE --diff FILE --repo DIR [--model sonnet]
Prints {"candidates": [...], "error": null | "<reason>"} as JSON. Spec: design doc
"Phase 2: deletion critic" (~/.gstack/projects/angry-papyrus-332462e9/billy-main-design-20261126-103211.md).
"""

import argparse
import json
import os
import re
import subprocess
import sys

TAGS = (
    "out-of-scope file",
    "unneeded field or state",
    "needless wrapper or abstraction",
    "existing helper",
    "optional parameter no caller passes",
)
MAX_CANDIDATES = 5
MAX_REASON = 200
READ_ONLY_TOOLS = "Read,Grep,Glob,Bash(git grep:*),Bash(git log:*)"

PROMPT = """You review a patch that an AI coding agent wrote for billy. Your only question:
what can be removed from this patch while it still does what billy asked?

Look for:
- out-of-scope file: a file changed or added that billy's request did not need.
- unneeded field or state: a field, column, flag, option, cache or setting nobody asked for.
- needless wrapper or abstraction: an interface with one implementation, a wrapper that only forwards, a layer the request did not need.
- existing helper: new code that rebuilds something the repo already has (name the existing path).
- optional parameter no caller passes.

You may read the repository to check callers and existing helpers. Propose only removals you
would defend to billy. Behaviour he asked for is never a candidate. If nothing should go,
return an empty list.

billy's messages, oldest first (the last one is the current request):
<prompts>
{prompts}
</prompts>

The patch:
<diff>
{diff}
</diff>

Reply with JSON only, no prose, in this shape:
{{"candidates": [{{"path": "<file in the patch>", "line": <int, line in the new file>, "tag": "<one of: {tags}>", "existing": "<path of the existing helper, or empty>", "reason": "<under 200 characters>"}}]}}
At most 5 candidates, most important first."""


def build_prompt(prompts, diff):
    return PROMPT.format(prompts=prompts, diff=diff, tags=", ".join(TAGS))


def touched_paths(diff):
    return set(re.findall(r"^\+\+\+ b/(.+)$", diff, flags=re.M))


def _json_object(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in critic output")
    return json.loads(text[start : end + 1])


def validate(text, touched):
    """Candidates that pass the schema. Raises ValueError when the output is unusable."""
    data = _json_object(text)
    raw = data.get("candidates")
    if not isinstance(raw, list):
        raise ValueError("candidates is not a list")
    good = []
    for c in raw[:MAX_CANDIDATES]:
        if not isinstance(c, dict):
            continue
        if c.get("path") not in touched or c.get("tag") not in TAGS:
            continue
        if not isinstance(c.get("line"), int) or not isinstance(c.get("reason"), str):
            continue
        if len(c["reason"]) > MAX_REASON:
            continue
        good.append({k: c.get(k, "") for k in ("path", "line", "tag", "existing", "reason")})
    return good


def run(prompts, diff, repo, model="sonnet", timeout=120):
    cmd = [
        "claude",
        "-p",
        "--model",
        model,
        "--output-format",
        "json",
        "--no-session-persistence",
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--permission-mode",
        "dontAsk",
        "--allowedTools",
        READ_ONLY_TOOLS,
        "--disallowedTools",
        "Edit,Write,MultiEdit,NotebookEdit",
    ]
    env = {**os.environ, "SLOP_GATE_NESTED": "1"}
    try:
        r = subprocess.run(
            cmd, input=build_prompt(prompts, diff), cwd=repo, capture_output=True, text=True, env=env, timeout=timeout
        )
        envelope = json.loads(r.stdout)
        cands = validate(envelope.get("result", ""), touched_paths(diff))
        return {"candidates": cands, "error": None, "cost_usd": envelope.get("total_cost_usd")}
    except (subprocess.TimeoutExpired, json.JSONDecodeError, ValueError) as e:
        return {"candidates": [], "error": f"{type(e).__name__}: {e}"[:300], "cost_usd": None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--diff", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args(argv)
    out = run(open(a.prompts).read(), open(a.diff).read(), a.repo, a.model, a.timeout)
    json.dump(out, sys.stdout, indent=1)
    print()
    return 1 if out["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
