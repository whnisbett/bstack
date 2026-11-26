#!/usr/bin/env bash
# PreToolUse guard (Write|Edit matcher): blocks narrative comment blocks.
# billy's rule, asked for three times: comments are factual, not narrative.
# State the constraint, not the reasoning that led to it.
# Limits: >3 consecutive comment lines inline, >8 for a docblock at line 1.
# Only inspects what is being ADDED (Write content, Edit new_string), so long
# comments already in someone else's file are never touched.
# Ceiling: no real parser, so a long comment-like string literal false-positives.

exec python3 "$(dirname "$0")/comment_guard.py"
