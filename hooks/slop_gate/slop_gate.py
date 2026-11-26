#!/usr/bin/env python3
"""Slop-gate hooks and operator commands.

Hooks (hook JSON on stdin): prompt | pre | post | stop | session-end
Operator: doctor | status | explain <ID|hash>

Every check runs in the mode config.toml gives it (advisory by default: log, exit 0).
Blocking findings exit 2 at Stop with a short message, at most 2 re-entries per turn.
SLOP_GATE=off or SLOP_GATE_NESTED=1 turns every hook into a no-op. Data lives in
$SLOP_GATE_HOME (default ~/.bstack/slop-gate). Spec: design doc "Recommended Approach".
"""

import fcntl
import json
import os
import re
import subprocess
import sys
import time
import tomllib
import traceback
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import slop_check  # noqa: E402  (sibling module, path set above)

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
MAX_FILE = 1_000_000
MAX_FILES = slop_check.MAX_TURN_FILES
MAX_BYTES = 5_000_000
DEADLINE_S = 20
MAX_REENTRIES = 2
MAX_MESSAGE = 5
PROMPT_CHARS = 8000
STATE_TTL_S = 7 * 86400
SCHEMA_VERSION = 1
JUSTIFY = re.compile(r"slop-justify:\s*(S\d+)\s+(\S.*)", re.I)
SECRET_CONTENT = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bsk-[A-Za-z0-9_-]{20,}")
SECRET_TEXT = re.compile(r"((?:key|token|secret|password)\w*\s*[=:]\s*)\S+|\b[A-Za-z0-9+/_-]{32,}\b", re.I)
RULE_NAMES = {
    "F401": "unused import",
    "F841": "unused local variable",
    "ARG001": "unused function argument",
    "ARG002": "unused method argument",
    "BLE001": "broad except",
    "S110": "except-pass",
    "S112": "except-continue",
    "RUF100": "unused noqa",
    "SLOP-FB-GETATTR": "getattr with a default",
    "SLOP-FB-OR-EMPTY": "`or {}`/`or []` fallback",
    "SLOP-FB-HASATTR": "hasattr probe",
    "SLOP-FB-EXCEPT-DEFAULT": "except that returns a default",
    "SLOP-FB-ISINSTANCE-TYPED": "isinstance on a parameter its type hint already fixes",
    "SLOP-FB-TS-NULLISH-EMPTY": "`?? {}`/`?? []` fallback",
    "SLOP-FB-TS-EMPTY-CATCH": "empty catch",
    "SLOP-NC-DATE": "date in a comment",
    "SLOP-NC-TICKET": "ticket ID in a comment",
    "SLOP-NC-NAME": "person's name in a comment",
    "SLOP-NC-BANNER": "banner comment",
    "SLOP-NC-AGENT": "agent note in a comment",
    "SLOP-NC-HISTORY": "change history in a comment",
    "SLOP-GG-NOQA": "noqa without a reason",
    "SLOP-GG-TYPE-IGNORE": "type: ignore without a reason",
    "SLOP-GG-TS-IGNORE": "@ts-ignore without a reason",
    "SLOP-GG-ESLINT-DISABLE": "eslint-disable without a reason",
    "SLOP-GG-SKIP": "skipped test",
    "SLOP-GG-DELETED-ASSERT": "deleted asserts",
    "SLOP-GG-CI-CONFIG": "CI or coverage config change",
}
DEFAULT_CONFIG = """# slop-gate config. Modes: advisory | blocking | off. Promotion and demotion are edits here.
[checks]
default = "advisory"
# "F401" = "blocking"

[names]
roster = []

[skip]
repos = []

[critic]
daily_runs = 40
"""


def home():
    return Path(os.environ.get("SLOP_GATE_HOME", Path.home() / ".bstack/slop-gate"))


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def config():
    path = home() / "config.toml"
    if not path.exists():
        return tomllib.loads(DEFAULT_CONFIG)
    return tomllib.loads(path.read_text())


def mode_of(cfg, rule):
    checks = cfg.get("checks", {})
    return checks.get(rule, checks.get("default", "advisory"))


def log(event):
    home().mkdir(parents=True, exist_ok=True)
    with open(home() / "findings.jsonl", "a") as f:
        f.write(json.dumps({"ts": now(), **event}) + "\n")


def log_error(where):
    d = home() / "errors"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.txt"
    path.write_text(f"{where}\n{traceback.format_exc()}")
    log({"event": "gate_error", "where": where, "trace": str(path)})
    return path


# ---------- session state ----------


def state_path(sid):
    return home() / "state" / f"{re.sub(r'[^A-Za-z0-9_-]', '_', sid)}.json"


def empty_state():
    return {
        "schema_version": SCHEMA_VERSION,
        "turn_id": 0,
        "prompts": [],
        "bases": {},
        "touched": [],
        "critic_touched": [],
        "reentries": 0,
        "short_ids": {},
        "next_id": 1,
        "justified": {},
        "reported": [],
        "open": [],
        "notices": [],
    }


@contextmanager
def session_state(sid):
    """Locked read-modify-write of one session's state file (flock, temp file, os.replace)."""
    path = state_path(sid)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(path.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(path.read_text()) if path.exists() else empty_state()
        yield state
        tmp = path.with_suffix(f".tmp{os.getpid()}")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(state, f)
        os.replace(tmp, path)


# ---------- hooks ----------


def hook_prompt(inp):
    with session_state(inp["session_id"]) as s:
        s["turn_id"] += 1
        s.update(bases={}, touched=[], reentries=0, reported=[], open=[])
        s["prompts"].append(inp.get("prompt", ""))
        while sum(map(len, s["prompts"])) > PROMPT_CHARS and len(s["prompts"]) > 1:
            s["prompts"].pop(0)
    return 0


def edit_path(inp):
    if inp.get("tool_name") not in EDIT_TOOLS:
        return None
    ti = inp.get("tool_input") or {}
    p = ti.get("file_path") or ti.get("notebook_path")
    return str(Path(inp.get("cwd") or ".", p)) if p else None


def capture(path):
    """Base content of a file, or None when it does not exist. Raises ValueError when it must be skipped."""
    p = Path(path)
    if slop_check.SECRET_PATH.search(path):
        raise ValueError("secret_path")
    if not p.exists():
        return None
    if p.stat().st_size > MAX_FILE:
        raise ValueError("file_too_large")
    text = p.read_text(errors="replace")
    if SECRET_CONTENT.search(text):
        raise ValueError("secret_content")
    return text


def hook_pre(inp):
    path = edit_path(inp)
    if not path:
        return 0
    with session_state(inp["session_id"]) as s:
        if path in s["bases"]:
            return 0
        try:
            s["bases"][path] = {"text": capture(path)}
        except ValueError as e:
            s["bases"][path] = {"skip": str(e)}
            log({"event": "gate_skip", "reason": str(e), "session_id": inp["session_id"]})
    return 0


def hook_post(inp):
    path = edit_path(inp)
    if not path:
        return 0
    with session_state(inp["session_id"]) as s:
        for key in ("touched", "critic_touched"):
            if path not in s[key]:
                s[key].append(path)
    return 0


def last_assistant(inp):
    """(text, model) of Claude's last message: the hook input when it has it, else the transcript tail."""
    path = inp.get("transcript_path")
    if isinstance(inp.get("last_assistant_message"), str):
        try:
            model = _transcript_tail(path)[1] if path else ""
        except ValueError:
            model = ""
        return inp["last_assistant_message"], model
    if not path:
        raise ValueError("no transcript")
    return _transcript_tail(path)


def _transcript_tail(path):
    if not Path(path).exists():
        raise ValueError("no transcript")
    with open(path, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 400_000))
        lines = f.read().decode(errors="replace").splitlines()
    for line in reversed(lines):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") != "assistant":
            continue
        msg = d.get("message") or {}
        parts = [b.get("text", "") for b in msg.get("content") or [] if isinstance(b, dict) and b.get("type") == "text"]
        if parts:
            return "\n".join(parts), msg.get("model", "")
    raise ValueError("no assistant text in transcript tail")


def repo_root(cwd):
    try:
        r = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=2
        )
    except subprocess.TimeoutExpired:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def uncaptured(root, touched):
    try:
        r = subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=2)
    except subprocess.TimeoutExpired:
        return None
    changed = {str(Path(root, line[3:].split(" -> ")[-1])) for line in r.stdout.splitlines() if len(line) > 3}
    return sorted(changed - set(touched))


def turn_pairs(s):
    pairs, size, start = [], 0, time.monotonic()
    for path in s["touched"][:MAX_FILES]:
        base = s["bases"].get(path, {})
        if "skip" in base:
            continue
        try:
            cur = capture(path)
        except ValueError:
            continue
        size += len(cur or "") + len(base.get("text") or "")
        if size > MAX_BYTES or time.monotonic() - start > DEADLINE_S:
            log({"event": "gate_skip", "reason": "over_budget"})
            break
        pairs.append((path, base.get("text"), cur))
    if len(s["touched"]) > MAX_FILES:
        log({"event": "gate_skip", "reason": "over_budget", "files": len(s["touched"])})
    return pairs


def short_id(s, h):
    if h not in s["short_ids"]:
        s["short_ids"][h] = f"S{s['next_id']}"
        s["next_id"] += 1
    return s["short_ids"][h]


def matched_text(path, line):
    try:
        text = Path(path).read_text(errors="replace").splitlines()[line - 1].strip()
    except (OSError, IndexError):
        return ""
    return SECRET_TEXT.sub(lambda m: (m.group(1) or "") + "***", text)[:80]


def render(blocking, extra):
    lines = ["slop-gate found code to fix or justify before you stop:"]
    for sid, f in blocking:
        where = f"{f.file}:{f.line}" if f.line else f.file
        text = matched_text(f.file, f.line) if f.line else ""
        lines.append(
            f"{sid} {where} {f.rule} ({RULE_NAMES.get(f.rule, f.rule)})"
            + (f": `{text}`" if text else "")
            + f". Action: {f.action}."
        )
    if extra:
        lines.append(f"+{extra} more in {home() / 'findings.jsonl'}")
    lines.append("To keep a finding, reply: slop-justify: <ID> <reason>")
    return "\n".join(lines)


def hook_stop(inp):
    sid = inp["session_id"]
    cfg = config()
    with session_state(sid) as s:
        if not s["touched"]:
            return 0
        root = repo_root(inp.get("cwd") or ".")
        if root and any(root.startswith(str(Path(r).expanduser())) for r in cfg.get("skip", {}).get("repos", [])):
            return 0
        model = ""
        try:
            text, model = last_assistant(inp)
            for m in JUSTIFY.finditer(text):
                h = next((h for h, i in s["short_ids"].items() if i == m.group(1).upper()), None)
                if h and h not in s["justified"]:
                    s["justified"][h] = m.group(2)[:200]
                    log(
                        {
                            "event": "outcome",
                            "session_id": sid,
                            "id": m.group(1).upper(),
                            "hash": h,
                            "outcome": "justified",
                            "reason": s["justified"][h],
                        }
                    )
        except ValueError as e:
            log({"event": "gate_error", "reason": "transcript_parse", "detail": str(e), "session_id": sid})
        names = list(cfg.get("names", {}).get("roster", [])) + (slop_check.repo_authors(root) if root else [])
        t0 = time.monotonic()
        try:
            found = slop_check.check(turn_pairs(s), names=names, repo=root)
        except (RuntimeError, FileNotFoundError) as e:
            notice(s, "rule_engine", f"slop-gate: checks could not run ({e}). Fix: uv tool install ruff")
            return 0
        ms = int((time.monotonic() - t0) * 1000)
        current = {f.hash for f in found}
        for h in [h for h in s["open"] if h not in current]:
            s["open"].remove(h)
            log({"event": "outcome", "session_id": sid, "id": s["short_ids"].get(h), "hash": h, "outcome": "fixed"})
        blocking = []
        for f in found:
            mode = mode_of(cfg, f.rule)
            if mode == "off":
                continue
            ident = short_id(s, f.hash)
            outcome = "justified" if f.hash in s["justified"] else ("open" if mode == "blocking" else "advisory")
            if mode == "blocking" and outcome == "open":
                blocking.append((ident, f))
                if f.hash not in s["open"]:
                    s["open"].append(f.hash)
            if f.hash not in s["reported"]:
                s["reported"].append(f.hash)
                log(
                    {
                        "event": "finding",
                        "session_id": sid,
                        "turn_id": s["turn_id"],
                        "repo": root or "",
                        "model_id": model,
                        "id": ident,
                        "mode": mode,
                        "outcome": outcome,
                        "duration_ms": ms,
                        **asdict(f),
                    }
                )
        if root:
            missed = uncaptured(root, s["touched"])
            if missed:
                log({"event": "uncaptured_paths", "session_id": sid, "repo": root, "count": len(missed)})
        if not blocking:
            return 0
        if s["reentries"] >= MAX_REENTRIES:
            for ident, f in blocking:
                log(
                    {"event": "outcome", "session_id": sid, "id": ident, "hash": f.hash, "outcome": "unresolved_at_cap"}
                )
            print(
                json.dumps(
                    {
                        "systemMessage": f"slop-gate: {len(blocking)} blocking findings unresolved after "
                        f"{MAX_REENTRIES} retries; run slop_gate.py status"
                    }
                )
            )
            return 0
        s["reentries"] += 1
        print(render(blocking[:MAX_MESSAGE], max(0, len(blocking) - MAX_MESSAGE)), file=sys.stderr)
        return 2


def notice(s, key, text):
    """One systemMessage per session per degraded check."""
    if key not in s["notices"]:
        s["notices"].append(key)
        print(json.dumps({"systemMessage": text}))
    log({"event": "gate_skip", "reason": key})


def hook_session_end(inp):
    path = state_path(inp["session_id"])
    for p in (path, path.with_suffix(".lock")):
        p.unlink(missing_ok=True)
    return 0


HOOKS = {"prompt": hook_prompt, "pre": hook_pre, "post": hook_post, "stop": hook_stop, "session-end": hook_session_end}


def run_hook(name, stdin):
    if os.environ.get("SLOP_GATE") == "off" or os.environ.get("SLOP_GATE_NESTED") == "1":
        return 0
    try:
        inp = json.loads(stdin)
        if not isinstance(inp, dict) or "session_id" not in inp:
            raise ValueError("hook input without session_id")
        return HOOKS[name](inp)
    except Exception:  # noqa: BLE001  (a gate bug must never block an edit or a stop)
        log_error(name)
        return 0


# ---------- operator commands ----------


def sweep_state():
    d = home() / "state"
    if not d.exists():
        return 0
    n = 0
    for p in d.iterdir():
        if time.time() - p.stat().st_mtime > STATE_TTL_S:
            p.unlink(missing_ok=True)
            n += 1
    return n


def doctor():
    ok = True

    def line(passed, what, fix=""):
        nonlocal ok
        ok &= passed
        print(("PASS " if passed else "FAIL ") + what + ("" if passed else f"  fix: {fix}"))

    home().mkdir(parents=True, exist_ok=True)
    cfg = home() / "config.toml"
    if not cfg.exists():
        cfg.write_text(DEFAULT_CONFIG)
    line(True, f"config {cfg}")
    line(subprocess.run(["which", "ruff"], capture_output=True).returncode == 0, "ruff on PATH", "uv tool install ruff")
    ts = subprocess.run(
        ["node", str(Path(__file__).parent / "ts_comments.cjs"), ".", slop_check.npm_global_root()],
        input="// x\n",
        capture_output=True,
        text=True,
    )
    line(ts.returncode == 0, "typescript scanner (TS comment checks)", "npm install -g typescript")
    hooks = Path(__file__).parent.parent / "hooks.json"
    line(hooks.exists() and "slop_gate" in hooks.read_text(), f"hooks registered in {hooks}", "add the slop_gate hooks")
    m = JUSTIFY.search(last_assistant({"last_assistant_message": "ok\nslop-justify: S1 self-test"})[0])
    line(bool(m) and m.group(1) == "S1", "justification parse self-test", "check JUSTIFY in slop_gate.py")
    print(f"swept {sweep_state()} state files older than 7 days")
    return 0 if ok else 1


def read_log(since_s=None):
    path = home() / "findings.jsonl"
    if not path.exists():
        return []
    cutoff = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - since_s)) if since_s else ""
    return [d for d in map(json.loads, path.open()) if d.get("ts", "") >= cutoff]


def status():
    rows = read_log(86400)
    cfg = config()
    by_rule = {}
    for d in rows:
        if d.get("event") == "finding":
            by_rule.setdefault(d["rule"], {}).setdefault(d["outcome"], 0)
            by_rule[d["rule"]][d["outcome"]] += 1
    print("last 24 h")
    for rule in sorted(by_rule):
        print(f"  {rule:26} {mode_of(cfg, rule):9} " + " ".join(f"{k}={v}" for k, v in sorted(by_rule[rule].items())))
    for ev in ("gate_error", "gate_skip", "uncaptured_paths"):
        print(f"  {ev}: {sum(1 for d in rows if d.get('event') == ev)}")
    last = max((d["ts"] for d in rows if d.get("event") == "finding"), default="none")
    print(f"  last finding: {last}")
    sweep_state()
    return 0


def explain(key):
    for d in reversed(read_log()):
        if d.get("event") == "finding" and key in (d.get("id"), d.get("hash")):
            print(f"{d['id']} {d['rule']} ({RULE_NAMES.get(d['rule'], '')}), {d['category']}, mode {d['mode']}")
            print(f"{d['file']}:{d['line']}  {matched_text(d['file'], d['line']) if d['line'] else ''}")
            print("New against the turn's base: the base had fewer lines with this rule and text.")
            return 0
    print(f"no finding {key} in {home() / 'findings.jsonl'}", file=sys.stderr)
    return 1


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    cmd = argv[0]
    if cmd in HOOKS:
        return run_hook(cmd, sys.stdin.read())
    if cmd == "doctor":
        return doctor()
    if cmd == "status":
        return status()
    if cmd == "explain" and len(argv) == 2:
        return explain(argv[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
