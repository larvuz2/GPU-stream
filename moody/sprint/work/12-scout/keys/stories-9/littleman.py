# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real CADCraft copy the little man of a plan into a row and mirror one: `python3 littleman.py <cadcraft-cli> <folder>`.

CADCraft 0.20.1 (`src/cradle/render.sh` of seat 06 fetches it). Writes the drawing's picture after each step, and
prints how far each copy lies from where it should.
"""

import json
import subprocess
import sys
from pathlib import Path

GAP, MANY, TURNED = 900, 6, 3
NOSE = [[95, 1560], [150, 1530], [92, 1500]]
"""The man looks along +x; millimeters, 1.70 m tall with his hat."""


def run(cli: str, *args: str) -> list:
    done = subprocess.run(
        [cli, "run", "--config-dir", "", "--metric", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode:
        raise RuntimeError(done.stderr[-1500:] + done.stdout[-1500:])
    return [
        json.loads(line)
        for line in done.stdout.splitlines()
        if line.startswith(("{", "["))
    ]


def cmd(command: str, **params: object) -> list[str]:
    return [f"--cmd={command} {json.dumps(params)}"]


def man() -> list[str]:
    """Head, nose, hat, coat, legs, and an arm: six entities, handles 100 to 105."""
    return (
        cmd("circle", center=[0, 1520], radius=100)
        + cmd("pline", vertices=NOSE)
        + cmd(
            "pline",
            vertices=[
                [-130, 1600],
                [130, 1600],
                [70, 1610],
                [60, 1700],
                [-60, 1700],
                [-70, 1610],
            ],
            closed=True,
        )
        + cmd(
            "pline",
            vertices=[[-90, 1410], [90, 1410], [150, 760], [-150, 760]],
            closed=True,
        )
        + cmd("pline", vertices=[[-60, 760], [-60, 0], [30, 0]])
        + cmd("pline", vertices=[[60, 760], [60, 0], [150, 0]])
    )


def noses(result: list) -> list[list[float]]:
    """Each nose's root, tip, and root again, found by its three points."""
    found = []
    for e in result[-1]["entities"]:
        points = [v["p"] for v in e["geometry"].get("vertices", [])]
        if len(points) == 3 and min(p["y"] for p in points) > 1400:
            found.append([p["x"] for p in points])
    return sorted(found)


def main(cli: str, folder: Path) -> None:
    house = cmd(
        "pline", vertices=[[-700, 0], [-700, 2500], [-2100, 2500], [-2100, 0]]
    ) + cmd("dimlinear", p1=[-700, 0], p2=[-700, 2500], at=[-430, 1200], rotation=90)
    window = f"--window=-2600,-500,{GAP * MANY},3200"
    handles = [format(0x100 + k, "X") for k in range(6)]
    row = cmd(
        "-array", handles=handles, type="rectangular", rows=1, cols=MANY, colSpacing=GAP
    )
    run(cli, *man(), *house, window, "--export", str(folder / "man0.png"))
    before = run(cli, *man(), *row, *cmd("entities"))
    at = noses(before)
    print(
        "copies",
        len(at),
        "worst step off",
        max(abs(b[1] - a[1] - GAP) for a, b in zip(at, at[1:], strict=False)),
        "mm",
    )
    run(cli, *man(), *row, *house, window, "--export", str(folder / "man1.png"))
    middle = GAP * TURNED
    turned = [
        e["handle"] for e in before[-1]["entities"] if abs(centre(e) - middle) < GAP / 2
    ]
    turn = cmd("mirror", handles=turned, p1=[middle, 0], p2=[middle, 1000], erase=True)
    after = noses(run(cli, *man(), *row, *turn, *cmd("entities")))
    print("turned", len(turned), "lines; tips now at", [round(n[1]) for n in after])
    print(
        "off from the mirror image",
        abs(after[TURNED][1] - (2 * middle - at[TURNED][1])),
        "mm",
    )
    run(cli, *man(), *row, *turn, *house, window, "--export", str(folder / "man2.png"))


def centre(e: dict) -> float:
    g = e["geometry"]
    if "center" in g:
        return g["center"]["x"]
    xs = [v["p"]["x"] for v in g.get("vertices", [])]
    return (min(xs) + max(xs)) / 2


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
