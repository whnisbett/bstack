#!/usr/bin/env python3
"""Deterministic closeout scan of a Paradev/Superset session workspace.

Usage: scan.py <session-root>

Prints JSON: session files worth looking at, where identical copies already
exist, which durable files still reference the session path, and git state.
Read-only; never writes or deletes anything.
"""

import hashlib
import json
import os
import subprocess
import sys

DURABLE_ROOTS = [
    "~/.chief-of-staff",
    "~/.gstack/projects",
    "~/Projects/documentation",
    "~/Projects/billy-cookbook",
    "~/Projects/experiments",
    "~/.dotfiles",
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".gstack"}
SKIP_FILES = {".DS_Store"}
MAX_HASH_BYTES = 50 * 1024 * 1024


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def session_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name in SKIP_FILES:
                continue
            p = os.path.join(dirpath, name)
            if os.path.islink(p) or os.path.getsize(p) > MAX_HASH_BYTES:
                continue
            out.append(
                {
                    "path": p,
                    "rel": os.path.relpath(p, root),
                    "bytes": os.path.getsize(p),
                    "sha256": sha256(p),
                }
            )
    return out


def durable_hashes():
    index = {}
    for raw in DURABLE_ROOTS:
        root = os.path.expanduser(raw)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                if name in SKIP_FILES:
                    continue
                p = os.path.join(dirpath, name)
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                if os.path.getsize(p) > MAX_HASH_BYTES:
                    continue
                index.setdefault(sha256(p), []).append(p)
    return index


def path_references(session_root):
    """Durable files that mention the session path (by absolute or ~-form)."""
    needles = [session_root, session_root.replace(os.path.expanduser("~"), "~", 1)]
    hits = []
    for raw in DURABLE_ROOTS:
        root = os.path.expanduser(raw)
        if not os.path.isdir(root):
            continue
        for needle in needles:
            r = subprocess.run(
                ["grep", "-rIl", "--exclude-dir=.git", "--exclude-dir=node_modules", needle, root],
                capture_output=True,
                text=True,
                check=False,
            )
            for line in r.stdout.splitlines():
                if line and line not in hits:
                    hits.append(line)
    return hits


def git_state(root):
    def run(*args):
        return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=False)

    if run("rev-parse", "--git-dir").returncode != 0:
        return {"is_repo": False}
    status = run("status", "--porcelain").stdout.splitlines()
    remotes = run("remote").stdout.split()
    unpushed = []
    if remotes:
        unpushed = run("log", "--branches", "--not", "--remotes", "--oneline").stdout.splitlines()
    local_commits = run("log", "--oneline").stdout.splitlines()
    return {
        "is_repo": True,
        "dirty_files": status,
        "remotes": remotes,
        "unpushed_commits": unpushed if remotes else local_commits,
        "no_remote": not remotes,
    }


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print("usage: scan.py <session-root> (must be an existing directory)", file=sys.stderr)
        raise SystemExit(2)
    root = os.path.realpath(sys.argv[1])
    durable = durable_hashes()
    files = []
    for f in session_files(root):
        copies = durable.get(f["sha256"], [])
        f["durable_copies"] = copies
        f["orphan"] = not copies
        files.append(f)
    print(
        json.dumps(
            {
                "session_root": root,
                "files": files,
                "orphans": [f["rel"] for f in files if f["orphan"]],
                "references_to_session_path": path_references(root),
                "git": git_state(root),
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
