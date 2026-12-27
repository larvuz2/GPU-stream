# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the cards V137, V136, and V146 as six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py`, and leaves `first.png` and `second.png` per card.
"""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "six", Path(__file__).parent.parent / "stories-6" / "make.py"
)
six = importlib.util.module_from_spec(spec)
spec.loader.exec_module(six)
Panel, W = six.Panel, six.W
SHIRT, GUEST, COIN, WATER = "#2f2f38", "#3c8f6a", "#f0c030", "#8ecbe8"


def face(p: Panel, x: float, y: float, r: float, look: int, sad: bool) -> None:
    """A head seen from the side of the table, its eyes turned toward `look`."""
    p.dot(x, y, r, "#f0c09a")
    p.d.pieslice(
        [x - r * 1.05, y - r * 1.1, x + r * 1.05, y + r * 0.8], 180, 360, fill="#3a2a20"
    )
    for k in (-0.35, 0.35):
        p.dot(x + r * k, y + r * 0.1, r * 0.17, "#ffffff")
        p.dot(x + r * k + look * r * 0.08, y + r * 0.14, r * 0.08, "#111")
    box = [x - r * 0.35, y + r * 0.4, x + r * 0.35, y + r * 0.8]
    p.d.arc(box, 180 if sad else 0, 360 if sad else 180, fill="#222", width=4)


def cup(p: Panel, water: bool, coin: bool, pour: bool = False) -> None:
    """Into the cup over its near rim, as the waiter sees it from one unmoved place."""
    p.box(-5, 330, W + 10, 200, "#c99a68")
    p.poly([(80, 190), (340, 190), (310, 440), (110, 440)], "#ffffff")
    p.dot(210, 190, 130, "#e9e9ee", 62)
    if water:
        p.dot(210, 184, 118, WATER, 46)
    if coin:
        p.dot(210, 172, 46, COIN, 17)
    p.d.arc([80, 128, 340, 252], 0, 180, fill="#222", width=5)
    if pour:
        p.poly([(300, 10), (420, -20), (420, 90), (330, 70)], "#b8c4cc")
        p.poly([(300, 20), (322, 50), (262, 178), (246, 178)], WATER)


def cafe() -> Panel:
    p = Panel("#f3dfc0")
    p.box(-5, 370, W + 10, 160, "#c99a68")
    return p


def cut(water: bool) -> Panel:
    """The cup cut open from the side, the eye above at the left, the coin at the far side of the bottom."""
    p = Panel("#f3dfc0")
    p.box(-5, 440, W + 10, 90, "#c99a68")
    if water:
        p.d.rectangle([190, 262, 370, 432], fill=WATER)
    p.line((186, 230), (186, 436), (374, 436), (374, 230), fill="#666", w=11)
    p.box(320, 418, 48, 12, COIN)
    p.d.ellipse([22, 40, 82, 76], fill="#ffffff", outline="#222", width=3)
    p.dot(60, 58, 11, "#222")
    if water:
        p.line((344, 416), (240, 262), fill="#d8304a", w=5)
        p.line((240, 262), (72, 66), fill="#d8304a", w=5)
    else:
        p.line((344, 416), (194, 268), fill="#d8304a", w=5)
    return p


def coin() -> list:
    p1 = cafe()
    face(p1, 110, 170, 62, 1, True)
    p1.poly([(50, 232), (170, 232), (190, 400), (30, 400)], SHIRT)
    p1.line((170, 280), (232, 330), fill=SHIRT, w=22)
    p1.poly([(212, 300), (262, 268), (292, 326), (242, 352)], "#ffffff")
    face(p1, 340, 210, 52, -1, False)
    p1.poly([(290, 262), (390, 262), (405, 400), (275, 400)], GUEST)
    p2 = Panel("#f3dfc0")
    cup(p2, False, False)
    p3 = Panel("#f3dfc0")
    cup(p3, True, False, True)
    p4 = Panel("#f3dfc0")
    cup(p4, True, True)
    p5 = cut(True)
    p6 = cafe()
    for x, y in ((50, 420), (120, 470), (300, 480), (370, 420), (220, 500)):
        p6.poly([(x - 26, y - 34), (x + 26, y - 34), (x + 20, y), (x - 20, y)], "#fff")
        p6.dot(x, y - 34, 26, WATER, 8)
    p6.person(210, 400, 260, SHIRT, "front", hair="#3a2a20")
    p6.poly([(300, 190), (350, 160), (372, 205), (322, 225)], "#b8c4cc")
    p6.line((304, 200), (300, 440), fill=WATER, w=8)
    return [p1, p2, p3, p4, p5, p6]


def meadow(tip: float) -> Panel:
    """The meadow with the umbrella planted, seen from above the shoulder; its shadow ends at x = `tip`."""
    p = Panel("#cfe6f2")
    p.box(-5, 170, W + 10, 360, "#8fbc6e")
    p.line((210, 400), (tip, 300), fill="#4f7a3c", w=15)
    p.line((210, 400), (210, 200), fill="#7a3fa0", w=17)
    p.line((210, 205), (210, 170), (228, 160), (240, 175), fill="#5a3820", w=7)
    return p


def pebble(p: Panel, x: float) -> None:
    p.dot(x, 300, 12, "#ffffff", 9)


def lost(p: Panel, x: float, y: float, s: float, half: int, coat: str) -> None:
    """A grown-up with half a map, as torn from the other half."""
    p.person(x, y, s, coat, "front", hair="#222", sad=True)
    p.poly(
        [
            (x + half * 0.12 * s, y - 0.7 * s),
            (x + half * 0.5 * s, y - 0.66 * s),
            (x + half * 0.5 * s, y - 0.36 * s),
            (x + half * 0.14 * s, y - 0.4 * s),
        ],
        "#f5e7a8",
    )


def umbrella() -> list:
    p1 = Panel("#cfe6f2")
    p1.box(-5, 330, W + 10, 200, "#8fbc6e")
    lost(p1, 70, 450, 230, 1, "#c0503a")
    lost(p1, 350, 450, 230, -1, "#3c6fb0")
    p1.person(210, 480, 140, "#f2b632", hair="#8a4a20")
    p1.line((250, 480), (250, 380), fill="#7a3fa0", w=11)
    p2 = meadow(130)
    pebble(p2, 130)
    p2.person(70, 420, 170, "#f2b632", hair="#8a4a20")
    p3 = meadow(175)
    pebble(p3, 130)
    lost(p3, 60, 250, 120, 1, "#c0503a")
    lost(p3, 355, 250, 120, -1, "#3c6fb0")
    p3.person(330, 480, 170, "#f2b632", hair="#8a4a20")
    p4 = meadow(230)
    pebble(p4, 130)
    pebble(p4, 230)
    p4.person(340, 430, 170, "#f2b632", hair="#8a4a20")
    p5 = meadow(230)
    p5.line((130, 300), (290, 300), fill="#d8304a", w=8)
    p5.poly([(290, 282), (325, 300), (290, 318)], "#d8304a")
    pebble(p5, 130)
    pebble(p5, 230)
    six.text(p5, 95, 262, "W", 34)
    six.text(p5, 350, 262, "E", 34)
    p5.person(345, 500, 150, "#f2b632", "front", hair="#8a4a20")
    p6 = Panel("#cfe6f2")
    p6.box(-5, 250, W + 10, 280, "#8fbc6e")
    p6.person(345, 430, 160, "#f2b632", hair="#8a4a20")
    p6.line((370, 340), (320, 260), fill="#7a3fa0", w=11)
    six.text(p6, 385, 215, "E", 34)
    lost(p6, 70, 450, 200, 1, "#c0503a")
    lost(p6, 200, 440, 200, 1, "#3c6fb0")
    return [p1, p2, p3, p4, p5, p6]


def hippo(p: Panel, x: float, y: float) -> None:
    """The hippo asleep on the plank, its belly at (x, y), in a nightcap."""
    p.dot(x, y - 42, 72, "#9a8fb0", 42)
    p.dot(x - 72, y - 34, 36, "#a89dbe", 28)
    p.line((x - 92, y - 46), (x - 76, y - 42), w=4)
    p.poly([(x - 92, y - 58), (x - 48, y - 62), (x - 40, y - 108)], "#4a78d0")
    p.dot(x - 40, y - 108, 9, "#ffffff")
    six.text(p, x - 95, y - 105, "z z", 26)


def porters(red: float, blue: float, mover: int, shut: bool = False) -> Panel:
    """The plank on two heads; `mover` is 0 for red, 1 for blue, and -1 when neither walks."""
    p = Panel("#cfe6f2")
    p.box(-5, 440, W + 10, 90, "#d8bd8a")
    for i, (x, coat) in enumerate(((red, "#c0503a"), (blue, "#3c6fb0"))):
        p.person(x, 480, 200, coat, "up", hair=coat, sad=i != mover and not shut)
        if i == mover:
            k = 1 if i == 0 else -1
            for j in range(3):
                y = 380 + 22 * j
                p.line((x - k * 46, y), (x - k * 78, y), w=4)
        elif not shut:
            for k in (-1, 1):
                p.line((x + k * 38, 290), (x + k * 52, 278), fill="#3878c0", w=5)
    p.box(12, 262, 396, 16, "#a5743c")
    hippo(p, 122, 262)
    return p


def plank() -> list:
    p1 = porters(40, 380, -1)
    p2 = porters(40, 245, 1)
    p3 = porters(85, 245, 0)
    p4 = porters(85, 185, 1)
    p5 = porters(104, 158, -1, True)
    p6 = Panel("#f3dfc0")
    p6.box(20, 250, 380, 14, "#a5743c")
    p6.poly([(20, 215), (74, 215), (88, 330), (6, 330)], "#e0b050")
    for x in (118, 146):
        p6.box(x, 266, 24, 190, "#f0c09a")
        p6.box(x + 4, 270, 16, 22, "#fbe0d0")
    p6.box(98, 440, 92, 90, "#f0c09a")
    return [p1, p2, p3, p4, p5, p6]


if __name__ == "__main__":
    for name, story in (("a", coin), ("b", umbrella), ("c", plank)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
