# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write `track.glsl`: the levels of V07's track, one value for each sixteenth note, as `v07.glsl` reads them."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACK = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V07-track"
CELLS = 256
SIXTEENTH = 60.0 / 128.0 / 4.0


def main() -> None:
    """Pack low, mid, and high into one `uint` per cell, each scaled to its own loudest cell."""
    track = json.loads(subprocess.run(["git", "show", f"{TRACK}.json"], cwd=HERE, capture_output=True, check=True).stdout)
    fps = track["levels_fps"]
    bands = []
    for name in ("low", "mid", "high"):
        levels = track["levels"][name]
        cells = []
        for cell in range(CELLS):
            start = round(cell * SIXTEENTH * fps)
            part = levels[start : max(start + 1, round((cell + 1) * SIXTEENTH * fps))]
            cells.append(max(part, default=0.0))
        peak = max(cells)
        bands.append([round(255 * value / peak) for value in cells])
    words = [f"{low | mid << 8 | high << 16}u" for low, mid, high in zip(*bands)]
    lines = [", ".join(words[i : i + 8]) for i in range(0, CELLS, 8)]
    header = "// The track of V07 (V07-track.json, Sound designer): levels by sixteenth note, written by table.py.\n"
    (HERE / "track.glsl").write_text(f"{header}const uint LEVELS[{CELLS}] = uint[{CELLS}](\n" + ",\n".join(lines) + ");\n")


if __name__ == "__main__":
    main()
