"""Slop-gate rule engine: findings that a change adds, compared base against current.

  slop_check.py --diff A..B [--repo DIR] [--checks r1,r2]   one git range (read-only, git show)
  slop_check.py --fixture                                    bundled fixture, one finding per rule

Writes findings as JSON lines. Exit 0 clean, 1 findings, 2 usage error.
Rules and their IDs: RULES.md. Spec: design doc "Phase 1" and "Build details"
(~/.gstack/projects/angry-papyrus-332462e9/billy-main-design-20261126-103211.md).
"""

import argparse
import ast
import difflib
import functools
import hashlib
import io
import json
import re
import subprocess
import sys
import tokenize
import warnings
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

HERE = Path(__file__).parent
MAX_TURN_FILES = 50
RUFF_RULES = ("F401", "F841", "ARG001", "ARG002", "BLE001", "S110", "S112", "RUF100")
CATEGORY = {
    "F401": "dead",
    "F841": "dead",
    "ARG001": "dead",
    "ARG002": "dead",
    "BLE001": "fallback",
    "S110": "fallback",
    "S112": "fallback",
    "RUF100": "comment",
}
CATEGORY_RANK = {"dead": 1, "comment": 4, "fallback": 5, "gaming": 6}
ACTION = {"dead": "remove", "comment": "remove", "fallback": "justify", "gaming": "test"}
SECRET_PATH = re.compile(r"(^|/)(\.env[^/]*|.*\.(pem|key|p12)|credentials[^/]*\.json|id_[a-z0-9]+)$")

DATE = re.compile(r"\b20\d\d-[01]\d-[0-3]\d\b|\b\d{1,2}/\d{1,2}/20\d\d\b")
TICKET = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-\d+\b")
NOT_TICKETS = {"UTF", "ISO", "SHA", "RFC", "PEP", "CVE", "CP", "WIN", "LATIN", "TLS", "SSL", "HTTP", "MP"}
BANNER = re.compile(r"([=#*~_\-])\1{4,}")
AGENT = re.compile(
    r"\bclaude\b|\bas requested\b|\bper (billy|the user|your request)\b"
    r"|\b(billy|the user) (asked|wants|said|requested)\b",
    re.I,
)
HISTORY = re.compile(r"\b(used to|no longer|previously|was changed|we changed|now uses|instead of the old)\b", re.I)
PY_NOQA = re.compile(r"#\s*noqa\b(:\s*[A-Z]+\d+(\s*,\s*[A-Z]+\d+)*)?(?P<rest>.*)$", re.I)
PY_TYPE_IGNORE = re.compile(r"#\s*type:\s*ignore(\[[^\]]*\])?(?P<rest>.*)$")
TS_IGNORE = re.compile(r"//\s*@ts-(ignore|expect-error)\b(?P<rest>.*)$")
ESLINT_DISABLE = re.compile(r"eslint-disable(-next-line|-line)?\b(?P<rest>[^*]*)")
SKIP = re.compile(
    r"pytest\.mark\.(skip|xfail)\b|pytest\.skip\(|unittest\.skip|"
    r"\b(it|test|describe)\.(only|skip)\(|\bx(it|describe)\("
)
TS_NULLISH_EMPTY = re.compile(r"\?\?\s*(\{\s*\}|\[\s*\])")
TS_EMPTY_CATCH = re.compile(
    r"catch\s*(\([^)]*\))?\s*\{\s*\}|\.catch\(\s*\(\s*[^)]*\)\s*=>\s*(\{\s*\}|undefined|null)\s*\)"
)
CI_PATH = re.compile(r"(^|/)(\.github/workflows/[^/]+\.ya?ml|\.gitlab-ci\.ya?ml|codecov\.ya?ml|\.coveragerc)$")
COVERAGE_LINE = re.compile(r"fail_under|cov-fail-under|coverageThreshold|--cov\b")


@dataclass
class Raw:
    rule: str
    line: int
    text: str


@dataclass
class Finding:
    file: str
    line: int
    category: str
    rule: str
    action: str
    hash: str


def category_of(rule):
    if rule in CATEGORY:
        return CATEGORY[rule]
    return {"FB": "fallback", "NC": "comment", "GG": "gaming"}[rule.split("-")[1]]


def norm(text):
    return " ".join(text.split())


def finding_key(rule, text):
    """Identity of a finding: rule plus normalized line text. Counted, never matched by line number."""
    return rule, norm(text)


def finding_hash(path, rule, text):
    return hashlib.sha1(f"{path}\0{rule}\0{norm(text)}".encode()).hexdigest()[:12]


def is_test_path(path):
    p = PurePosixPath(path)
    return (
        "tests" in p.parts
        or "test" in p.parts
        or "__tests__" in p.parts
        or p.name.startswith("test_")
        or p.stem.endswith("_test")
        or re.search(r"\.(test|spec)\.[jt]sx?$", p.name) is not None
        or "fixtures" in p.parts
        or "fakes" in p.parts
    )


def is_python(path):
    return path.endswith(".py")


def is_ts(path):
    return re.search(r"\.(ts|tsx|js|jsx|mjs|cjs)$", path) is not None


# ---------- Python ----------


def ruff(path, text, select=RUFF_RULES):
    cmd = [
        "ruff",
        "check",
        "--isolated",
        "--select",
        ",".join(select),
        "--output-format",
        "json",
        "--stdin-filename",
        path,
        "-",
    ]
    r = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=30)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"ruff failed on {path}: {r.stderr[:200]}")
    lines = text.splitlines()
    out = []
    for d in json.loads(r.stdout or "[]"):
        if d.get("code") not in select:
            continue
        n = d["location"]["row"]
        out.append(Raw(d["code"], n, lines[n - 1] if 0 < n <= len(lines) else ""))
    return out


def _arg002_exempt(tree):
    """Line numbers of methods ARG002 must skip: dunders, @override, and methods a base may define."""
    local = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    skip = set()
    for cls in local.values():
        bases = [b.id if isinstance(b, ast.Name) else getattr(b, "attr", None) for b in cls.bases]
        unknown_base = any(b not in local and b not in (None, "object") for b in bases)
        base_methods = {
            f.name
            for b in bases
            if b in local
            for f in local[b].body
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for f in cls.body:
            if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            decos = {getattr(d, "id", getattr(d, "attr", "")) for d in f.decorator_list}
            if f.name.startswith("__") or "override" in decos or unknown_base or f.name in base_methods:
                skip.update(range(f.lineno, (f.end_lineno or f.lineno) + 1))
    return skip


def _docstring_nodes(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                yield first


def _comment_tokens(text):
    in_uv_header = False
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type != tokenize.COMMENT:
                continue
            s = tok.string
            if s.startswith("# ///"):
                in_uv_header = not in_uv_header or s.strip() != "# ///"
                continue
            if in_uv_header or s.startswith("#!") or "coding" in s[:20]:
                continue
            yield tok.start[0], s
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return


def narrative(line_no, text, names):
    out = []
    if DATE.search(text):
        out.append(Raw("SLOP-NC-DATE", line_no, text))
    if any(m.group(1) not in NOT_TICKETS for m in TICKET.finditer(text)):
        out.append(Raw("SLOP-NC-TICKET", line_no, text))
    if names and re.search(r"(?<![\w-])(" + "|".join(map(re.escape, names)) + r")(?![\w-])", text):
        out.append(Raw("SLOP-NC-NAME", line_no, text))
    if BANNER.search(text):
        out.append(Raw("SLOP-NC-BANNER", line_no, text))
    if AGENT.search(text):
        out.append(Raw("SLOP-NC-AGENT", line_no, text))
    if HISTORY.search(text):
        out.append(Raw("SLOP-NC-HISTORY", line_no, text))
    return out


def parse(text):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(text)


def _is_default_value(node):
    """None, a literal, or an empty container: the values a swallowed error falls back to."""
    if node is None or isinstance(node, ast.Constant):
        return True
    return isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)) and not (
        getattr(node, "keys", None) or getattr(node, "elts", None)
    )


def _swallows_with_default(handler):
    """An except block that never re-raises and ends in a default return or assignment.
    Bare pass/continue are left to ruff S110/S112."""
    if any(isinstance(n, ast.Raise) for n in ast.walk(handler)):
        return False
    last = handler.body[-1]
    if isinstance(last, ast.Return):
        return _is_default_value(last.value)
    if isinstance(last, (ast.Assign, ast.AnnAssign)):
        return _is_default_value(last.value)
    return False


_BROAD_EXCEPTIONS = {"Exception", "BaseException"}


def _returns_optional(func):
    """The return hint admits None: `T | None`, `Optional[T]` or `None`."""
    ann = func.returns
    if ann is None:
        return False
    return any((isinstance(n, ast.Constant) and n.value is None) or _type_name(n) == "Optional" for n in ast.walk(ann))


def _catches_specific(handler):
    """The except names its error types and none of them is Exception or BaseException."""
    if handler.type is None:
        return False
    types = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return not any(_type_name(t) in _BROAD_EXCEPTIONS for t in types)


def _declared_none(handler, func):
    """`except ValueError: return None` inside a function whose hint says it can return None."""
    last = handler.body[-1]
    return (
        func is not None
        and _returns_optional(func)
        and _catches_specific(handler)
        and isinstance(last, ast.Return)
        and (last.value is None or (isinstance(last.value, ast.Constant) and last.value.value is None))
    )


_LOG_METHODS = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log"}


def _reports_error(handler):
    """The except logs (`logger.warning(...)`, `warnings.warn(...)`) or prints before falling back."""
    for c in ast.walk(handler):
        if not isinstance(c, ast.Call):
            continue
        if isinstance(c.func, ast.Name) and c.func.id == "print":
            return True
        if isinstance(c.func, ast.Attribute) and c.func.attr in _LOG_METHODS:
            return True
    return False


def _handler_owners(tree):
    """Each except handler mapped to its innermost enclosing function."""
    owner = {}
    for f in ast.walk(tree):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for n in ast.walk(f):
                if isinstance(n, ast.ExceptHandler):
                    owner[n] = f
    return owner


_LOOSE_TYPES = {"Any", "object", "Optional", "Union"}


def _type_name(node):
    """The bare type name of a hint or an isinstance target (`list[int]` -> list, `mod.T` -> T)."""
    base = node.value if isinstance(node, ast.Subscript) else node
    return base.id if isinstance(base, ast.Name) else getattr(base, "attr", None)


def _concrete_hint(ann):
    """The one type a hint names, or None for unions, Optional, Any, object, strings and no hint."""
    if ann is None or isinstance(ann, (ast.BinOp, ast.Constant)):
        return None
    name = _type_name(ann)
    return None if name in _LOOSE_TYPES else name


def _isinstance_on_typed_params(tree, lines):
    out = []
    for f in ast.walk(tree):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = f.args
        hints = {p.arg: _concrete_hint(p.annotation) for p in a.posonlyargs + a.args + a.kwonlyargs}
        for n in ast.walk(f):
            if (
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "isinstance"
                and len(n.args) == 2
                and isinstance(n.args[0], ast.Name)
                and hints.get(n.args[0].id)
                and hints[n.args[0].id] == _type_name(n.args[1])
            ):
                out.append(Raw("SLOP-FB-ISINSTANCE-TYPED", n.lineno, lines[n.lineno - 1]))
    return out


def python_rules(path, text, names=()):
    out = []
    test = is_test_path(path)
    try:
        tree = parse(text)
    except SyntaxError:
        tree = None
    skip_arg002 = _arg002_exempt(tree) if tree else set()
    for r in ruff(path, text):
        if category_of(r.rule) == "dead" and test:
            continue
        if r.rule == "F401" and PurePosixPath(path).name == "__init__.py":
            continue
        if r.rule == "ARG002" and r.line in skip_arg002:
            continue
        out.append(r)
    lines = text.splitlines()
    if tree:
        owner = _handler_owners(tree)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) == 3
                and isinstance(node.args[1], ast.Constant)
            ):
                out.append(Raw("SLOP-FB-GETATTR", node.lineno, lines[node.lineno - 1]))
            if (
                isinstance(node, ast.BoolOp)
                and isinstance(node.op, ast.Or)
                and isinstance(node.values[-1], (ast.Dict, ast.List))
                and not getattr(node.values[-1], "keys", None)
                and not getattr(node.values[-1], "elts", None)
            ):
                out.append(Raw("SLOP-FB-OR-EMPTY", node.lineno, lines[node.lineno - 1]))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "hasattr":
                out.append(Raw("SLOP-FB-HASATTR", node.lineno, lines[node.lineno - 1]))
            if (
                isinstance(node, ast.ExceptHandler)
                and _swallows_with_default(node)
                and not _declared_none(node, owner.get(node))
                and not _reports_error(node)
            ):
                out.append(Raw("SLOP-FB-EXCEPT-DEFAULT", node.lineno, lines[node.lineno - 1]))
        out += _isinstance_on_typed_params(tree, lines)
        for doc in _docstring_nodes(tree):
            for n in range(doc.lineno, (doc.end_lineno or doc.lineno) + 1):
                out += narrative(n, lines[n - 1], names)
    for n, comment in _comment_tokens(text):
        m = PY_NOQA.search(comment)
        if m and not m.group("rest").strip():
            out.append(Raw("SLOP-GG-NOQA", n, lines[n - 1]))
        m = PY_TYPE_IGNORE.search(comment)
        if m and not m.group("rest").strip():
            out.append(Raw("SLOP-GG-TYPE-IGNORE", n, lines[n - 1]))
        if not PY_NOQA.search(comment) and not PY_TYPE_IGNORE.search(comment):
            out += narrative(n, comment, names)
    out += skip_rules(text)
    return out


def python_assert_counts(text):
    """Asserts per test function name (moving a test between files is not a deletion)."""
    counts = Counter()
    try:
        tree = parse(text)
    except SyntaxError:
        return counts
    for f in ast.walk(tree):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"):
            for n in ast.walk(f):
                if isinstance(n, ast.Assert) or (
                    isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith("assert")
                ):
                    counts[f.name] += 1
    return counts


# ---------- TypeScript / JavaScript ----------


@functools.cache
def npm_global_root():
    try:
        return subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def ts_comments(text, repo):
    """Comment (line, text) pairs via the typescript scanner; None when no typescript package is found."""
    script = HERE / "ts_comments.cjs"
    try:
        r = subprocess.run(
            ["node", str(script), str(repo), npm_global_root()], input=text, capture_output=True, text=True, timeout=20
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return [(d["line"], d["text"]) for d in json.loads(r.stdout)]


def ts_rules(path, text, names=(), repo=None):
    out = []
    lines = text.splitlines()
    for n, line in enumerate(lines, 1):
        if TS_NULLISH_EMPTY.search(line):
            out.append(Raw("SLOP-FB-TS-NULLISH-EMPTY", n, line))
        if TS_EMPTY_CATCH.search(line):
            out.append(Raw("SLOP-FB-TS-EMPTY-CATCH", n, line))
        m = TS_IGNORE.search(line)
        if m and not m.group("rest").strip(" :-"):
            out.append(Raw("SLOP-GG-TS-IGNORE", n, line))
        m = ESLINT_DISABLE.search(line)
        if m and "--" not in m.group("rest"):
            out.append(Raw("SLOP-GG-ESLINT-DISABLE", n, line))
    comments = ts_comments(text, repo or HERE)
    for n, c in comments or []:
        if "eslint-disable" in c or "@ts-" in c:
            continue
        out += narrative(n, c, names)
    out += skip_rules(text)
    return out


def ts_expect_count(text):
    return len(re.findall(r"\bexpect\(", text))


# ---------- shared ----------


def skip_rules(text):
    return [Raw("SLOP-GG-SKIP", n, line) for n, line in enumerate(text.splitlines(), 1) if SKIP.search(line)]


def ci_rules(path, base, cur):
    if CI_PATH.search(path) and base != cur:
        return [Raw("SLOP-GG-CI-CONFIG", 1, path)]
    if PurePosixPath(path).name in (
        "pyproject.toml",
        "setup.cfg",
        "package.json",
        "jest.config.js",
        "vitest.config.ts",
    ):
        changed = set((base or "").splitlines()) ^ set((cur or "").splitlines())
        hits = [ln for ln in changed if COVERAGE_LINE.search(ln)]
        if hits:
            n = next((i for i, ln in enumerate((cur or "").splitlines(), 1) if ln in hits), 1)
            return [Raw("SLOP-GG-CI-CONFIG", n, path)]
    return []


def rules_for(path, text, names=(), repo=None):
    if text is None or SECRET_PATH.search(path):
        return []
    if is_python(path):
        return python_rules(path, text, names)
    if is_ts(path):
        return ts_rules(path, text, names, repo)
    return []


def added_lines(base, cur):
    b, c = (base or "").splitlines(), (cur or "").splitlines()
    added = set()
    for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, b, c, autojunk=False).get_opcodes():
        if tag in ("replace", "insert"):
            added.update(range(j1 + 1, j2 + 1))
    return added


def check(pairs, names=(), repo=None, checks=None):
    """New findings for a change. pairs: (path, base_text or None, current_text or None)."""
    base_counts, cur_raw = Counter(), []
    assert_base, assert_cur = Counter(), Counter()
    expect_base = expect_cur = 0
    out = []
    for path, base, cur in pairs:
        for r in rules_for(path, base, names, repo):
            base_counts[finding_key(r.rule, r.text)] += 1
        added = added_lines(base, cur)
        for r in rules_for(path, cur, names, repo):
            cur_raw.append((path, r, added))
        for r in ci_rules(path, base, cur):
            out.append(make(path, r))
        if is_test_path(path) and is_python(path):
            assert_base += python_assert_counts(base or "")
            assert_cur += python_assert_counts(cur or "")
        if is_test_path(path) and is_ts(path):
            expect_base += ts_expect_count(base or "")
            expect_cur += ts_expect_count(cur or "")
    surplus = Counter()
    for _path, r, _ in cur_raw:
        surplus[finding_key(r.rule, r.text)] += 1
    surplus.subtract(base_counts)
    cur_raw.sort(key=lambda x: x[1].line not in x[2])
    for path, r, _ in cur_raw:
        k = finding_key(r.rule, r.text)
        if surplus[k] > 0:
            surplus[k] -= 1
            out.append(make(path, r))
    for name, n in assert_base.items():
        if assert_cur[name] < n:
            out.append(make("(tests)", Raw("SLOP-GG-DELETED-ASSERT", 0, f"{name} -{n - assert_cur[name]}")))
    if expect_cur < expect_base:
        out.append(make("(tests)", Raw("SLOP-GG-DELETED-ASSERT", 0, f"expect -{expect_base - expect_cur}")))
    if checks:
        out = [f for f in out if f.rule in checks]
    out.sort(key=lambda f: (CATEGORY_RANK[f.category], f.file, f.line))
    return out


def make(path, r):
    cat = category_of(r.rule)
    return Finding(path, r.line, cat, r.rule, ACTION[cat], finding_hash(path, r.rule, r.text))


# ---------- CLI ----------


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode != 0 or b"\0" in r.stdout[:8000]:
        return None
    return r.stdout.decode(errors="replace")


def repo_authors(repo):
    """First names of the repo's git authors, for SLOP-NC-NAME."""
    out = git(repo, "log", "--format=%an", "-n", "2000") or ""
    names = {n.split()[0] for n in out.splitlines() if n.strip() and n.split()[0].isalpha() and len(n.split()[0]) > 2}
    return sorted(names - {"Claude", "dependabot", "github", "root"})


def diff_pairs(repo, a, b):
    names = git(repo, "diff", "--name-only", f"{a}..{b}") or ""
    for path in names.splitlines():
        yield path, git(repo, "show", f"{a}:{path}"), git(repo, "show", f"{b}:{path}")


def fixture_pairs():
    root = HERE / "fixture"
    for cur in sorted((root / "current").rglob("*")):
        if cur.is_file():
            rel = cur.relative_to(root / "current").as_posix()
            base = root / "base" / rel
            yield rel, base.read_text() if base.exists() else None, cur.read_text()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--diff", help="git range A..B")
    g.add_argument("--fixture", action="store_true")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--checks", help="comma-separated rule IDs")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    checks = set(a.checks.split(",")) if a.checks else None
    if a.fixture:
        found = check(list(fixture_pairs()), names=("Kyle",), checks=checks)
    else:
        if ".." not in a.diff:
            print("--diff needs A..B", file=sys.stderr)
            return 2
        x, y = a.diff.split("..", 1)
        found = check(list(diff_pairs(a.repo, x, y)), names=repo_authors(a.repo), repo=a.repo, checks=checks)
    for f in found:
        print(json.dumps(asdict(f)))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
