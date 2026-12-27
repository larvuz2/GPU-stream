# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real CADCraft measure three fields: `python3 fence.py <cadcraft-cli> <folder>`.

CADCraft 0.20.1 (`src/cradle/render.sh` of seat 06 fetches it). Two fields with 100 m of fence each, and one with the
fences of both. Then the same 200 m as a circle. Prints what the Area command says, and
writes a picture of the two and of the one.
"""

import json
import math
import subprocess
import sys
from pathlib import Path

FIELDS = {"long": (0, 40, 45, 5), "square": (0, 0, 25, 25), "both": (0, 0, 50, 50)}


def run(cli: str, *args: str) -> list:
    done = subprocess.run(
        [cli, "run", "--config-dir", "", "--metric", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return [json.loads(x) for x in done.stdout.splitlines() if x.startswith("{")]


def cmd(command: str, **params: object) -> str:
    return f"--cmd={command} {json.dumps(params)}"


def field(name: str) -> str:
    x, y, w, h = FIELDS[name]
    return cmd(
        "pline",
        vertices=[[x, y], [x + w, y], [x + w, y + h], [x, y + h]],
        closed=True,
    )


def main(cli: str, folder: Path) -> None:
    for name in FIELDS:
        print(name, run(cli, field(name), cmd("area", handle="100"))[-1]["message"])
    ring = cmd("circle", center=[25, 25], radius=100 / math.pi)
    print("round", run(cli, ring, cmd("area", handle="100"))[-1]["message"])
    window = "--window=-5,-5,55,55"
    for name, fields in (("two", ("long", "square")), ("one", ("both",))):
        out = ["--export", str(folder / f"{name}.png")]
        run(cli, *map(field, fields), window, *out)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
