#!/usr/bin/env python3
"""Claude Code Stop hook for /show-and-tell auto refresh.

Silent unless $SHOW_AND_TELL_DIR/<session_id>.watch.json exists. Then it counts finished turns and,
on every Nth one, blocks the stop with a reason that tells the agent to refresh its page.
A stop that a hook already continued (stop_hook_active) is not counted, so the refresh turn
itself never triggers another refresh.
"""

import json
import os
import re
import sys
from pathlib import Path

REASON = (
    "/show-and-tell auto refresh (every {every} turns): update the page for this session. "
    "Read {content}, bring it up to date with what you did since, write it back, then run "
    "`python3 {render} render {content}` without --open. Then carry on."
)


def main():
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    sid = str(event.get("session_id", ""))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sid) or event.get("stop_hook_active"):
        return 0
    d = Path(os.environ.get("SHOW_AND_TELL_DIR", Path.home() / ".bstack" / "show-and-tell"))
    watch = d / f"{sid}.watch.json"
    try:
        state = json.loads(watch.read_text())
        every = int(state["every"])
        turns = int(state.get("turns", 0)) + 1
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return 0
    state["turns"] = turns
    tmp = watch.with_name(watch.name + ".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(watch)
    if every < 1 or turns % every:
        return 0
    render = Path(__file__).resolve().parent / "render.py"
    reason = REASON.format(every=every, content=d / f"{sid}.content.json", render=render)
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
