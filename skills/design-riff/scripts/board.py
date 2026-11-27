#!/usr/bin/env python3
"""Builds board.html for one /design-riff round: every variant page live in a frame, with tabs and a grid view.

  board.py <round-dir> [--open]

Variants are the round's *.html files (board.html excluded), lettered A, B, C in name order.
An optional <round-dir>/variants.json, a list of {"file", "name", "concept"}, sets their order and labels.
Errors print RIFF_<CODE>: <what> and a fix line, and exit 2.
"""

import argparse
import html
import json
import shutil
import string
import subprocess
import sys
from pathlib import Path

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Riff board: {title}</title>
<style>
:root {{ --bg:#f4f3ef; --ink:#1d1d1b; --muted:#6b6a64; --line:#dcdad3; --pick:#2b5fb8; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#141413; --ink:#ecebe6; --muted:#9a998f; --line:#34332f; --pick:#6f9be6; }} }}
* {{ box-sizing:border-box; }}
html, body {{ margin:0; height:100%; background:var(--bg); color:var(--ink); font:14px/1.4 -apple-system, system-ui, sans-serif; }}
body {{ display:flex; flex-direction:column; }}
nav {{ display:flex; gap:6px; align-items:center; padding:10px 14px; border-bottom:1px solid var(--line); flex-wrap:wrap; }}
nav b {{ margin-right:8px; }}
button {{ font:inherit; color:inherit; background:none; border:1px solid var(--line); border-radius:6px; padding:5px 10px; cursor:pointer; }}
button.on {{ border-color:var(--pick); color:var(--pick); font-weight:600; }}
.concept {{ color:var(--muted); padding:6px 14px; border-bottom:1px solid var(--line); min-height:30px; }}
.spacer {{ flex:1; }}
a {{ color:var(--pick); }}
#single {{ flex:1; display:flex; }}
#single iframe {{ flex:1; border:0; background:#fff; }}
#grid {{ flex:1; overflow:auto; display:none; grid-template-columns:repeat(auto-fill, minmax(460px, 1fr)); gap:16px; padding:16px; }}
body.grid #grid {{ display:grid; }}
body.grid #single, body.grid .concept {{ display:none; }}
.cell {{ border:1px solid var(--line); border-radius:8px; overflow:hidden; cursor:pointer; }}
.cell header {{ padding:6px 10px; border-bottom:1px solid var(--line); }}
.thumb {{ height:340px; overflow:hidden; position:relative; }}
.thumb iframe {{ width:1400px; height:1020px; border:0; transform:scale(.333); transform-origin:0 0; pointer-events:none; background:#fff; }}
</style></head><body>
<nav><b>{title}</b>{tabs}<span class="spacer"></span>
<button id="gridbtn">Grid (g)</button><a id="alone" target="_blank">open alone</a></nav>
<div class="concept" id="concept"></div>
<div id="single"><iframe id="frame" title="variant"></iframe></div>
<div id="grid">{cells}</div>
<script>
const V = {variants};
let cur = 0;
function show(i) {{
  cur = (i + V.length) % V.length;
  document.body.classList.remove("grid");
  document.getElementById("frame").src = V[cur].file;
  document.getElementById("alone").href = V[cur].file;
  document.getElementById("concept").textContent = V[cur].letter + ". " + V[cur].name + (V[cur].concept ? ": " + V[cur].concept : "");
  document.querySelectorAll("nav button[data-i]").forEach(b => b.classList.toggle("on", +b.dataset.i === cur));
}}
document.querySelectorAll("[data-i]").forEach(el => el.addEventListener("click", () => show(+el.dataset.i)));
document.getElementById("gridbtn").addEventListener("click", () => document.body.classList.toggle("grid"));
document.addEventListener("keydown", e => {{
  if (e.key === "ArrowRight") show(cur + 1);
  else if (e.key === "ArrowLeft") show(cur - 1);
  else if (e.key === "g") document.body.classList.toggle("grid");
  else {{ const i = "abcdefghijklmnopqrstuvwxyz".indexOf(e.key.toLowerCase()); if (i >= 0 && i < V.length) show(i); }}
}});
show(0);
</script></body></html>
"""


class RiffError(Exception):
    def __init__(self, code, what, fix):
        super().__init__(f"RIFF_{code}: {what}\nfix: {fix}")


def variants(round_dir):
    listing = round_dir / "variants.json"
    if listing.exists():
        try:
            items = json.loads(listing.read_text())
        except json.JSONDecodeError as e:
            raise RiffError("BAD_LIST", f"{listing}: {e}", "fix the JSON syntax") from None
        if not isinstance(items, list) or not all(
            isinstance(v, dict) and isinstance(v.get("file"), str) for v in items
        ):
            raise RiffError(
                "BAD_LIST", f"{listing} must be a list of objects with a file string", "see the format in board.py"
            )
        missing = [v["file"] for v in items if not (round_dir / v["file"]).is_file()]
        if missing:
            raise RiffError(
                "MISSING_FILE",
                f"variants.json names files that don't exist: {', '.join(missing)}",
                "fix the names or write the files",
            )
    else:
        items = [{"file": p.name} for p in sorted(round_dir.glob("*.html")) if p.name != "board.html"]
    if not items:
        raise RiffError("NO_VARIANTS", f"no variant .html files in {round_dir}", "write the variants first")
    if len(items) > 26:
        raise RiffError("TOO_MANY", f"{len(items)} variants, the board letters stop at Z", "split the round")
    return [
        {
            "letter": string.ascii_uppercase[i],
            "file": v["file"],
            "name": v.get("name") or Path(v["file"]).stem,
            "concept": v.get("concept", ""),
        }
        for i, v in enumerate(items)
    ]


def build(round_dir):
    vs = variants(round_dir)
    esc = html.escape
    tabs = "".join(f'<button data-i="{i}">{v["letter"]}. {esc(v["name"])}</button>' for i, v in enumerate(vs))
    cells = "".join(
        f'<div class="cell" data-i="{i}"><header><b>{v["letter"]}.</b> {esc(v["name"])}</header>'
        f'<div class="thumb"><iframe src="{esc(v["file"])}" loading="lazy" tabindex="-1" title="{esc(v["name"])}"></iframe></div></div>'
        for i, v in enumerate(vs)
    )
    data = json.dumps(vs).replace("</", "<\\/")
    page = PAGE.format(
        title=esc(round_dir.resolve().parent.name + " / " + round_dir.name), tabs=tabs, cells=cells, variants=data
    )
    out = round_dir / "board.html"
    out.write_text(page)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="board.py")
    p.add_argument("round_dir")
    p.add_argument("--open", action="store_true")
    args = p.parse_args(argv)
    d = Path(args.round_dir)
    try:
        if not d.is_dir():
            raise RiffError(
                "NO_DIR", f"{d} is not a folder", "pass the round folder, e.g. ~/.bstack/design-riff/<topic>/round-1"
            )
        out = build(d)
    except RiffError as e:
        print(e, file=sys.stderr)
        return 2
    print(out)
    if args.open and shutil.which("open"):
        subprocess.run(["open", str(out)], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
