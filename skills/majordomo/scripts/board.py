#!/usr/bin/env python3
"""majordomo's list is billy's Paradev task board: every task labelled `majordomo`.

  board.py add TITLE --kind K --source S --done-when D [--note N] [--jira KEY] [--priority P] [--waiting-on NAME]
  board.py set TASK [--state S] [--waiting-on NAME | --not-waiting] [--evidence E] [--note N] [--jira KEY]
                    [--agent NAME] [--priority P]
  board.py show                     what's left, as Markdown grouped by kind, plus what was done today
  board.py window | stamp [--at T]  read or set the time of the last scan (~/.bstack/majordomo/last-scan)

A task maps to a row this way:
  state     the status: next = Todo, now = In Progress, later = Backlog, done = Done, dropped = Canceled
  kind      label kind/<now|review|investigate|quick|build>
  waiting   label waiting-on/<name>; set also notes "waiting on <name> since <date>"
  jira      label jira/<KEY>, only for the asks billy chooses to track in Jira (Paradev lowercases labels)
  agent     label agent/<workspace> of a bot from agent.py; the board reads agents/<workspace>.md
  order     priority, then age
  details   `source:`, `done when:`, `note:` and `evidence:` lines at the top of the description
A task open 3 or more workdays and not waiting is flagged for a choice.
Errors start with a MAJORDOMO_ code and end with the fix. Overrides for tests: MAJORDOMO_HOME, PARADEV_BIN, MAJORDOMO_TODAY.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

LABEL = "majordomo"
KINDS = {
    "now": "Now",
    "review": "Reviews",
    "investigate": "Investigations",
    "quick": "Quick (under 15 min)",
    "build": "Build",
}
STATUS = {"next": "Todo", "now": "In Progress", "later": "Backlog", "done": "Done", "dropped": "Canceled"}
FIELDS = ["source", "done when", "note", "evidence"]
PRIORITIES = ["urgent", "high", "medium", "low", "none"]
TITLE_MAX = 60
FLAG_AFTER = 3
STUCK, WAITING, LATER = "Stuck (open 3+ workdays)", "Waiting on others", "Later"


class BoardError(Exception):
    pass


def home():
    return Path(os.environ.get("MAJORDOMO_HOME", Path.home() / ".bstack" / "majordomo"))


def today():
    return dt.date.fromisoformat(os.environ.get("MAJORDOMO_TODAY") or dt.date.today().isoformat())


def paradev(*args):
    cmd = [os.environ.get("PARADEV_BIN", "paradev"), *args, "--json"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise BoardError(
            f"MAJORDOMO_PARADEV: `{' '.join(cmd[:3])} ...` failed: {r.stderr.strip()[:300]}. Run `paradev auth whoami`."
        )
    out = json.loads(r.stdout or "null")
    return out.get("tasks", out) if isinstance(out, dict) and "tasks" in out else out


def statuses():
    by_name = {s["name"]: s["id"] for s in paradev("tasks", "statuses", "list")}
    missing = [n for n in STATUS.values() if n not in by_name]
    if missing:
        raise BoardError(f"MAJORDOMO_STATUSES: the board lacks statuses {missing}. Add them in Paradev.")
    return {state: by_name[name] for state, name in STATUS.items()}


def tasks():
    return [
        t
        for t in paradev("tasks", "list", "--tracker", "superset", "--labels", LABEL, "--limit", "500")
        if not t.get("deletedAt")
    ]


def find(ref):
    for t in tasks():
        if ref in (t["slug"], t["id"]):
            return t
    raise BoardError(f"MAJORDOMO_NO_TASK: no majordomo task {ref}. `board.py show` lists them.")


def details(t):
    d, rest = {}, []
    for line in (t.get("description") or "").splitlines():
        key, sep, value = line.partition(": ")
        if sep and key in FIELDS and key not in d and not rest:
            d[key] = value
        else:
            rest.append(line)
    return d, "\n".join(rest).strip()


def description(d, rest):
    head = "\n".join(f"{k}: {d[k]}" for k in FIELDS if d.get(k))
    return head + ("\n\n" + rest if rest else "")


def label(t, prefix):
    return next((x.split("/", 1)[1] for x in t.get("labels") or [] if x.startswith(prefix + "/")), "")


def relabel(labels, prefix, value):
    kept = [x for x in labels if not x.startswith(prefix + "/")]
    return kept + ([f"{prefix}/{value}"] if value else [])


def state_of(t, ids):
    return next((s for s, i in ids.items() if i == t["statusId"]), "next")


def workdays_open(t):
    start = dt.date.fromisoformat(t["createdAt"][:10])
    return sum((start + dt.timedelta(n)).weekday() < 5 for n in range(1, (today() - start).days + 1))


def check_title(title):
    if len(title) > TITLE_MAX:
        raise BoardError(
            f"MAJORDOMO_LONG_TITLE: title is {len(title)} characters. Cut it to {TITLE_MAX} and move the rest to --note."
        )


def add(a):
    check_title(a.title)
    if a.kind not in KINDS:
        raise BoardError(f"MAJORDOMO_BAD_KIND: kind '{a.kind}'. Use one of {', '.join(KINDS)}.")
    ids = statuses()
    for t in tasks():
        if t["title"] == a.title and state_of(t, ids) not in ("done", "dropped"):
            print(f"{t['slug']} exists")
            return
    note = a.note or ""
    labels = [LABEL, f"kind/{a.kind}"] + ([f"jira/{a.jira}"] if a.jira else [])
    if a.waiting_on:
        labels.append(f"waiting-on/{a.waiting_on.lower()}")
        note = "; ".join(x for x in [note, f"waiting on {a.waiting_on} since {today().isoformat()}"] if x)
    d = {"source": a.source, "done when": a.done_when, "note": note}
    t = paradev(
        "tasks",
        "create",
        "--tracker",
        "superset",
        "--title",
        a.title,
        "--description",
        description(d, ""),
        "--status-id",
        ids["next"],
        "--priority",
        a.priority,
        "--labels",
        ",".join(labels),
    )
    print(t["slug"])


def set_(a):
    ids = statuses()
    t = find(a.task)
    d, rest = details(t)
    labels = list(t.get("labels") or [])
    args = []
    if a.state:
        args += ["--status-id", ids[a.state]]
    if a.waiting_on:
        labels = relabel(labels, "waiting-on", a.waiting_on.lower())
        d["note"] = "; ".join(x for x in [d.get("note"), f"waiting on {a.waiting_on} since {today().isoformat()}"] if x)
    if a.not_waiting:
        labels = relabel(labels, "waiting-on", "")
    for prefix, value in (("jira", a.jira), ("agent", a.agent)):
        if value:
            labels = relabel(labels, prefix, value)
    if a.note:
        d["note"] = a.note
    if a.evidence:
        d["evidence"] = f"{a.evidence} ({today().isoformat()})"
    if a.priority:
        args += ["--priority", a.priority]
    paradev(
        "tasks",
        "update",
        t["slug"],
        "--tracker",
        "superset",
        "--description",
        description(d, rest),
        "--labels",
        ",".join(labels),
        *args,
    )
    print(t["slug"])


def agent_status(t):
    name = label(t, "agent")
    if not name:
        return ""
    result = home() / "agents" / f"{name}.md"
    if result.exists():
        lines = result.read_text().strip().splitlines()
        return f" · **ready:** {lines[0] if lines else name}"
    return f" · agent running ({name})"


def show(_):
    ids = statuses()
    rows = [(t, state_of(t, ids)) for t in tasks()]
    left = [(t, s) for t, s in rows if s in ("now", "next", "later")]
    left.sort(key=lambda r: (PRIORITIES.index(r[0].get("priority") or "none"), r[0]["createdAt"]))
    done = [t for t, s in rows if s == "done" and (t.get("completedAt") or "")[:10] == today().isoformat()]

    def group(t, s):
        if label(t, "waiting-on"):
            return WAITING
        if s == "later":
            return LATER
        if s == "now":
            return KINDS["now"]
        if workdays_open(t) >= FLAG_AFTER and label(t, "kind") == "build":
            return STUCK
        return KINDS.get(label(t, "kind"), KINDS["quick"])

    waiting = sum(group(t, s) == WAITING for t, s in left)
    ready = sum(" **ready:**" in agent_status(t) for t, _ in left)
    counts = [
        f"{len(left) - waiting} left",
        f"{waiting} waiting",
        f"{ready} ready from agents",
        f"{len(done)} done today",
    ]
    print(f"**{today().strftime('%a %-d %b')} · " + " · ".join(c for c in counts if not c.startswith("0 ")) + "**")
    for name in [*KINDS.values(), STUCK, WAITING, LATER]:
        members = [(t, s) for t, s in left if group(t, s) == name]
        if not members:
            continue
        print(f"\n**{name}**\n")
        for t, _ in members:
            d, _ = details(t)
            key = label(t, "jira").upper()
            jira = f" · {key}" if key and key not in t["title"].upper() else ""
            flag = " ⚑" if name != WAITING and workdays_open(t) >= FLAG_AFTER else ""
            note = f" · {d['note']}" if name == WAITING and d.get("note") else ""
            print(f"- {t['slug']} {t['title']}{jira}{flag}{note}{agent_status(t)}")
    if done:
        print("\n**Done today**\n")
        for t in done:
            print(f"- ~~{t['title']}~~")


def window(_):
    f = home() / "last-scan"
    print(f"Scan since: {f.read_text().strip() if f.exists() else 'none'}")


def stamp(a):
    home().mkdir(parents=True, exist_ok=True)
    (home() / "last-scan").write_text(a.at + "\n")
    print(f"Last scan: {a.at}")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("title")
    p.add_argument("--kind", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--done-when", required=True)
    p.add_argument("--note")
    p.add_argument("--jira")
    p.add_argument("--priority", default="none", choices=PRIORITIES)
    p.add_argument("--waiting-on")
    p = sub.add_parser("set")
    p.add_argument("task")
    p.add_argument("--state", choices=list(STATUS))
    w = p.add_mutually_exclusive_group()
    w.add_argument("--waiting-on")
    w.add_argument("--not-waiting", action="store_true")
    p.add_argument("--evidence")
    p.add_argument("--note")
    p.add_argument("--jira")
    p.add_argument("--agent")
    p.add_argument("--priority", choices=PRIORITIES)
    sub.add_parser("show")
    sub.add_parser("window")
    p = sub.add_parser("stamp")
    p.add_argument("--at", default=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"))
    a = ap.parse_args(argv)
    try:
        {"add": add, "set": set_, "show": show, "window": window, "stamp": stamp}[a.cmd](a)
    except BoardError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
