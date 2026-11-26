"""Hook state machine and rule engine. Run: uv run --with pytest pytest tests/slop_gate"""

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

GATE = Path(__file__).resolve().parents[2] / "hooks" / "slop_gate"
sys.path.insert(0, str(GATE))
import critic  # noqa: E402  (path set above)
import replay  # noqa: E402  (path set above)
import slop_check  # noqa: E402  (path set above)
import slop_gate  # noqa: E402  (path set above)
import slop_label  # noqa: E402  (path set above)


@pytest.fixture
def gate(tmp_path, monkeypatch):
    home = tmp_path / "gate"
    monkeypatch.setenv("SLOP_GATE_HOME", str(home))
    monkeypatch.delenv("SLOP_GATE", raising=False)
    monkeypatch.delenv("SLOP_GATE_NESTED", raising=False)
    work = tmp_path / "work"
    work.mkdir()

    class G:
        def __init__(self):
            self.home, self.work, self.sid = home, work, "sess-1"

        def hook(self, name, extra=None, env=None):
            inp = {"session_id": self.sid, "cwd": str(work), **(extra or {})}
            r = subprocess.run(
                [sys.executable, str(GATE / "slop_gate.py"), name],
                input=json.dumps(inp),
                capture_output=True,
                text=True,
                env={**os.environ, **(env or {})},
            )
            return r

        def prompt(self, text="do it"):
            return self.hook("prompt", {"prompt": text})

        def edit(self, rel, content):
            p = work / rel
            ti = {"tool_name": "Write", "tool_input": {"file_path": str(p)}}
            self.hook("pre", ti)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
            self.hook("post", ti)

        def stop(self, message="done", active=False):
            return self.hook("stop", {"last_assistant_message": message, "stop_hook_active": active})

        def blocking(self, *rules):
            (home / "config.toml").parent.mkdir(parents=True, exist_ok=True)
            body = "\n".join(f'"{r}" = "blocking"' for r in rules)
            (home / "config.toml").write_text(f'[checks]\ndefault = "advisory"\n{body}\n')

        def findings(self, event="finding"):
            path = home / "findings.jsonl"
            return [d for d in map(json.loads, path.open()) if d["event"] == event] if path.exists() else []

        def state(self):
            return json.loads(slop_gate.state_path(self.sid).read_text())

    return G()


def rules(pairs, **kw):
    return sorted(f.rule for f in slop_check.check(pairs, **kw))


# ---------- engine ----------


def test_fixture_fires_every_rule_once():
    r = subprocess.run([sys.executable, str(GATE / "slop_check.py"), "--fixture"], capture_output=True, text=True)
    assert r.returncode == 1
    found = [json.loads(line)["rule"] for line in r.stdout.splitlines()]
    assert len(found) == len(set(found)) == 28


def test_rename_with_existing_violation_is_not_new():
    base = 'def old(x):\n    return getattr(x, "a", None)\n'
    cur = 'def new(x):\n    return getattr(x, "a", None)\n'
    assert rules([("m.py", base, cur)]) == []


def test_duplicate_violation_counts_once_more():
    line = '    return getattr(x, "a", None)\n'
    base = "def f(x):\n" + line
    cur = "def f(x):\n" + line + "\ndef g(x):\n" + line
    assert rules([("m.py", base, cur)]) == ["SLOP-FB-GETATTR"]


def test_move_between_touched_files_is_not_new():
    v = 'def f(x):\n    return getattr(x, "a", None)\n'
    assert rules([("a.py", v, ""), ("b.py", None, v)]) == []


def test_uv_header_and_sql_string_are_not_comments():
    text = (
        '# /// script\n# requires-python = ">=3.12"\n# dependencies = ["ruff"]\n# ///\n'
        'SQL = """\n-- loaded 2026-11-26 for OBS-12\nSELECT 1\n"""\nprint(SQL)\n'
    )
    assert rules([("s.py", None, text)]) == []


def test_docstring_with_date_is_flagged_and_plain_docstring_is_not():
    plain = 'def f():\n    """Return one."""\n    return 1\n'
    dated = 'def f():\n    """Return one. Added 2026-11-26."""\n    return 1\n'
    assert rules([("d.py", None, plain)]) == []
    assert rules([("d.py", None, dated)]) == ["SLOP-NC-DATE"]


def test_init_reexport_and_arg002_override_are_exempt():
    init = "from .mod import thing\n"
    cls = (
        "from base import Base\n\n\nclass Impl(Base):\n    def run(self, x):\n        return 1\n\n"
        "    def __exit__(self, a, b, c):\n        return None\n"
    )
    assert rules([("pkg/__init__.py", None, init), ("pkg/impl.py", None, cls)]) == []


def test_moving_a_test_between_files_is_not_a_deleted_assert():
    t = "def test_a():\n    assert 1\n    assert 2\n"
    assert rules([("tests/test_x.py", t, ""), ("tests/test_y.py", None, t)]) == []
    assert rules([("tests/test_x.py", t, "def test_a():\n    assert 1\n")]) == ["SLOP-GG-DELETED-ASSERT"]


def test_noqa_with_reason_passes():
    assert rules([("n.py", None, "import os  # noqa: F401 (re-exported for plugins)\n")]) == []


def test_secret_paths_are_never_checked():
    assert rules([(".env", None, "# 2026-11-26\n"), ("x/.env.local", None, "x = getattr(a, 'b', 1)\n")]) == []


# ---------- hooks ----------


def test_transient_import_across_two_edits_gives_no_finding(gate):
    gate.prompt()
    gate.edit("m.py", "import os\n\n\ndef f():\n    return 1\n")
    gate.edit("m.py", "import os\n\n\ndef f():\n    return os.sep\n")
    assert gate.stop().returncode == 0
    assert gate.findings() == []


def test_advisory_finding_is_logged_and_exit_0(gate):
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    r = gate.stop()
    assert r.returncode == 0 and r.stderr == ""
    [f] = gate.findings()
    assert (f["rule"], f["mode"], f["outcome"], f["id"]) == ("SLOP-FB-GETATTR", "advisory", "advisory", "S1")
    assert {"session_id", "turn_id", "repo", "model_id", "hash", "duration_ms", "file", "line"} <= f.keys()


def test_existing_file_violation_is_not_flagged(gate):
    (gate.work / "m.py").write_text('def f(x):\n    return getattr(x, "a", None)\n')
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n\n\ndef g():\n    return 2\n')
    gate.stop()
    assert gate.findings() == []


def test_blocking_finding_is_reported_until_cap_then_released(gate):
    gate.blocking("SLOP-FB-GETATTR")
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    first = gate.stop()
    assert first.returncode == 2 and "S1" in first.stderr and "slop-justify: <ID> <reason>" in first.stderr
    assert gate.stop(active=True).returncode == 2
    third = gate.stop(active=True)
    assert third.returncode == 0
    assert "unresolved after 2 retries" in json.loads(third.stdout)["systemMessage"]
    assert [d["outcome"] for d in gate.findings("outcome")] == ["unresolved_at_cap"]


def test_justified_finding_stops_blocking(gate):
    gate.blocking("SLOP-FB-GETATTR")
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    assert gate.stop().returncode == 2
    assert gate.stop("kept it.\nslop-justify: S1 requested by billy", active=True).returncode == 0
    assert [d["outcome"] for d in gate.findings("outcome")] == ["justified"]


def test_fixed_finding_is_logged_fixed(gate):
    gate.blocking("SLOP-FB-GETATTR")
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    assert gate.stop().returncode == 2
    gate.edit("m.py", "def f(x):\n    return x.a\n")
    assert gate.stop(active=True).returncode == 0
    assert [d["outcome"] for d in gate.findings("outcome")] == ["fixed"]


def test_new_prompt_resets_turn(gate):
    gate.blocking("SLOP-FB-GETATTR")
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    for _ in range(3):
        gate.stop(active=True)
    gate.prompt("next")
    s = gate.state()
    assert (s["reentries"], s["touched"], s["bases"], s["turn_id"]) == (0, [], {}, 2)


def test_parallel_post_hooks_record_both_paths(gate):
    gate.prompt()
    paths = [str(gate.work / f"f{i}.py") for i in range(8)]
    threads = [
        threading.Thread(target=gate.hook, args=("post", {"tool_name": "Edit", "tool_input": {"file_path": p}}))
        for p in paths
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(gate.state()["touched"]) == sorted(paths)


@pytest.mark.parametrize("name", ["prompt", "pre", "post", "stop", "session-end"])
def test_malformed_input_exits_0_and_writes_error(gate, name):
    r = subprocess.run(
        [sys.executable, str(GATE / "slop_gate.py"), name], input="{not json", capture_output=True, text=True
    )
    assert r.returncode == 0
    assert len(list((gate.home / "errors").iterdir())) == 1


def test_unknown_transcript_format_logs_parse_error(gate):
    transcript = gate.work / "t.jsonl"
    transcript.write_text('{"kind": "something new"}\n')
    gate.prompt()
    gate.edit("m.py", "x = 1\n")
    r = gate.hook("stop", {"transcript_path": str(transcript)})
    assert r.returncode == 0
    assert [d["reason"] for d in gate.findings("gate_error")] == ["transcript_parse"]


def test_justification_read_from_recorded_transcript(gate):
    gate.blocking("SLOP-FB-GETATTR")
    gate.prompt()
    gate.edit("m.py", 'def f(x):\n    return getattr(x, "a", None)\n')
    assert gate.stop().returncode == 2
    transcript = gate.work / "t.jsonl"
    msg = {
        "type": "assistant",
        "message": {
            "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": "slop-justify: S1 the attribute is optional upstream"}],
        },
    }
    transcript.write_text(json.dumps({"type": "user"}) + "\n" + json.dumps(msg) + "\n")
    assert gate.hook("stop", {"transcript_path": str(transcript), "stop_hook_active": True}).returncode == 0
    assert gate.findings("outcome")[0]["reason"] == "the attribute is optional upstream"


def test_gate_off_and_nested_do_nothing(gate):
    for env in ({"SLOP_GATE": "off"}, {"SLOP_GATE_NESTED": "1"}):
        assert gate.hook("prompt", {"prompt": "x"}, env=env).returncode == 0
    assert not slop_gate.state_path(gate.sid).exists()


def test_session_end_deletes_state(gate):
    gate.prompt()
    assert slop_gate.state_path(gate.sid).exists()
    gate.hook("session-end")
    assert not slop_gate.state_path(gate.sid).exists()


# ---------- critic and labels ----------


def test_critic_output_validation():
    touched = {"src/a.py"}
    good = {"path": "src/a.py", "line": 3, "tag": "unneeded field or state", "existing": "", "reason": "nobody asked"}
    out = critic.validate(
        "Here you go:\n"
        + json.dumps(
            {
                "candidates": [
                    good,
                    {**good, "path": "other.py"},
                    {**good, "tag": "made up"},
                    {**good, "line": "3"},
                    {**good, "reason": "x" * 201},
                ]
            }
        ),
        touched,
    )
    assert out == [good]
    with pytest.raises(ValueError):
        critic.validate("no json at all", touched)
    with pytest.raises(ValueError):
        critic.validate('{"candidates": "nope"}', touched)


def test_critic_stub_error_is_reported(tmp_path, monkeypatch):
    stub = tmp_path / "claude"
    stub.write_text("#!/bin/sh\necho not-json\n")
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    out = critic.run("do x", "+++ b/a.py\n+x = 1\n", str(tmp_path))
    assert out["candidates"] == [] and out["error"].startswith("JSONDecodeError")


def test_spike_decision_rules():
    def labels(critic_yes, control_yes, n=30):
        d = {}
        for i in range(n):
            d[(f"t{i}", "critic")] = "yes" if i < critic_yes else "no"
            d[(f"t{i}", "control")] = "yes" if i < control_yes else "no"
        return d

    assert slop_label.decide(labels(14, 0), 30)[2] == "drop critic"
    assert slop_label.decide(labels(15, 15), 30)[2] == "separate scope-agreement plan"
    assert slop_label.decide(labels(15, 14), 30)[2] == "keep critic"
    assert slop_label.decide(labels(3, 0, 5), 5)[1] == 3


def test_spike_labeling_appends_and_resumes(tmp_path):
    for t in ("a", "b"):
        (tmp_path / t).mkdir()
        (tmp_path / t / "label_item.json").write_text(
            json.dumps({"correction": "too much", "arms": {"critic": "- x", "control": "Will build"}})
        )
    answers = iter(["y", "n", "q"])
    slop_label.spike(tmp_path, read=lambda _: next(answers), out=open(os.devnull, "w"), seed=1)
    assert len((tmp_path / "labels.jsonl").read_text().splitlines()) == 2
    answers = iter(["n", "n"])
    slop_label.spike(tmp_path, read=lambda _: next(answers), out=open(os.devnull, "w"), seed=1)
    assert len(slop_label.load_labels(tmp_path / "labels.jsonl")) == 4


# ---------- replay ----------


def test_wilson_lower_bound_matches_hand_values():
    assert replay.wilson_lower(37, 50) == pytest.approx(0.6047, abs=1e-3)
    assert replay.wilson_lower(36, 50) < 0.60
    assert replay.wilson_lower(0, 0) == 0.0


def test_replay_labeling_replaces_unsure_and_report_counts(tmp_path, monkeypatch, capsys):
    labels, out = tmp_path / "labels", tmp_path / "out"
    labels.mkdir()
    out.mkdir()
    rows = [{"repo": "r", "sha": "a" * 40, "file": "x.py", "line": 0, "rule": "SLOP-FB-GETATTR"} for _ in range(60)]
    (labels / "SLOP-FB-GETATTR.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (out / "commits.jsonl").write_text("".join(json.dumps({"sha": str(i), "error": None}) + "\n" for i in range(400)))
    (out / "flags.jsonl").write_text("".join(json.dumps({"rule": "SLOP-FB-GETATTR"}) + "\n" for _ in range(100)))
    answers = iter(["u"] * 5 + ["s"] * 40 + ["c"] * 10)
    slop_label.replay(labels, read=lambda _: next(answers), out=open(os.devnull, "w"))
    done = [json.loads(line) for line in (labels / "SLOP-FB-GETATTR.jsonl").open()]
    assert [r.get("label") for r in done].count("unsure") == 5
    assert sum(r.get("label") in ("slop", "clean") for r in done) == 50
    replay.report(labels, [out])
    line = next(ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("SLOP-FB-GETATTR"))
    assert line.split()[1:6] == ["50", "40", "0.80", "0.67", "0.25"] and line.endswith("promote")


def test_findings_name_the_file_they_are_in():
    a = 'def f(x):\n    return getattr(x, "a", None)\n'
    found = slop_check.check([("a.py", None, a), ("b.json", None, "{}\n")])
    assert [(f.file, f.line) for f in found] == [("a.py", 2)]


def test_hasattr_is_flagged():
    assert rules([("h.py", None, 'def f(x):\n    return hasattr(x, "a")\n')]) == ["SLOP-FB-HASATTR"]


@pytest.mark.parametrize(
    "body,expected",
    [
        ("    except KeyError:\n        return None\n", ["SLOP-FB-EXCEPT-DEFAULT"]),
        ("    except KeyError:\n        out = {}\n        return out\n", []),
        ("    except KeyError:\n        x = []\n    return x\n", ["SLOP-FB-EXCEPT-DEFAULT"]),
        ("    except KeyError as e:\n        raise ValueError(k) from e\n", []),
        ("    except KeyError:\n        return compute(k)\n", []),
    ],
)
def test_except_that_falls_back_to_a_default(body, expected):
    text = "def f(d, k):\n    try:\n        return d[k]\n" + body
    assert rules([("e.py", None, text)]) == expected


@pytest.mark.parametrize(
    "ret,catch,value,expected",
    [
        ("-> int | None", "ValueError", "None", []),
        ("-> Optional[int]", "(ValueError, KeyError)", "None", []),
        ("-> int | None", "Exception", "None", ["BLE001", "SLOP-FB-EXCEPT-DEFAULT"]),
        ("-> int", "ValueError", "None", ["SLOP-FB-EXCEPT-DEFAULT"]),
        ("", "ValueError", "None", ["SLOP-FB-EXCEPT-DEFAULT"]),
        ("-> int | None", "ValueError", "0", ["SLOP-FB-EXCEPT-DEFAULT"]),
    ],
)
def test_none_is_allowed_only_when_the_return_hint_says_so(ret, catch, value, expected):
    text = f"def f(s) {ret}:\n    try:\n        return int(s)\n    except {catch}:\n        return {value}\n"
    assert rules([("e.py", None, text)]) == expected


@pytest.mark.parametrize(
    "sig,expected",
    [
        ("x: str", ["SLOP-FB-ISINSTANCE-TYPED"]),
        ("x: list[int]", []),
        ('x: "str"', []),
        ("x: str | None", []),
        ("x: Optional[str]", []),
        ("x: Any", []),
        ("x", []),
    ],
)
def test_isinstance_only_on_concretely_typed_params(sig, expected):
    text = f"def f({sig}):\n    return isinstance(x, str)\n"
    assert rules([("i.py", None, text)]) == expected


def test_isinstance_subclass_dispatch_is_not_flagged():
    text = "def f(exc: Exception):\n    return isinstance(exc, KeyError)\n"
    assert rules([("i.py", None, text)]) == []


def test_check_labels_reports_kept_and_lost_slop(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g + ["init", "-q"], check=True)
    (repo / "m.py").write_text("x = 1\n")
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "base"], check=True)
    (repo / "m.py").write_text(
        'def f(o):\n    return getattr(o, "a", None)\n\n\ndef g(o):\n    return hasattr(o, "b")\n'
    )
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "change"], check=True)
    sha = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    labels = tmp_path / "labels"
    labels.mkdir()
    row = {"repo": str(repo), "sha": sha, "file": "m.py"}
    (labels / "SLOP-FB-GETATTR.jsonl").write_text(
        json.dumps({**row, "rule": "SLOP-FB-GETATTR", "line": 2, "label": "slop"}) + "\n"
    )
    (labels / "SLOP-FB-HASATTR.jsonl").write_text(
        json.dumps({**row, "rule": "SLOP-FB-HASATTR", "line": 6, "label": "clean"}) + "\n"
    )
    assert replay.check_labels(labels) == 0
    monkeypatch.setattr(slop_check, "python_rules", lambda *a, **k: [])
    assert replay.check_labels(labels) == 1
    out = capsys.readouterr().out
    assert "LOST SLOP-FB-GETATTR" in out


@pytest.mark.parametrize(
    "handler,expected",
    [
        ("        logger.warning('bad %s', s)\n        return None\n", []),
        ("        print('refused', file=sys.stderr)\n        return 1\n", []),
        ("        warnings.warn('bad')\n        return 0\n", []),
        ("        return 0\n", ["SLOP-FB-EXCEPT-DEFAULT"]),
    ],
)
def test_an_except_that_logs_or_prints_is_not_silent(handler, expected):
    text = "def f(s):\n    try:\n        return int(s)\n    except ValueError:\n" + handler
    assert rules([("e.py", None, text)]) == expected


@pytest.mark.parametrize(
    "comment,expected",
    [
        ("# alice wants this kept", ["SLOP-NC-NAME"]),
        ("# deploys from the alice-dev branch", []),
        ("# see ~/.alice_rc", []),
    ],
)
def test_names_inside_hyphenated_words_are_not_flagged(comment, expected):
    text = f"x = 1  {comment}\n"
    assert [f.rule for f in slop_check.check([("n.py", None, text)], names=("alice",))] == expected
