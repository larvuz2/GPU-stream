# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays four films and twelve invitation lines out for twelve readers.

`python3 make.py FROM TO`: FROM holds V75, V85, V87, and V88 as `.mp4`, `lines.json` lies beside this file. TO gets the stills of
each film, one a second and only from before its own line, and `readers.json`: which line each reader hears after which film,
in which order. Every line has four readers, and stands once in each place of the order.
"""

import collections
import json
import pathlib
import random
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
ENDS = {"V75": 19, "V85": 22, "V87": 21, "V88": 21}


def balanced() -> list[list[tuple[str, int]]]:
    """Twelve readers, each with four (film, line) pairs in the order shown: the order turns by one film for each three readers."""
    films, dice = list(ENDS), random.Random(27)
    readers = [
        [(films[(place + block) % 4], (k + place + block * ((place + block) % 4)) % 3) for place in range(4)]
        for block in range(4)
        for k in range(3)
    ]
    seen = collections.Counter((pair, place) for order in readers for place, pair in enumerate(order))
    assert len(seen) == 48 and set(seen.values()) == {1}
    dice.shuffle(readers)
    return readers


def main() -> None:
    """Writes the stills and the plan."""
    src, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    for film, end in ENDS.items():
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-t", str(end), "-i", str(src / f"{film}.mp4"), "-vf",
             "fps=1,scale=300:-1,tile=6x2:padding=6", "-q:v", "3", str(out / f"{film}-%d.jpg")],
            check=True,
        )
    lines = json.loads((HERE / "lines.json").read_text())
    readers = [[{"film": film, "line": line, "words": lines[film][line]["words"]} for film, line in order] for order in balanced()]
    (out / "readers.json").write_text(json.dumps(readers, indent=1))


main()
