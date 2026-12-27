# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real PhotoCraft's Spot Healing Brush take the marks off the photo: `python3 heal.py <photocraft-cli> <folder>`.

The folder holds `p0.png`. Each dab heals the picture the one before it left, in the order the film shows them, and
is saved as `p1.png` through `p14.png`: the mole, ten freckles, the scar, the nose, and the mouth.
"""

import json
import subprocess
import sys
from pathlib import Path

FRECKLES = [(300, 520, 11), (338, 548, 9), (278, 562, 10), (322, 585, 11), (368, 565, 8), (556, 510, 10), (628, 512, 11), (540, 558, 9), (660, 548, 9), (640, 600, 10)]
STROKES = (
    [([[606, 644]], 80)]
    + [([[x, y]], 3 * r) for x, y, r in FRECKLES]
    + [
        ([[555, 215], [583, 248], [598, 290]], 30),
        ([[450, 462], [450, 495], [450, 525], [450, 545]], 126),
        ([[362, 655], [405, 690], [450, 712], [495, 690], [538, 655]], 70),  # wider, and the brush copies an eye down
    ]
)


def main(cli: str, folder: Path) -> None:
    """Run the dabs one after another on the picture the last one saved."""
    for i, (points, size) in enumerate(STROKES, 1):
        params = json.dumps({"points": points, "size": size, "hardness": 80})
        command = [cli, "run", str(folder / f"p{i - 1}.png"), "--cmd", "paint.spotHealing", "--params", params]
        subprocess.run([*command, "--out", str(folder / f"p{i}.png")], check=True, capture_output=True)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
