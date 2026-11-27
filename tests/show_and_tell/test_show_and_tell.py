import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/show-and-tell/scripts"
RENDER = SCRIPTS / "render.py"
HOOK = SCRIPTS / "stop_hook.py"
SAMPLE = Path(__file__).with_name("sample.json")
SID = "abc12345-test"


@pytest.fixture
def env(tmp_path):
    e = dict(os.environ, SHOW_AND_TELL_DIR=str(tmp_path / "out"), CLAUDE_CODE_SESSION_ID=SID)
    return e, tmp_path / "out"


def run(args, env, stdin=None):
    return subprocess.run([sys.executable, *map(str, args)], env=env, input=stdin, capture_output=True, text=True)


def write(tmp_path, content):
    p = tmp_path / "content.json"
    p.write_text(json.dumps(content) if not isinstance(content, str) else content)
    return p


def test_sample_renders_every_section(env):
    e, out = env
    r = run([RENDER, "render", SAMPLE], e)
    assert r.returncode == 0, r.stderr
    page = (out / f"{SID}.html").read_text()
    for text in ("Add a CSV export", "What we're working on", "Done, now, next", "How it fits together", "Decisions"):
        assert text in page
    assert "layout: elk" in page and "curve: step" in page
    assert 'http-equiv="refresh"' not in page
    assert json.loads((out / f"{SID}.content.json").read_text()) == json.loads(SAMPLE.read_text())


def test_user_text_and_mermaid_are_escaped(env, tmp_path):
    e, out = env
    content = {
        "goal": "<script>alert(1)</script>",
        "now": {"doing": "x & y"},
        "diagrams": [{"title": "t", "mermaid": 'flowchart LR\n  a["<b>"] --> b'}],
    }
    assert run([RENDER, "render", write(tmp_path, content)], e).returncode == 0
    page = (out / f"{SID}.html").read_text()
    assert "<script>alert" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "x &amp; y" in page
    assert "&lt;b&gt;" in page


def test_bad_content_lists_every_problem(env, tmp_path):
    e, out = env
    content = {"goal": "", "now": {}, "done": [{"step": "s", "status": "maybe"}], "next": "not a list"}
    r = run([RENDER, "render", write(tmp_path, content)], e)
    assert r.returncode == 2
    assert "SHOW_BAD_CONTENT" in r.stderr
    for field in ("goal", "now.doing", "done[0].status", "next"):
        assert field in r.stderr
    assert not out.exists() or not (out / f"{SID}.html").exists()


def test_broken_json_and_missing_file(env, tmp_path):
    e, _ = env
    assert "SHOW_BAD_JSON" in run([RENDER, "render", write(tmp_path, "{nope")], e).stderr
    assert "SHOW_NO_CONTENT" in run([RENDER, "render", tmp_path / "missing.json"], e).stderr


def test_no_session_id(env):
    e, _ = env
    del e["CLAUDE_CODE_SESSION_ID"]
    r = run([RENDER, "render", SAMPLE], e)
    assert r.returncode == 2 and "SHOW_NO_SESSION" in r.stderr


def test_rerender_keeps_numbered_snapshots(env):
    e, out = env
    for _ in range(3):
        assert run([RENDER, "render", SAMPLE], e).returncode == 0
    assert sorted(p.name for p in out.glob(f"{SID}.*.html")) == [f"{SID}.1.html", f"{SID}.2.html"]


def test_watched_page_reloads_itself(env):
    e, out = env
    assert run([RENDER, "watch", "--every", "3"], e).returncode == 0
    assert run([RENDER, "render", SAMPLE], e).returncode == 0
    assert 'http-equiv="refresh" content="30"' in (out / f"{SID}.html").read_text()
    assert run([RENDER, "unwatch"], e).returncode == 0
    assert not (out / f"{SID}.watch.json").exists()


def hook(e, **event):
    r = run([HOOK], e, stdin=json.dumps({"session_id": SID, **event}))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_hook_silent_without_opt_in(env):
    e, out = env
    assert hook(e) == ""
    assert not out.exists()


def test_hook_fires_on_every_nth_turn(env):
    e, _ = env
    run([RENDER, "watch", "--every", "3"], e)
    fired = [bool(hook(e)) for _ in range(7)]
    assert fired == [False, False, True, False, False, True, False]
    hook(e)
    out = json.loads(hook(e, stop_hook_active=False))
    assert out["decision"] == "block"
    assert "render.py" in out["reason"] and SID in out["reason"]


def test_hook_skips_turns_it_continued(env):
    e, out = env
    run([RENDER, "watch", "--every", "1"], e)
    assert hook(e, stop_hook_active=True) == ""
    assert json.loads((out / f"{SID}.watch.json").read_text())["turns"] == 0


def test_hook_ignores_garbage(env):
    e, _ = env
    assert run([HOOK], e, stdin="not json").returncode == 0
    assert hook(e, session_id="../etc") == ""


CHROME = next(
    (
        c
        for c in (
            os.environ.get("CHROME"),
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            shutil.which("google-chrome"),
            shutil.which("chromium"),
        )
        if c and Path(c).exists()
    ),
    None,
)


@pytest.mark.skipif(CHROME is None, reason="no Chrome to check diagram rendering")
def test_diagrams_draw_in_a_browser(env):
    e, out = env
    assert run([RENDER, "render", SAMPLE], e).returncode == 0
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--virtual-time-budget=20000",
        "--dump-dom",
        f"file://{out / f'{SID}.html'}",
    ]
    # Virtual time can run out before a cold CDN fetch lands, so a first miss gets two more tries.
    for _ in range(3):
        dom = subprocess.run(cmd, capture_output=True, text=True, timeout=90).stdout
        if 'data-mermaid="done"' in dom:
            break
    assert 'data-mermaid="done"' in dom, "mermaid never finished (offline, or the CDN import failed)"
    blocks = dom.count('class="mermaid"')
    assert blocks == len(json.loads(SAMPLE.read_text())["diagrams"])
    assert dom.count('data-processed="true"') == blocks
    assert "Syntax error" not in dom
    assert dom.count("<svg") >= blocks
