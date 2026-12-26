# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V41's floor plan, drawn by CADCraft's command line from the `cadcraft` skill's own scripts.

The block library and the placing script are read out of `moody/skills/cadcraft/references/furnishing.md`,
so the flat (10 by 8 m, two bedrooms) is the skill's test flat, drawn here with CADCraft 0.20.1. Writes the
drawing as DXF, DWG, and PDF, and one SVG per layer in one shared window for the video to animate.

    /opt/moody-tools/bin/python make.py <cadcraft-cli> <drawing folder> <layer folder>
"""

import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[5] / "skills/cadcraft/references/furnishing.md"
LAYERS = {
    "A-WALL": (7, 0.5),
    "A-WALL-PATT": (7, 0.13),
    "A-DOOR": (3, 0.25),
    "A-GLAZ": (4, 0.25),
    "A-FURN": (8, 0.18),
    "A-EQPM": (8, 0.18),
    "A-ANNO-TEXT": (7, 0.18),
    "A-ANNO-DIMS": (2, 0.18),
    "A-ANNO-SYMB": (7, 0.18),
}
ROOMS = [
    ("BEDROOM 1", (5700, 4500, 9800, 7800), (7650, 4950)),
    ("BEDROOM 2", (200, 4500, 3400, 7800), (1900, 5300)),
    ("BATH", (3500, 4500, 5600, 7800), (4300, 6500)),
    ("LIVING / KITCHEN", (200, 200, 9800, 4400), (4600, 900)),
]
# What every exported image shows, in drawing units: the plan with its dimensions, north arrow, and scale bar.
WINDOW = "-500,-3200,12600,9500"


def run(cli: str, *args: str) -> list:
    """Runs `cadcraft-cli run` and returns the JSON results its commands printed."""
    done = subprocess.run([cli, "run", "--config-dir", "", *args], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"cadcraft-cli ended with {done.returncode}: {done.stderr[-800:]}")
    return [json.loads(line) for line in done.stdout.splitlines() if line.startswith(("{", "["))]


def cmd(command: str, **params: object) -> list[str]:
    """One `--cmd` argument pair."""
    return ["--cmd", f"{command} {json.dumps(params)}"]


def main() -> None:
    """Draws the plan, then exports the drawing and its layers."""
    cli, drawing, layers = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    drawing.mkdir(parents=True, exist_ok=True)
    layers.mkdir(parents=True, exist_ok=True)
    blocks = re.findall(r"```text\n(.*?)```", SKILL.read_text(encoding="utf-8"), re.S)
    library = next(b for b in blocks if "DOOR-700\n-200000,0" in b)
    placing = next(b for b in blocks if "-insert WINDOW 1200,0" in b)
    dxf = str(drawing / "flat.dxf")

    setup = []
    for name, (color, weight) in LAYERS.items():
        setup += cmd("layer.new", name=name, color=color, lineweight=weight)
    scripts = []
    for name, text in (("library", library), ("placing", placing)):
        path = layers / f"{name}.scr"
        path.write_text(text, encoding="utf-8")
        scripts += ["--script-file", str(path)]
    run(cli, "--metric", *setup, *scripts, "--save", dxf)

    walls = run(cli, dxf, *cmd("entities", layer="A-WALL"))[0]
    handles = [e["handle"] for e in (walls["entities"] if isinstance(walls, dict) else walls)]
    notes = cmd("layer.current", name="A-WALL-PATT") + cmd("hatch", handles=handles, pattern="SOLID")
    notes += cmd("layer.current", name="A-ANNO-TEXT")
    for name, (x0, y0, x1, y1), at in ROOMS:
        square = round((x1 - x0) * (y1 - y0) / 1e6, 2)
        measured = run(cli, dxf, *cmd("area", points=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]))[0]
        print(name, measured)
        notes += cmd("mtext", at=list(at), text=f"{name}\\P{square:.2f} m2", height=260, width=3200, attach=5)
    notes += cmd("text", at=[0, -1900], text="FLOOR PLAN - FURNITURE LAYOUT", height=300)
    notes += cmd("layer.current", name="A-ANNO-DIMS")
    notes += cmd("dimstyle", name="PLAN-50", current=True, DIMSCALE=120, DIMDEC=0, DIMBLK="_ARCHTICK", DIMTAD=1)
    notes += cmd("dimlinear", p1=[0, 0], p2=[1200, 0], at=[600, -650], rotation=0)
    notes += cmd("dimcontinue", points=[[3200, 0], [4600, 0], [6200, 0], [10000, 0]])
    notes += cmd("dimlinear", p1=[0, 0], p2=[10000, 0], at=[5000, -1300], rotation=0)
    notes += cmd("dimlinear", p1=[0, 8000], p2=[3400, 8000], at=[1700, 8600], rotation=0)
    notes += cmd("dimcontinue", points=[[5600, 8000], [10000, 8000]])
    notes += cmd("dimlinear", p1=[10000, 0], p2=[10000, 4400], at=[10650, 2200], rotation=90)
    notes += cmd("dimcontinue", points=[[10000, 8000]])
    notes += cmd("dimlinear", p1=[10000, 0], p2=[10000, 8000], at=[11250, 4000], rotation=90)
    run(cli, dxf, *notes, "--save", dxf, "--in-place")

    for out in ("flat.dwg", "flat.pdf"):
        run(cli, dxf, "--export", str(drawing / out))
    for name in LAYERS:
        hide = []
        for other in LAYERS:
            if other != name:
                hide += cmd("layer.set", name=other, on=False)
        hide += cmd("layer.current", name=name)
        run(cli, dxf, *hide, f"--window={WINDOW}", "--export", str(layers / f"{name}.svg"))


if __name__ == "__main__":
    main()
