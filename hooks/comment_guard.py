#!/usr/bin/env python3
"""PreToolUse: deny Write/Edit that over-comments.

Three checks on added text only:
  length   >INLINE_MAX consecutive comment lines (>HEADER_MAX at line 1 of a Write)
  density  more than one comment block per DENSITY_LINES lines of added code,
           once the edit adds DENSITY_FLOOR or more code lines
  banner   decorative divider comments

Sources: Linux kernel coding-style ch.8 (never explain HOW; keep comments out
of function bodies), Ousterhout APoSD (a comment must sit at a different level
of detail than the code), Clean Code ch.4 (redundant and noisy comments).
"""

import json
import re
import sys

INLINE_MAX = 3
HEADER_MAX = 8
DENSITY_LINES = 30
DENSITY_FLOOR = 30

HASH_LANGS = {".py", ".sh", ".bash", ".zsh", ".rb", ".yaml", ".yml", ".tf", ".toml"}
SKIP_SUFFIXES = {".md", ".markdown", ".txt", ".rst", ".json", ".lock", ".csv"}

LINE_COMMENT = re.compile(r"^\s*(//|#(?!!))")
BLOCK_OPEN = re.compile(r"^\s*(\{\s*)?/\*")
BANNER = re.compile(r"^\s*(//|#|\*|\{?/\*)[\s*]*[-=~_#*]{3,}")
JSDOC_OPEN = re.compile(r"^\s*/\*\*")
DOCSTRING_OPEN = re.compile(r"^\s*(?P<q>\"\"\"|''')")
DECLARATION = re.compile(
    r"^\s*(export|async|function|class|interface|type|const|let|var"
    r"|readonly|public|private|protected|@)\b"
    r"|^\s*\[?[A-Za-z_$][\w$]*\]?\??\s*[:<]"
)


def is_interface_doc(lines, start, length, suffix=""):
    """A comment block documenting the declaration it is attached to.

    Ousterhout rates interface comments the most valuable kind and the kernel
    mandates kernel-doc on API functions, so these skip the density budget and
    get HEADER_MAX lines rather than INLINE_MAX.

    A Python docstring sits AFTER its declaration, so that side looks backward.
    An edit that replaces only a docstring carries no declaration with it; that
    counts as a doc rather than as an inline block.
    """
    if suffix == ".py" and DOCSTRING_OPEN.match(lines[start]):
        prev = start - 1
        while prev >= 0 and not lines[prev].strip():
            prev -= 1
        return prev < 0 or lines[prev].rstrip().endswith(":")
    if not JSDOC_OPEN.match(lines[start]):
        return False
    nxt = start + length
    while nxt < len(lines) and not lines[nxt].strip():
        nxt += 1
    return nxt < len(lines) and bool(DECLARATION.match(lines[nxt]))

RULE = (
    "billy's rule: comments are FACTUAL and RARE.\n"
    "  - Default inside a function body is no comment. If a block needs one to be\n"
    "    followable, extract a named function instead (Linux kernel coding-style ch.8).\n"
    "  - A comment must sit at a different level of detail than the code. If it\n"
    "    restates the line below, delete it (Ousterhout, APoSD).\n"
    "  - Never narrate HOW. Keep only what the reader cannot see: a contract, an\n"
    "    API's real behaviour, a spec path, a warning about something ugly.\n"
    "  - Reach for a better name before reaching for a comment."
)


def comment_flags(lines, suffix):
    flags = [False] * len(lines)
    if suffix in HASH_LANGS:
        open_quote = None
        for i, line in enumerate(lines):
            if open_quote:
                flags[i] = True
                if open_quote in line:
                    open_quote = None
                continue
            match = DOCSTRING_OPEN.match(line) if suffix == ".py" else None
            if match:
                flags[i] = True
                quote = match.group("q")
                if quote not in line.split(quote, 1)[1]:
                    open_quote = quote
                continue
            flags[i] = bool(re.match(r"^\s*#(?!!)", line))
        return flags
    in_block = False
    for i, line in enumerate(lines):
        if in_block:
            flags[i] = True
            if "*/" in line:
                in_block = False
        elif BLOCK_OPEN.match(line):
            flags[i] = True
            if "*/" not in line.split("/*", 1)[1]:
                in_block = True
        elif LINE_COMMENT.match(line):
            flags[i] = True
    return flags


def runs(flags):
    start = None
    for i, flag in enumerate(flags):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            yield start, i - start
            start = None
    if start is not None:
        yield start, len(flags) - start


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}
    path = tool_input.get("file_path", "") or ""
    suffix = "." + path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
    if suffix in SKIP_SUFFIXES:
        sys.exit(0)

    if tool == "Write":
        added, at_file_start = tool_input.get("content", ""), True
    elif tool in ("Edit", "MultiEdit"):
        edits = tool_input.get("edits") or [tool_input]
        added = "\n".join(e.get("new_string", "") for e in edits)
        at_file_start = False
    else:
        sys.exit(0)

    if not added.strip():
        sys.exit(0)

    lines = added.split("\n")
    flags = comment_flags(lines, suffix)
    blocks = list(runs(flags))
    where = f"the content being written to {path or 'this file'}"

    for start, length in blocks:
        if BANNER.match(lines[start]):
            deny(
                f"Blocked: decorative banner comment at line {start + 1} of {where}.\n\n"
                f"{lines[start]}\n\n"
                "Section dividers are noise (Clean Code ch.4). Delete it, or if the file "
                "really has separable sections, split the file."
            )

    for start, length in blocks:
        doc = (at_file_start and start == 0) or is_interface_doc(lines, start, length, suffix)
        limit = HEADER_MAX if doc else INLINE_MAX
        if length > limit:
            excerpt = "\n".join(lines[start : start + 3])
            deny(
                f"Blocked: {length}-line comment block (limit {limit}) at line {start + 1} "
                f"of {where}.\n\n{excerpt}\n  ...\n\n{RULE}"
            )

    code = sum(1 for i, line in enumerate(lines) if line.strip() and not flags[i])
    counted = [b for b in blocks if not is_interface_doc(lines, *b, suffix)]
    if code >= DENSITY_FLOOR:
        allowed = max(1, code // DENSITY_LINES)
        if len(counted) > allowed:
            listing = "\n".join(f"  line {s + 1}: {lines[s].strip()}" for s, _ in counted)
            deny(
                f"Blocked: {len(counted)} non-doc comment blocks against {code} lines of "
                f"added code in {where}. Budget is {allowed} (one per {DENSITY_LINES} "
                f"lines). JSDoc on a declaration is exempt and not counted here.\n\n"
                f"{listing}\n\nCut {len(counted) - allowed} of them. Keep the ones carrying "
                f"a fact the reader cannot see; drop the ones restating the code.\n\n{RULE}"
            )

    sys.exit(0)


def deny(reason):
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
