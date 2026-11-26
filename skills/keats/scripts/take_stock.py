#!/usr/bin/env python3
"""Print billy's open Superset tasks grouped by status, with the labels the chief of staff reads.

Usage: take_stock.py [--since YYYY-MM-DD] [--json]
--since marks tasks updated on or after that date with '*'.
"""

import argparse
import json
import os
import subprocess

SUPERSET = os.path.expanduser("~/.paradev/bin/superset")
OPEN_ORDER = ["In Progress", "In Review", "Todo", "Backlog"]


def superset_json(*args):
    out = subprocess.run(
        [SUPERSET, *args, "--tracker", "superset", "--json"], capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out)


def label_value(labels, prefix):
    hits = [label.split(":", 1)[1] for label in labels if label.startswith(prefix + ":")]
    return ",".join(hits)


def summarize(task, status_name, since):
    labels = task.get("labels") or []
    updated = (task.get("updatedAt") or "")[:10]
    return {
        "slug": task["slug"],
        "status": status_name,
        "priority": task.get("priority"),
        "title": task["title"],
        "due": (task.get("dueDate") or "")[:10],
        "updated": updated,
        "changed_since": bool(since) and updated >= since,
        "cos_today": "cos:today" in labels,
        "mode": next(
            (m for m in ["delegate", "do-now", "needs-decision", "needs-input", "waiting"] if m in labels), ""
        ),
        "rolled": label_value(labels, "rolled"),
        "waited_on_by": label_value(labels, "waited-on-by"),
        "waiting_on": label_value(labels, "waiting-on"),
        "labels": labels,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    statuses = {s["id"]: s["name"] for s in superset_json("tasks", "statuses", "list")}
    rows = [
        summarize(t, statuses.get(t["statusId"], "?"), args.since)
        for t in superset_json("tasks", "list", "--limit", "500")
        if statuses.get(t["statusId"]) in OPEN_ORDER
    ]
    rows.sort(key=lambda r: (OPEN_ORDER.index(r["status"]), r["slug"]))

    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for status in OPEN_ORDER:
        group = [r for r in rows if r["status"] == status]
        print(f"\n## {status} ({len(group)})")
        for r in group:
            flags = " ".join(
                filter(
                    None,
                    [
                        "*" if r["changed_since"] else "",
                        f"[{r['priority']}]" if r["priority"] in ("urgent", "high") else "",
                        "today" if r["cos_today"] else "",
                        r["mode"],
                        f"rolled:{r['rolled']}" if r["rolled"] else "",
                        f"waited-on-by:{r['waited_on_by']}" if r["waited_on_by"] else "",
                        f"waiting-on:{r['waiting_on']}" if r["waiting_on"] else "",
                        f"due {r['due']}" if r["due"] else "",
                    ],
                )
            )
            print(f"- {r['slug']} {r['title']}  {flags}")


if __name__ == "__main__":
    main()
