import json
import subprocess
import sys
from pathlib import Path

BOARD = Path(__file__).resolve().parents[2] / "skills/design-riff/scripts/board.py"


def run(*args):
    return subprocess.run([sys.executable, str(BOARD), *map(str, args)], capture_output=True, text=True)


def test_board_letters_variants_in_name_order(tmp_path):
    for name in ("b-tiles.html", "a-map.html", "board.html"):
        (tmp_path / name).write_text("<p>x</p>")
    r = run(tmp_path)
    assert r.returncode == 0, r.stderr
    page = (tmp_path / "board.html").read_text()
    assert "A. a-map" in page and "B. b-tiles" in page
    assert page.count('class="cell"') == 2


def test_variants_json_sets_order_and_escapes_labels(tmp_path):
    (tmp_path / "x.html").write_text("")
    (tmp_path / "y.html").write_text("")
    (tmp_path / "variants.json").write_text(
        json.dumps([{"file": "y.html", "name": "<Y>", "concept": "</script><b>"}, {"file": "x.html", "name": "X"}])
    )
    assert run(tmp_path).returncode == 0
    page = (tmp_path / "board.html").read_text()
    assert "A. &lt;Y&gt;" in page and "B. X" in page
    assert "</script><b>" not in page


def test_errors(tmp_path):
    assert "RIFF_NO_DIR" in run(tmp_path / "nope").stderr
    assert "RIFF_NO_VARIANTS" in run(tmp_path).stderr
    (tmp_path / "variants.json").write_text(json.dumps([{"file": "gone.html"}]))
    assert "RIFF_MISSING_FILE" in run(tmp_path).stderr
    (tmp_path / "variants.json").write_text("{bad")
    assert "RIFF_BAD_LIST" in run(tmp_path).stderr
