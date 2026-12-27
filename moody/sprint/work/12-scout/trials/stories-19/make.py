# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw "Eight socks" of `stories-18.md` with its second end: `python3 make.py <folder>`.

The first four pictures are those of `../stories-18/make.py`, without the green scarf nobody could name.
"""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "eighteen", Path(__file__).parent.parent / "stories-18" / "make.py"
)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
Panel, W, H, balloon = old.Panel, old.W, old.H, old.balloon
SLEEVE, RED = "#e8a020", "#d8304a"


def sleeve(p: Panel, *pts: tuple) -> None:
    """One arm of the octopus in its sleeve, with a sock at the last point."""
    p.line(*pts, w=30)
    p.line(*pts, fill=SLEEVE, w=24)
    p.dot(*pts[-1], 17, RED)


def socks() -> list:
    out = old.socks()[:3]
    p = Panel("#cfe4ee")
    p.box(-5, 150, W + 10, H, "#3f86b5")
    p.box(-5, 110, 180, 14, old.WOOD)
    p.person(110, 110, 95, SLEEVE, "front", hair="#eee")
    p.line((150, 60), (300, 20), fill="#6a4a2a", w=4)
    p.line((300, 20), (300, 235), w=2)
    old.washing(p, 250)
    old.octopus(p, 200, 370, 1.1, True)
    balloon(p, 330, 440, "BRRR!", 30, (250, 390))
    out.append(p)
    p = old.shore()
    old.fisher(p, 100, 302, 220, True, 0)
    old.octopus(p, 335, 330, 1.05, True)
    p.box(-5, 400, W + 10, 130, "#3f86b5")
    old.jumper(p, 215, 170, 0.75)
    balloon(p, 340, 225, "BRRR!", 24, (335, 275))
    out.append(p)
    p = Panel(old.NIGHT)
    p.dot(360, 60, 26, "#fff6d0")
    p.box(-5, 430, W + 10, 100, "#2a5a80")
    p.box(-5, 400, W + 10, 30, old.WOOD)
    p.dot(280, 215, 78, "#a24c9c", 84)
    for k in (-1, 1):
        p.dot(280 + 28 * k, 210, 17, "#fff")
        p.dot(280 + 28 * k, 213, 8, "#111")
    p.d.arc([255, 235, 305, 268], 0, 180, fill="#222", width=5)
    p.box(215, 285, 130, 115, SLEEVE)
    p.person(125, 430, 270, "#efe6d2", "down", hair="#eee")
    for i in range(4):
        y = 268 + 36 * i
        sleeve(p, (235, 300 + 25 * i), (150, y + 6), (62, y))
    for i in range(4):
        sleeve(p, (330, 300 + 24 * i), (365, 310 + 26 * i), (390, 300 + 30 * i))
    balloon(p, 150, 70, "WARM!", 34, (135, 160))
    balloon(p, 270, 105, "WARM!", 26, (280, 135))
    out.append(p)
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    pictures = socks()
    old.last.six.sheet(pictures[:4]).save(folder / "first.png")
    old.last.six.sheet(pictures).save(folder / "second.png")
