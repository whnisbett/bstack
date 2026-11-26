"""Append a note to a Paradev tracker task, or close it. Reads first, fails before writing.

python3 tickets.py note BILLY-NN "YYYY-MM-DD billy: text"
python3 tickets.py done BILLY-NN "YYYY-MM-DD keats: evidence"   (also drops mode labels)
"""

import json
import subprocess
import sys

S = "/Users/billy/.paradev/bin/superset"
DONE = "de1a6663-ac76-4f37-bf00-3bf3e8fb3097"
MODES = {"cos:today", "delegate", "do-now", "needs-decision", "needs-input", "waiting"}


def run(args):
    return json.loads(
        subprocess.run(
            [S, "tasks", *args, "--tracker", "superset", "--json"], capture_output=True, text=True, check=True
        ).stdout
    )


op, slug, note = sys.argv[1:4]
d = run(["get", slug])
assert d.get("description") is not None and d.get("labels") is not None
args = ["update", slug, "--description", d["description"] + "\n\n" + note]
if op == "done":
    args += ["--status-id", DONE, "--labels", ",".join(label for label in d["labels"] if label not in MODES)]
run(args)
r = run(["get", slug])
print(slug, r["statusId"] == DONE, r["labels"], len(r["description"]) > len(d["description"]))
