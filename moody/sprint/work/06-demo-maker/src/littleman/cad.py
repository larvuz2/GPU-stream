# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real CADCraft copy V155's little man into a row of six and mirror three of them: `python3 cad.py <cadcraft-cli> <folder>`.

The man is drawn in CADCraft 0.20.1 as seven entities, arrayed with `-array`, and the fourth, second, and sixth
are mirrored about their own middles (the way the Scout tried it). The film's picture reads where each nose ended
up, so who looks where is CADCraft's result; writes it to `cad.json`. Poses and line widths are the film's own.
"""

import json
import subprocess
import sys
from pathlib import Path

GAP, MANY = 520, 6
TURNS = [3, 1, 5]
"""The men mirrored, in the order the film turns them."""


def cmd(command: str, **params: object) -> str:
    """One command line argument; `=` keeps a name that starts with a dash from being read as an option."""
    return f"--cmd={command} {json.dumps(params)}"


def run(cli: str, *args: str) -> list:
    """Run `cadcraft-cli run` in millimeters and return the results its commands printed."""
    done = subprocess.run([cli, "run", "--config-dir", "", "--metric", *args], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr[-1500:] + done.stdout[-1500:])
    return [json.loads(line) for line in done.stdout.splitlines() if line.startswith(("{", "["))]


def man() -> list[str]:
    """Head, nose, hat, coat, two legs, and an arm, 1.70 m tall, looking along +x."""
    lines = [
        ([[95, 1560], [150, 1530], [92, 1500]], False),
        ([[-130, 1600], [130, 1600], [70, 1610], [60, 1700], [-60, 1700], [-70, 1610]], True),
        ([[-90, 1410], [90, 1410], [150, 760], [-150, 760]], True),
        ([[-60, 760], [-60, 0], [30, 0]], False),
        ([[60, 760], [60, 0], [150, 0]], False),
        ([[0, 1330], [130, 1090], [190, 940]], False),
    ]
    return [cmd("circle", center=[0, 1520], radius=100)] + [cmd("pline", vertices=v, closed=c) for v, c in lines]


def noses(result: list) -> list[tuple[float, float]]:
    """Each man's middle and the way he looks (1 or -1), from his nose's three points, left to right."""
    found = []
    for entity in result[-1]["entities"]:
        points = [v["p"] for v in entity["geometry"].get("vertices", [])]
        if len(points) == 3 and min(p["y"] for p in points) > 1400:
            look = 1 if points[1]["x"] > points[0]["x"] else -1
            found.append((round(points[1]["x"] - 150 * look, 1), look))
    return sorted(found)


def main(cli: str, folder: Path) -> None:
    """Array, then mirror one man at a time, and record what CADCraft holds after each step."""
    handles = [format(0x100 + k, "X") for k in range(7)]
    steps = [*man(), cmd("-array", handles=handles, type="rectangular", rows=1, cols=MANY, colSpacing=GAP)]
    listing = run(cli, *steps, cmd("entities"))[-1]["entities"]

    def middle(entity: dict) -> float:
        geometry = entity["geometry"]
        if "center" in geometry:
            return geometry["center"]["x"]
        xs = [v["p"]["x"] for v in geometry["vertices"]]
        return (min(xs) + max(xs)) / 2

    states = [noses(run(cli, *steps, cmd("entities")))]
    for index in TURNS:
        x = GAP * index
        chosen = [e["handle"] for e in listing if abs(middle(e) - x) < GAP / 2]
        steps.append(cmd("mirror", handles=chosen, p1=[x, 0], p2=[x, 1000], erase=True))
        states.append(noses(run(cli, *steps, cmd("entities"))))
    for state in states:
        print(state)
    (folder / "cad.json").write_text(json.dumps({"states": states}))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
