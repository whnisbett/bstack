# slop-gate rules

Each rule runs on the turn's base content and current content of every touched file. A finding is new only when the current content has more lines with that rule and the same normalized text than the base had (count-based identity, `slop_check.finding_key`). Existing code is never flagged. Mode per rule lives in `~/.bstack/slop-gate/config.toml` (default advisory). The replay measures every rule in `replay.py REPLAY_RULES` on its own, skipping commits over 50 files (the live per-turn limit).

| Rule | Category | Fires on | Exemptions |
|---|---|---|---|
| F401 | dead | unused import (ruff) | `__init__.py`, names in `__all__`, test paths |
| F841 | dead | unused local variable (ruff) | test paths |
| ARG001 | dead | unused function argument (ruff) | test paths |
| ARG002 | dead | unused method argument (ruff) | dunders, `@override`, a method a local base class defines, any class with a base not defined in the file, test paths |
| BLE001 | fallback | `except Exception` / `BaseException` (ruff) | |
| S110 | fallback | try-except-pass on a broad or bare except (ruff) | |
| S112 | fallback | try-except-continue on a broad or bare except (ruff) | |
| RUF100 | comment | `noqa` for a rule that doesn't fire (ruff) | |
| SLOP-FB-GETATTR | fallback | `getattr(x, "literal", default)` | |
| SLOP-FB-OR-EMPTY | fallback | `x or {}`, `x or []` | |
| SLOP-FB-HASATTR | fallback | any `hasattr(...)` call | |
| SLOP-FB-EXCEPT-DEFAULT | fallback | an except block of any type that never raises and ends by returning or assigning None, a literal or an empty container | bare pass/continue (ruff S110/S112 cover those). `return None` from a specific `except` in a function hinted `-> T \| None`. An except that logs (`logger.*`, `warnings.warn`) or prints |
| SLOP-FB-ISINSTANCE-TYPED | fallback | `isinstance(p, T)` where `p` is a parameter already hinted as `T` | subclass checks (`exc: Exception` then `isinstance(exc, KeyError)`), unions, `Optional`, `Any`, unhinted parameters |
| SLOP-FB-TS-NULLISH-EMPTY | fallback | `?? {}`, `?? []` | |
| SLOP-FB-TS-EMPTY-CATCH | fallback | `catch {}`, `.catch(() => {})` and `=> null/undefined` | |
| SLOP-NC-DATE | comment | ISO or m/d/yyyy date in a comment or docstring | |
| SLOP-NC-TICKET | comment | `ABC-123` ID in a comment or docstring | UTF, ISO, SHA, RFC, PEP, CVE, HTTP and similar |
| SLOP-NC-NAME | comment | repo git author first name, or `[names] roster`, in a comment or docstring | |
| SLOP-NC-BANNER | comment | 5+ repeated `= # * ~ _ -` | |
| SLOP-NC-AGENT | comment | "claude", "as requested", "per billy/the user", "the user asked" | |
| SLOP-NC-HISTORY | comment | "used to", "no longer", "previously", "now uses" | |
| SLOP-GG-NOQA | gaming | `# noqa[: codes]` with nothing after it | |
| SLOP-GG-TYPE-IGNORE | gaming | `# type: ignore[...]` with nothing after it | |
| SLOP-GG-TS-IGNORE | gaming | `// @ts-ignore` or `@ts-expect-error` with no reason | |
| SLOP-GG-ESLINT-DISABLE | gaming | `eslint-disable*` without `-- reason` | |
| SLOP-GG-SKIP | gaming | `pytest.mark.skip/xfail`, `pytest.skip(`, `.only(`, `.skip(`, `xit(` | |
| SLOP-GG-DELETED-ASSERT | gaming | fewer asserts per Python test function name, or fewer `expect(` across touched TS test files | moves between touched files |
| SLOP-GG-CI-CONFIG | gaming | change to `.github/workflows`, `.gitlab-ci`, codecov, `.coveragerc`, or a coverage-threshold line | |

Comments come from Python `tokenize` and the TypeScript scanner (`ts_comments.cjs`: the repo's `typescript`, else the global npm one). Docstrings come from `ast`. No other string literal is checked, so uv script headers and SQL strings pass.

Not built yet: the tsc `noUnusedLocals` dead-code check for TypeScript (design phase 1, live-only).
