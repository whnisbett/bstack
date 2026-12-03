#!/usr/bin/env python3
"""majordomo's day file: one Markdown table per day in ~/.bstack/majordomo/YYYY-MM-DD.md.

  day.py start [--date D]          create today's file, carrying unfinished rows from the latest earlier day
  day.py board [--date D]          print what's left today, as Markdown grouped by kind
  day.py stamp [--date D] [--at T] set "Last scan" to now (or T, YYYY-MM-DDTHH:MM)

Rows are in billy's order. state is one of next, later, waiting, done, dropped. next and later rows carry
to the next day with rolled + 1; waiting rows (blocked on someone else, who and since in note) carry with
rolled unchanged; done and dropped rows stay behind. A row needs attention at rolled >= 3.
kind is one of now, review, quick, build, investigate and picks the row's group on the board. item is the
short title the board prints, at most 50 characters; context goes in note.
agent names the Paradev workspace of a bot majordomo launched for the row (scripts/agent.py). The board
shows it as running until agent.py done writes agents/<agent>.md, then as ready with that file's first line.
Errors start with a MAJORDOMO_ code and end with the fix.
Override for tests: MAJORDOMO_HOME.
"""

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

COLUMNS = ["state", "kind", "item", "ticket", "source", "done when", "rolled", "note", "evidence", "agent"]
STATES = ("next", "later", "waiting", "done", "dropped")
CARRIES = ("next", "later", "waiting")
GROUPS = {
    "now": "Now",
    "review": "Reviews",
    "investigate": "Investigations",
    "quick": "Quick (under 15 min)",
    "build": "Build",
}
WAITING = "Waiting on others"
LATER = "Later (moves to tomorrow)"
STUCK = "Stuck (rolled 3+)"
ITEM_MAX = 50
FLAG_AT = 3
CELL_SPLIT = re.compile(r"(?<!\\)\|")


class DayError(Exception):
    pass


def home():
    return Path(os.environ.get("MAJORDOMO_HOME", Path.home() / ".bstack" / "majordomo"))


def day_path(day):
    return home() / f"{day.isoformat()}.md"


def parse(path):
    text = path.read_text()
    m = re.search(r"^Last scan: (.+)$", text, re.M)
    if not m:
        raise DayError(f'MAJORDOMO_NO_STAMP: {path} has no "Last scan:" line. Add "Last scan: none" under the title.')
    rows = []
    lines = [line for line in text.splitlines() if line.startswith("|")]
    if not lines:
        return m.group(1).strip(), rows
    header = [c.strip() for c in CELL_SPLIT.split(lines[0].strip().strip("|"))]
    legacy = header == COLUMNS[:-1]
    if legacy:
        header = COLUMNS
    if header != COLUMNS:
        raise DayError(f"MAJORDOMO_BAD_HEADER: {path} columns are {header}. Use: | {' | '.join(COLUMNS)} |")
    for n, line in enumerate(lines[2:], start=3):
        cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))] + ([""] if legacy else [])
        if len(cells) != len(COLUMNS):
            raise DayError(f"MAJORDOMO_BAD_ROW: {path} table line {n} has {len(cells)} cells, needs {len(COLUMNS)}.")
        row = dict(zip(COLUMNS, cells))
        if row["state"] not in STATES:
            raise DayError(
                f"MAJORDOMO_BAD_STATE: {path} table line {n} state '{row['state']}'. Use one of {', '.join(STATES)}."
            )
        if row["kind"] not in GROUPS:
            raise DayError(
                f"MAJORDOMO_BAD_KIND: {path} table line {n} kind '{row['kind']}'. Use one of {', '.join(GROUPS)}."
            )
        if len(row["item"]) > ITEM_MAX:
            raise DayError(
                f"MAJORDOMO_LONG_ITEM: {path} table line {n} item is {len(row['item'])} characters. "
                f"Cut it to {ITEM_MAX} and move the rest to note."
            )
        if not row["rolled"].isdigit():
            raise DayError(f"MAJORDOMO_BAD_ROLLED: {path} table line {n} rolled '{row['rolled']}'. Use a whole number.")
        row["rolled"] = int(row["rolled"])
        rows.append(row)
    return m.group(1).strip(), rows


def render(day, last_scan, rows):
    out = [f"# majordomo {day.isoformat()}", "", f"Last scan: {last_scan}", ""]
    out.append("| " + " | ".join(COLUMNS) + " |")
    out.append("|" + "---|" * len(COLUMNS))
    for r in rows:
        out.append("|" + "|".join(f" {r[c]} " if str(r[c]) else " " for c in COLUMNS) + "|")
    return "\n".join(out) + "\n"


def latest_before(day):
    earlier = sorted(p for p in home().glob("????-??-??.md") if p.stem < day.isoformat())
    return earlier[-1] if earlier else None


def start(day):
    path = day_path(day)
    if path.exists():
        last_scan, rows = parse(path)
        print(f"{path} exists. Scan since: {last_scan}")
        return
    prev = latest_before(day)
    last_scan, carried = "none", []
    if prev:
        last_scan, prev_rows = parse(prev)
        for r in prev_rows:
            if r["state"] == "waiting":
                carried.append({**r, "source": "carried", "evidence": ""})
            elif r["state"] in CARRIES:
                carried.append({**r, "state": "next", "source": "carried", "rolled": r["rolled"] + 1, "evidence": ""})
    home().mkdir(parents=True, exist_ok=True)
    path.write_text(render(day, last_scan, carried))
    print(f"{path} created. Scan since: {last_scan}")
    print(f"Carried {len(carried)} from {prev.stem if prev else 'nothing'}.")
    for r in carried:
        if r["rolled"] >= FLAG_AT and r["state"] != "waiting":
            print(f"  needs a choice: {r['ticket'] or '-'} {r['item']} (rolled {r['rolled']})")


def stamp(day, at):
    path = day_path(day)
    if not path.exists():
        raise DayError(f"MAJORDOMO_NO_DAY: {path} doesn't exist. Run day.py start first.")
    _, rows = parse(path)
    path.write_text(render(day, at, rows))
    print(f"Last scan: {at}")


def agent_status(r):
    if not r["agent"]:
        return ""
    result = home() / "agents" / f"{r['agent']}.md"
    if result.exists():
        first = result.read_text().strip().splitlines()
        return f" · **ready:** {first[0] if first else r['agent']}"
    return f" · agent running ({r['agent']})"


def group(r):
    if r["state"] == "waiting":
        return WAITING
    if r["state"] == "later":
        return LATER
    if r["rolled"] >= FLAG_AT and r["kind"] == "build":
        return STUCK
    return GROUPS[r["kind"]]


def board(day):
    path = day_path(day)
    if not path.exists():
        raise DayError(f"MAJORDOMO_NO_DAY: no plan for {day.isoformat()}. Run /majordomo to make one.")
    _, rows = parse(path)
    left = [r for r in rows if r["state"] in CARRIES]
    done = [r for r in rows if r["state"] == "done"]
    waiting = sum(r["state"] == "waiting" for r in left)
    ready = sum(" **ready:**" in agent_status(r) for r in left)
    counts = [f"{len(left) - waiting} left", f"{waiting} waiting", f"{ready} ready from agents", f"{len(done)} done"]
    print(f"**{day.strftime('%a %-d %b')} · " + " · ".join(c for c in counts if not c.startswith("0 ")) + "**")
    n = 0
    for name in [*GROUPS.values(), STUCK, WAITING, LATER]:
        members = [r for r in left if group(r) == name]
        if not members:
            continue
        print(f"\n**{name}**\n")
        for r in members:
            n += 1
            ticket = f" · {r['ticket']}" if r["ticket"] not in ("", "—") and r["ticket"] not in r["item"] else ""
            flag = " ⚑" if r["rolled"] >= FLAG_AT and r["state"] != "waiting" else ""
            note = f" · {r['note']}" if r["state"] == "waiting" and r["note"] else ""
            print(f"{n}. {r['item']}{ticket}{flag}{note}{agent_status(r)}")
    if done:
        print("\n**Done**\n")
        for r in done:
            print(f"- ~~{r['item']}~~")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["start", "board", "stamp"])
    ap.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--at", default=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"))
    a = ap.parse_args(argv)
    try:
        {"start": lambda: start(a.date), "board": lambda: board(a.date), "stamp": lambda: stamp(a.date, a.at)}[a.cmd]()
    except DayError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
