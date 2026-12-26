"""V95's part: a phone holder drawn and constrained in CADCraft, and solved by CADCraft at any width.

The holder is a U seen from the front, with a foot on each side and a screw hole in each foot. Every point is
tied to one named parameter, ``wide``, the width of the slot, so that changing that one number makes CADCraft
solve the walls, the feet, the round corners, and the holes again. Nothing here moves a point by itself: the
film's frames are read back from CADCraft, one solution per width.

    /opt/moody-tools/bin/python -I part.py <cadcraft-cli> <out folder>
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def run(cli: str, *args: str) -> list:
    """Runs ``cadcraft-cli run`` and returns the JSON results its commands printed."""
    done = subprocess.run([cli, "run", "--config-dir", "", *args], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"cadcraft-cli ended with {done.returncode}: {done.stderr[-1500:]} {done.stdout[-1500:]}")
    return [json.loads(line) for line in done.stdout.splitlines() if line.startswith(("{", "["))]


def cmd(command: str, **params: object) -> list[str]:
    """One ``--cmd`` argument pair."""
    return ["--cmd", f"{command} {json.dumps(params)}"]


# The holder in millimeters: wall thickness, wall height to the start of its round top, and the length of a foot.
WALL, DEEP, FOOT = 10, 50, 20
WIDTHS = range(71, 241)


def draw(cli: str, path: str) -> None:
    """Draws the holder at a 71 mm slot, ties every point of it to the parameter ``wide``, and saves it."""
    x = 71 / 2
    end, outer = x + WALL + FOOT, x + WALL
    points = [(-end, 0), (end, 0), (end, WALL), (outer, WALL), (outer, DEEP), (x, DEEP), (x, WALL), (-x, WALL),
              (-x, DEEP), (-outer, DEEP), (-outer, WALL), (-end, WALL)]
    # A bulge of 1 makes the top of each wall a half circle, which follows the two vertices it spans.
    vertices = [{"p": list(p), "bulge": 1.0} if i in (4, 8) else list(p) for i, p in enumerate(points)]
    a = cmd("pline", vertices=vertices, closed=True)  # handle 100
    a += cmd("circle", center=[-end + FOOT / 2, WALL / 2], radius=3)  # 101
    a += cmd("circle", center=[end - FOOT / 2, WALL / 2], radius=3)  # 102
    a += cmd("line", points=[[0, 0], [0, 20]])  # 103, the middle, which stays
    a += cmd("gcfix", h1="103", p1="start") + cmd("gcfix", h1="103", p1="end")
    a += cmd("autoconstrain", handles=["100"], types=["horizontal", "vertical"])
    a += cmd("parameters", name="wide", value=71)

    def across(h1: str, p1: str, h2: str, p2: str, **size: object) -> list[str]:
        return cmd("dchorizontal", h1=h1, p1=p1, h2=h2, p2=p2, **size)

    def up(h1: str, p1: str, h2: str, p2: str, **size: object) -> list[str]:
        return cmd("dcvertical", h1=h1, p1=p1, h2=h2, p2=p2, **size)

    a += across("103", "start", "100", "v6", expr="wide/2") + across("100", "v7", "103", "start", expr="wide/2")
    a += across("100", "v6", "100", "v3", value=WALL) + across("100", "v10", "100", "v7", value=WALL)
    a += across("100", "v3", "100", "v2", value=FOOT) + across("100", "v11", "100", "v10", value=FOOT)
    a += up("100", "v1", "100", "v2", value=WALL) + up("103", "start", "100", "v0", value=0)
    a += up("100", "v6", "100", "v5", value=DEEP - WALL) + up("100", "v7", "100", "v8", value=DEEP - WALL)
    a += across("101", "center", "100", "v10", value=FOOT / 2) + across("100", "v3", "102", "center", value=FOOT / 2)
    a += up("100", "v0", "101", "center", value=WALL / 2) + up("100", "v1", "102", "center", value=WALL / 2)
    run(cli, "--metric", *a, "--save", path)


def main() -> None:
    """Draws the part, has CADCraft solve it at every width, and exports its own picture of the 79 mm one."""
    cli, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    dxf = str(out / "holder.dxf")
    draw(cli, dxf)
    steps = []
    for width in WIDTHS:
        steps += cmd("parameters", name="wide", value=width) + cmd("entities")
    solved = [r["entities"] for r in run(cli, dxf, *steps) if "entities" in r]
    shapes = {}
    for width, (outline, left, right, _) in zip(WIDTHS, solved, strict=True):
        shapes[width] = {
            "outline": [[v["p"]["x"], v["p"]["y"], v["bulge"]] for v in outline["geometry"]["vertices"]],
            "holes": [[c["geometry"]["center"]["x"], c["geometry"]["center"]["y"], c["geometry"]["radius"]]
                      for c in (left, right)],
        }
    (out / "shapes.json").write_text(json.dumps(shapes), encoding="utf-8")
    shown = cmd("parameters", name="wide", value=79)
    shown += cmd("layer.new", name="DIMS", color="yellow") + cmd("layer.current", name="DIMS")
    shown += cmd("dimstyle", name="BIG", current=True, DIMSCALE=2.2, DIMDEC=0)
    shown += cmd("dimlinear", p1=[-39.5, DEEP], p2=[39.5, DEEP], at=[0, DEEP + 22], rotation=0)
    shown += cmd("dimlinear", p1=[-39.5 - WALL - FOOT, 0], p2=[39.5 + WALL + FOOT, 0], at=[0, -16], rotation=0)
    run(cli, dxf, *shown, "--export", str(out / "cadcraft.png"))


if __name__ == "__main__":
    main()
