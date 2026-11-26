"""Hand-label slop-gate output.

  slop_label.py spike <tasks_dir>          ask the paired yes/no question for each task and arm
  slop_label.py spike-report <tasks_dir>   count yeses and print the decision (design Next Steps 3)
  slop_label.py replay <label_dir> [check] label replay flags slop / clean / unsure, 50 per check

Replay input: <label_dir>/<check>.jsonl from `replay.py sample`. The label is written into the
row. `unsure` rows are kept but don't count, so the next row in the queue replaces them.

Spike input: <tasks_dir>/<id>/label_item.json with keys correction, arms {critic, control}.
Labels are appended to <tasks_dir>/labels.jsonl; a task and arm already labeled is skipped.
"""

import argparse
import json
import random
import subprocess
import sys
import time
from pathlib import Path

REPLAY_NEEDED = 50
CONTEXT = 6

QUESTION = "Does this output cover the thing you later corrected? [y/n/q] "


def load_labels(path):
    if not path.exists():
        return {}
    labels = {}
    for line in path.open():
        d = json.loads(line)
        labels[(d["task"], d["arm"])] = d["label"]
    return labels


def items(tasks_dir):
    for p in sorted(tasks_dir.glob("*/label_item.json")):
        yield p.parent.name, json.loads(p.read_text())


def ask(prompt, read=input):
    while True:
        a = read(prompt).strip().lower()
        if a in ("y", "n", "q"):
            return a


def spike(tasks_dir, read=input, out=sys.stdout, seed=None):
    labels_path = tasks_dir / "labels.jsonl"
    done = load_labels(labels_path)
    rng = random.Random(seed)
    todo = [(t, item) for t, item in items(tasks_dir) if any((t, arm) not in done for arm in item["arms"])]
    print(f"{len(todo)} tasks to label", file=out)
    for n, (task, item) in enumerate(todo, 1):
        arms = [a for a in item["arms"] if (task, a) not in done]
        rng.shuffle(arms)
        print(f"\n=== {n}/{len(todo)} {task}\nYou later corrected:\n  {item['correction']}", file=out)
        for arm in arms:
            print(f"\n--- output {arm} ---\n{item['arms'][arm]}\n", file=out)
            a = ask(QUESTION, read)
            if a == "q":
                return
            with labels_path.open("a") as f:
                f.write(
                    json.dumps(
                        {
                            "task": task,
                            "arm": arm,
                            "label": "yes" if a == "y" else "no",
                            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        }
                    )
                    + "\n"
                )


def decide(labels, n_tasks):
    yes = {arm: sum(1 for (_, a), v in labels.items() if a == arm and v == "yes") for arm in ("critic", "control")}
    bar = -(-n_tasks // 2)
    if yes["critic"] < bar:
        verdict = "drop critic"
    elif yes["control"] >= yes["critic"]:
        verdict = "separate scope-agreement plan"
    else:
        verdict = "keep critic"
    return yes, bar, verdict


def spike_report(tasks_dir, out=sys.stdout):
    labels = load_labels(tasks_dir / "labels.jsonl")
    n_tasks = sum(1 for _ in items(tasks_dir))
    missing = sum(1 for t, item in items(tasks_dir) for arm in item["arms"] if (t, arm) not in labels)
    yes, bar, verdict = decide(labels, n_tasks)
    print(f"tasks {n_tasks}, unlabeled answers {missing}", file=out)
    print(f"critic yes {yes['critic']}/{n_tasks} (bar {bar}), control yes {yes['control']}/{n_tasks}", file=out)
    print(f"decision: {verdict}" + (" (incomplete labels)" if missing else ""), file=out)
    return verdict


def flag_context(row):
    """The flagged line with CONTEXT lines either side, read from the commit (git show)."""
    if not row.get("line"):
        return f"  {row['file']} (whole-change finding)"
    r = subprocess.run(
        ["git", "-C", row["repo"], "show", f"{row['sha']}:{row['file']}"], capture_output=True, text=True
    )
    lines = r.stdout.splitlines()
    lo, hi = max(0, row["line"] - 1 - CONTEXT), min(len(lines), row["line"] + CONTEXT)
    return "\n".join(f"{'>>' if i + 1 == row['line'] else '  '} {i + 1:5} {lines[i]}" for i in range(lo, hi))


def replay(label_dir, only=None, read=input, out=sys.stdout):
    for path in sorted(Path(label_dir).glob("*.jsonl")):
        check = path.stem
        if only and check != only:
            continue
        rows = [json.loads(line) for line in path.open()]
        for i, row in enumerate(rows):
            counted = sum(r.get("label") in ("slop", "clean") for r in rows)
            if counted >= REPLAY_NEEDED:
                break
            if row.get("label"):
                continue
            print(
                f"\n=== {check} {counted}/{REPLAY_NEEDED}  {row['rule']}  {Path(row['repo']).name} "
                f"{row['sha'][:9]} {row['file']}:{row['line']}\n{flag_context(row)}",
                file=out,
            )
            a = ""
            while a not in ("s", "c", "u", "q"):
                a = read("slop / clean / unsure / quit [s/c/u/q] ").strip().lower()
            if a == "q":
                return
            row["label"] = {"s": "slop", "c": "clean", "u": "unsure"}[a]
            row["labeled_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            rows[i] = row
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("spike", "spike-report", "replay"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("check", nargs="?")
    a = ap.parse_args(argv)
    if a.mode == "spike":
        spike(a.dir)
    elif a.mode == "spike-report":
        spike_report(a.dir)
    else:
        replay(a.dir, a.check)


if __name__ == "__main__":
    main()
