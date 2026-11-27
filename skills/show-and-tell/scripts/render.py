#!/usr/bin/env python3
"""Builds the /show-and-tell page for one Claude Code session.

  render.py render <content.json> [--session ID] [--open]
  render.py watch --every N [--session ID]
  render.py unwatch [--session ID]

Files live in $SHOW_AND_TELL_DIR (default ~/.bstack/show-and-tell), named by session id:
<id>.html (the page), <id>.content.json, <id>.<n>.html (older versions), <id>.watch.json (auto refresh).
Errors print SHOW_<CODE>: <what> and a fix line, and exit 2.
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "page.html"
STEP_STATUS = ("done", "failed", "retried", "skipped")
ELK_CONFIG = """---
config:
  layout: elk
  elk:
    nodePlacementStrategy: BRANDES_KOEPF
    mergeEdges: true
  flowchart:
    curve: step
---
"""


class ShowError(Exception):
    def __init__(self, code, what, fix):
        super().__init__(f"SHOW_{code}: {what}\nfix: {fix}")


def out_dir():
    return Path(os.environ.get("SHOW_AND_TELL_DIR", Path.home() / ".bstack" / "show-and-tell"))


def session_id(explicit):
    sid = explicit or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        raise ShowError("NO_SESSION", "CLAUDE_CODE_SESSION_ID is not set", "pass --session <id>")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sid):
        raise ShowError(
            "BAD_SESSION", f"session id {sid!r} has characters other than letters, digits, - and _", "pass a plain id"
        )
    return sid


def _str_list(content, key, problems):
    value = content.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        problems.append(f"{key} must be a list of strings")
        return []
    return value


def validate(content):
    """Returns the content with defaults filled in, or raises ShowError listing every problem."""
    if not isinstance(content, dict):
        raise ShowError("BAD_CONTENT", "top level must be a JSON object", "see the schema in SKILL.md")
    problems = []
    if not isinstance(content.get("goal"), str) or not content["goal"].strip():
        problems.append("goal must be a non-empty string")
    now = content.get("now")
    if not isinstance(now, dict) or not isinstance(now.get("doing"), str) or not now["doing"].strip():
        problems.append("now.doing must be a non-empty string")
        now = {"doing": ""}
    if now.get("blocked") is not None and not isinstance(now["blocked"], str):
        problems.append("now.blocked must be a string or null")
    done = content.get("done", [])
    if not isinstance(done, list):
        problems.append("done must be a list")
        done = []
    for i, step in enumerate(done):
        if not isinstance(step, dict) or not isinstance(step.get("step"), str):
            problems.append(f"done[{i}] needs a step string")
        elif step.get("status", "done") not in STEP_STATUS:
            problems.append(f"done[{i}].status must be one of {', '.join(STEP_STATUS)}")
    diagrams = content.get("diagrams", [])
    if not isinstance(diagrams, list) or not all(
        isinstance(d, dict) and isinstance(d.get("mermaid"), str) for d in diagrams
    ):
        problems.append("diagrams must be a list of objects with a mermaid string")
        diagrams = []
    decisions = content.get("decisions", [])
    if not isinstance(decisions, list) or not all(
        isinstance(d, dict) and isinstance(d.get("what"), str) for d in decisions
    ):
        problems.append("decisions must be a list of objects with a what string")
        decisions = []
    lists = {k: _str_list(content, k, problems) for k in ("context", "next", "assumptions", "warnings")}
    if problems:
        raise ShowError("BAD_CONTENT", "; ".join(problems), "fix the JSON and run render again")
    return {
        "title": content.get("title") or content["goal"],
        "goal": content["goal"],
        "now": {"doing": now["doing"], "blocked": now.get("blocked")},
        "done": done,
        "diagrams": diagrams,
        "decisions": decisions,
        **lists,
    }


def esc(text):
    return html.escape(str(text), quote=True)


def bullets(items, empty):
    if not items:
        return f'<p class="empty">{esc(empty)}</p>'
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def timeline(c):
    rows = []
    for step in c["done"]:
        status = step.get("status", "done")
        ref = f'<code class="ref">{esc(step["ref"])}</code>' if step.get("ref") else ""
        rows.append(
            f'<li class="t-{status}"><span class="dot"></span><div><span class="tag">{status}</span>'
            f"{esc(step['step'])}{ref}</div></li>"
        )
    state = "blocked" if c["now"]["blocked"] else "now"
    blocked = f'<div class="blocked">Blocked: {esc(c["now"]["blocked"])}</div>' if c["now"]["blocked"] else ""
    rows.append(
        f'<li class="t-{state}"><span class="dot"></span><div><span class="tag">{state}</span>'
        f"{esc(c['now']['doing'])}{blocked}</div></li>"
    )
    for item in c["next"]:
        rows.append(
            f'<li class="t-next"><span class="dot"></span><div><span class="tag">next</span>{esc(item)}</div></li>'
        )
    return '<ol class="timeline">' + "".join(rows) + "</ol>"


def mermaid_source(src):
    src = src.strip()
    return src if src.startswith("---") else ELK_CONFIG + src


def diagrams(c):
    if not c["diagrams"]:
        return ""
    cards = "".join(
        f'<figure class="card"><figcaption>{esc(d.get("title", ""))}</figcaption>'
        f'<pre class="mermaid">{esc(mermaid_source(d["mermaid"]))}</pre></figure>'
        for d in c["diagrams"]
    )
    return f'<section><h2>How it fits together</h2><div class="diagrams">{cards}</div></section>'


def decisions(c):
    if not c["decisions"]:
        return '<p class="empty">No judgment calls yet.</p>'
    rows = "".join(f"<tr><td>{esc(d['what'])}</td><td>{esc(d.get('why', ''))}</td></tr>" for d in c["decisions"])
    return f"<table><thead><tr><th>Decision</th><th>Why</th></tr></thead><tbody>{rows}</tbody></table>"


def build_page(c, sid, refresh):
    counts = {s: sum(1 for x in c["done"] if x.get("status", "done") == s) for s in STEP_STATUS}
    return Template(TEMPLATE.read_text()).substitute(
        title=esc(c["title"]),
        refresh='<meta http-equiv="refresh" content="30">' if refresh else "",
        updated=esc(dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
        session=esc(sid[:8]),
        status_class="blocked" if c["now"]["blocked"] else "working",
        status_text="Blocked" if c["now"]["blocked"] else "Working",
        now=esc(c["now"]["doing"]),
        goal=esc(c["goal"]),
        context=bullets(c["context"], "No extra context."),
        progress=f"{counts['done']} done, {counts['failed']} failed, {counts['retried']} retried, {len(c['next'])} to go",
        timeline=timeline(c),
        diagrams=diagrams(c),
        decisions=decisions(c),
        assumptions=bullets(c["assumptions"], "None written down."),
        warnings=bullets(c["warnings"], "Nothing guessed, skipped or broken."),
        warn_class="warn" if c["warnings"] else "",
    )


def write_atomic(path, text):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def snapshot(page):
    if not page.exists():
        return None
    taken = [
        int(m.group(1)) for p in page.parent.glob(page.stem + ".*.html") if (m := re.search(r"\.(\d+)\.html$", p.name))
    ]
    dest = page.with_name(f"{page.stem}.{max(taken, default=0) + 1}.html")
    shutil.copy2(page, dest)
    return dest


def render(content_path, sid, open_page):
    try:
        raw = json.loads(Path(content_path).read_text())
    except FileNotFoundError:
        raise ShowError("NO_CONTENT", f"{content_path} does not exist", "write the content JSON first") from None
    except json.JSONDecodeError as e:
        raise ShowError("BAD_JSON", f"{content_path}: {e}", "fix the JSON syntax") from None
    content = validate(raw)
    d = out_dir()
    d.mkdir(parents=True, exist_ok=True)
    page = d / f"{sid}.html"
    snapshot(page)
    write_atomic(d / f"{sid}.content.json", json.dumps(raw, indent=2))
    write_atomic(page, build_page(content, sid, refresh=(d / f"{sid}.watch.json").exists()))
    if open_page and shutil.which("open"):
        subprocess.run(["open", str(page)], check=False)
    return page


def watch(sid, every):
    if every < 1:
        raise ShowError("BAD_EVERY", f"--every must be 1 or more, got {every}", "pass --every 5")
    d = out_dir()
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{sid}.watch.json"
    write_atomic(path, json.dumps({"every": every, "turns": 0}))
    return path


def unwatch(sid):
    path = out_dir() / f"{sid}.watch.json"
    path.unlink(missing_ok=True)
    return path


def main(argv=None):
    p = argparse.ArgumentParser(prog="render.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("content")
    r.add_argument("--session")
    r.add_argument("--open", action="store_true")
    w = sub.add_parser("watch")
    w.add_argument("--every", type=int, required=True)
    w.add_argument("--session")
    u = sub.add_parser("unwatch")
    u.add_argument("--session")
    args = p.parse_args(argv)
    try:
        sid = session_id(args.session)
        if args.cmd == "render":
            print(render(args.content, sid, args.open))
        elif args.cmd == "watch":
            print(watch(sid, args.every))
        else:
            print(f"removed {unwatch(sid)}")
    except ShowError as e:
        print(e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
