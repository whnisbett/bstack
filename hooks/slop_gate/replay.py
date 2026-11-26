"""Replay the rule engine over a repo's Claude co-authored commits (read-only: git log, git show).

  replay.py run <repo> <out_dir> [--days 120] [--jobs 8]   flags.jsonl + commits.jsonl + holdout.json
  replay.py sample <out_dir>... --to <label_dir> --rules R1,R2 [--n 80]   random holdout flags per rule
  replay.py report <label_dir> <out_dir>...                              precision, Wilson bound, per commit
  replay.py check-labels <label_dir>                                     rerun the rules on every labeled commit

The holdout is a random third of commits, chosen and written before any rule tuning; flags from
one commit never land on both sides. Promotion bar, per rule (design "Rollout"): Wilson 95% lower
bound >= 0.60 on 50 labels and <= 0.3 findings per Claude commit. Whole-change rules (deleted
asserts, CI config) need full context and are measured live, so the replay skips them.
"""

import argparse
import json
import math
import random
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import slop_check  # noqa: E402  (sibling module, path set above)

REPLAY_RULES = tuple(r for r in slop_check.CATEGORY) + (
    "SLOP-FB-GETATTR",
    "SLOP-FB-OR-EMPTY",
    "SLOP-FB-HASATTR",
    "SLOP-FB-EXCEPT-DEFAULT",
    "SLOP-FB-ISINSTANCE-TYPED",
    "SLOP-FB-TS-NULLISH-EMPTY",
    "SLOP-FB-TS-EMPTY-CATCH",
    "SLOP-NC-DATE",
    "SLOP-NC-TICKET",
    "SLOP-NC-NAME",
    "SLOP-NC-BANNER",
    "SLOP-NC-AGENT",
    "SLOP-NC-HISTORY",
    "SLOP-GG-NOQA",
    "SLOP-GG-TYPE-IGNORE",
    "SLOP-GG-TS-IGNORE",
    "SLOP-GG-ESLINT-DISABLE",
    "SLOP-GG-SKIP",
)
LABELS_NEEDED = 50
BAR_LOWER = 0.60
BAR_PER_COMMIT = 0.3


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def default_ref(repo):
    """origin/main as the local clone already has it (no fetch), else HEAD."""
    for ref in ("origin/main", "origin/master", "main", "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", ref):
            return ref
    return "HEAD"


def claude_commits(repo, days, ref):
    out = (
        git(
            repo,
            "log",
            ref,
            "--no-merges",
            f"--since={days}.days",
            "-i",
            "--grep=Co-Authored-By: Claude",
            "--format=%H",
        )
        or ""
    )
    return out.split()


def one_commit(args):
    repo, sha, names = args
    files = (git(repo, "diff", "--name-only", f"{sha}^..{sha}") or "").split()
    if len(files) > slop_check.MAX_TURN_FILES:
        return sha, None, f"over_budget: {len(files)} files"
    try:
        found = slop_check.check(list(slop_check.diff_pairs(repo, sha + "^", sha)), names=names, repo=repo)
    except Exception as e:  # noqa: BLE001  (one bad commit must not stop a 3,000-commit replay)
        return sha, None, f"{type(e).__name__}: {e}"[:200]
    return sha, [asdict(f) for f in found if f.rule in REPLAY_RULES], None


def run(repo, out_dir, days, jobs, seed=20261126):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ref = default_ref(repo)
    shas = claude_commits(repo, days, ref)
    rng = random.Random(seed)
    holdout = set(rng.sample(shas, len(shas) // 3))
    (out / "holdout.json").write_text(json.dumps({"repo": repo, "ref": ref, "seed": seed, "commits": sorted(holdout)}))
    names = slop_check.repo_authors(repo)
    errors = 0
    with (
        ProcessPoolExecutor(jobs) as pool,
        open(out / "flags.jsonl", "w") as ff,
        open(out / "commits.jsonl", "w") as cf,
    ):
        for sha, found, err in pool.map(one_commit, [(repo, s, names) for s in shas], chunksize=4):
            cf.write(
                json.dumps({"sha": sha, "holdout": sha in holdout, "error": err, "flags": len(found or [])}) + "\n"
            )
            errors += bool(err)
            for f in found or []:
                ff.write(json.dumps({"repo": repo, "sha": sha, "holdout": sha in holdout, **f}) + "\n")
    print(f"{repo} {ref}: {len(shas)} Claude commits, {errors} errors, holdout {len(holdout)}")


def load(path):
    return [json.loads(line) for line in open(path)] if Path(path).exists() else []


def sample(out_dirs, label_dir, rules, n, per_commit_cap=3, seed=7):
    label_dir = Path(label_dir)
    label_dir.mkdir(parents=True, exist_ok=True)
    flags = [f for d in out_dirs for f in load(Path(d) / "flags.jsonl") if f["holdout"]]
    rng = random.Random(seed)
    for rule in rules:
        pool = [f for f in flags if f["rule"] == rule]
        rng.shuffle(pool)
        seen = Counter()
        capped = []
        for f in pool:
            seen[f["sha"]] += 1
            if seen[f["sha"]] <= per_commit_cap:
                capped.append(f)
        pool = capped
        path = label_dir / f"{rule}.jsonl"
        with open(path, "w") as fh:
            for f in pool[:n]:
                fh.write(json.dumps(f) + "\n")
        print(
            f"{rule}: {len(pool)} holdout flags (max {per_commit_cap} per commit), {min(n, len(pool))} queued in {path}"
        )


def wilson_lower(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - spread) / (1 + z * z / n)


def per_commit(out_dirs):
    """Average findings per Claude commit for each rule, over all replayed commits."""
    commits = sum(1 for d in out_dirs for c in load(Path(d) / "commits.jsonl") if not c["error"])
    counts = Counter(f["rule"] for d in out_dirs for f in load(Path(d) / "flags.jsonl"))
    return {r: counts[r] / commits for r in counts} if commits else {}, commits


def report(label_dir, out_dirs):
    rates, commits = per_commit(out_dirs)
    print(f"{commits} Claude commits replayed")
    print(f"{'rule':26} {'labels':>6} {'slop':>5} {'prec':>5} {'wilson':>6} {'/commit':>7}  verdict")
    for path in sorted(Path(label_dir).glob("*.jsonl")):
        rule = path.stem
        rows = [r for r in load(path) if r.get("label") in ("slop", "clean")][:LABELS_NEEDED]
        k = sum(r["label"] == "slop" for r in rows)
        lb = wilson_lower(k, len(rows))
        rate = rates.get(rule, 0.0)
        if len(rows) < LABELS_NEEDED:
            verdict = f"advisory (only {len(rows)} labels)"
        elif lb >= BAR_LOWER and rate <= BAR_PER_COMMIT:
            verdict = "promote"
        else:
            verdict = "advisory"
        prec = k / len(rows) if rows else 0.0
        print(f"{rule:26} {len(rows):6} {k:5} {prec:5.2f} {lb:6.2f} {rate:7.2f}  {verdict}")


def check_labels(label_dir, out=None):
    """Rerun the current rules on each labeled flag's commit. Slop labels must still fire.
    Returns the number of slop-labeled flags that no longer fire."""
    out = out or sys.stdout
    rows = [r for p in sorted(Path(label_dir).glob("*.jsonl")) for r in load(p) if r.get("label") in ("slop", "clean")]
    names = {}
    fired = {}
    for r in rows:
        key = (r["repo"], r["sha"])
        if key not in fired:
            names.setdefault(r["repo"], slop_check.repo_authors(r["repo"]))
            _sha, found, _err = one_commit((r["repo"], r["sha"], names[r["repo"]]))
            fired[key] = {(f["rule"], f["file"], f["line"]) for f in found or []}
    tally = Counter()
    lost = []
    for r in rows:
        still = (r["rule"], r["file"], r["line"]) in fired[(r["repo"], r["sha"])]
        tally[(r["rule"], r["label"], still)] += 1
        if r["label"] == "slop" and not still:
            lost.append(r)
    print(f"{'rule':26} {'slop kept':>9} {'slop lost':>9} {'clean silenced':>14} {'clean firing':>12}", file=out)
    for rule in sorted({r["rule"] for r in rows}):
        print(
            f"{rule:26} {tally[(rule, 'slop', True)]:9} {tally[(rule, 'slop', False)]:9} "
            f"{tally[(rule, 'clean', False)]:14} {tally[(rule, 'clean', True)]:12}",
            file=out,
        )
    for r in lost:
        print(f"LOST {r['rule']} {Path(r['repo']).name} {r['sha'][:9]} {r['file']}:{r['line']}", file=out)
    return len(lost)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("repo")
    r.add_argument("out_dir")
    r.add_argument("--days", type=int, default=120)
    r.add_argument("--jobs", type=int, default=8)
    s = sub.add_parser("sample")
    s.add_argument("out_dirs", nargs="+")
    s.add_argument("--to", required=True)
    s.add_argument("--rules", required=True, help="comma-separated rule IDs")
    s.add_argument("--n", type=int, default=80)
    c = sub.add_parser("check-labels")
    c.add_argument("label_dir")
    p = sub.add_parser("report")
    p.add_argument("label_dir")
    p.add_argument("out_dirs", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.repo, a.out_dir, a.days, a.jobs)
    elif a.cmd == "sample":
        sample(a.out_dirs, a.to, a.rules.split(","), a.n)
    elif a.cmd == "check-labels":
        sys.exit(1 if check_labels(a.label_dir) else 0)
    else:
        report(a.label_dir, a.out_dirs)


if __name__ == "__main__":
    main()
