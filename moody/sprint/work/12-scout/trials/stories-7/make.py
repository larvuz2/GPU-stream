# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the new versions of stories 4 and 1, and story 3, of `stories-6.md`: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py`, and leaves `first.png` and `second.png` per story.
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
SHADE = "#4a5240"


def clouds(p: Panel) -> None:
    for x, y, r in ((40, 40, 60), (130, 25, 65), (230, 35, 60), (330, 25, 70)):
        p.d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill="#56606e")


def twig(p: Panel, x: float, y: float, s: float) -> None:
    p.line((x - 75 * s, y + 18 * s), (x + 75 * s, y - 18 * s), fill="#6b4a22", w=13)
    p.line((x - 45 * s, y + 10 * s), (x - 60 * s, y - 18 * s), fill="#6b4a22", w=6)
    p.dot(x - 62 * s, y - 24 * s, 9 * s, "#6fae3c")


def wind() -> list:
    p1 = six.farm(-1)
    six.cock(p1, 210, 112, 1, 1)
    six.hen(p1, 368, 455, -1)
    p2 = six.farm(1)
    six.cock(p2, 210, 112, 1, -1)
    six.hen(p2, 52, 455, 1)
    p3 = Panel("#9fb4c4")
    clouds(p3)
    p3.box(-5, 430, W + 10, 100, "#8fbc6e")
    six.hen(p3, 50, 500, 1)
    p3.poly([(110, 530), (270, 400), (430, 530)], "#8a4a3a")
    six.cock(p3, 270, 250, 2.4, -1)
    twig(p3, 118, 172, 0.9)
    p4 = six.farm(-1, True)
    clouds(p4)
    six.cock(p4, 210, 112, 1, -1)
    twig(p4, 210, 153, 0.35)
    p5 = six.farm(-1)
    six.cock(p5, 210, 112, 1, -1)
    twig(p5, 210, 153, 0.35)
    six.hen(p5, 368, 455, -1)
    return [p1, p2, p3, p4, p5, six.wind()[5]]


def baker(p: Panel, x: float, y: float, s: float, arms: str, sad: bool) -> None:
    p.person(x, y, s, "#f6f6f6", arms, hair="#ffffff", sad=sad)


def ears(p: Panel, x: float, y: float, s: float) -> None:
    """Three whole ears of wheat."""
    for k in (-1, 0, 1):
        tip = x + k * 26 * s
        p.line((x + k * 10 * s, y), (tip, y - 70 * s), fill="#b98a2a", w=int(4 * s))
        for j in range(4):
            for side in (-1, 1):
                p.dot(
                    tip + side * 6 * s, y - (70 + 11 * j) * s, 5 * s, "#e0ac3c", 8 * s
                )


def mill() -> list:
    man = "#3c6fb0"
    p1 = six.hill(None, True)
    six.stone(p1, 262, 146, 44, 0)
    p1.person(190, 270, 100, man, "up")
    six.ribbon(p1, 190, 200, 13)
    p2 = six.hill("#8d8d92", True)
    six.stone(p2, 150, 385, 30, 0.1)
    p2.dot(205, 385, 16, six.FLOUR, 11)
    baker(p2, 40, 480, 70, "up", False)
    p2.person(322, 170, 100, man, "up", sad=True)
    six.ribbon(p2, 322, 100, 13)
    p3 = six.hill("#8d8d92", True)
    six.stone(p3, 215, 192, 44, 0.6)
    p3.person(140, 320, 100, man, "up", sad=True)
    six.ribbon(p3, 140, 250, 13)
    baker(p3, 40, 490, 70, "down", False)
    p4 = six.hill("#8d8d92", False)
    six.stone(p4, 372, 97, 42, 0.9)
    six.ribbon(p4, 372, 97, 42)
    p4.person(300, 168, 100, man, "down")
    p5 = Panel("#bfe0f0")
    p5.box(-5, 380, W + 10, 160, "#86b46a")
    p5.box(20, 330, 220, 90, "#8d8d92")
    for x in (65, 130, 195):
        ears(p5, x, 335, 0.9)
    p5.box(20, 420, 220, 14, six.FLOUR)
    baker(p5, 325, 480, 230, "front", True)
    p5.box(265, 338, 130, 12, "#6d6d72")
    p6 = six.hill(six.FLOUR, True)
    six.stone(p6, 150, 372, 36, 0.9)
    p6.person(300, 168, 100, man, "front")
    p6.dot(326, 112, 11, "#d99a4a", 8)
    p6.dot(375, 118, 34, "#d99a4a", 22)
    six.ribbon(p6, 375, 118, 34)
    baker(p6, 44, 480, 90, "up", False)
    return [p1, p2, p3, p4, p5, p6]


def shadow(p: Panel, x: float, y: float, s: float, wave: bool, arm: float = 0) -> None:
    """Her shadow on the ground, from the lower edge upward: a large hat, two elbows out, or an arm that waves."""
    d = p.d
    d.polygon(
        [
            (x - 34 * s, y),
            (x - 22 * s, y - 62 * s),
            (x + 22 * s, y - 62 * s),
            (x + 34 * s, y),
        ],
        fill=SHADE,
    )
    d.ellipse([x - 17 * s, y - 92 * s, x + 17 * s, y - 56 * s], fill=SHADE)
    d.ellipse([x - 44 * s, y - 92 * s, x + 44 * s, y - 76 * s], fill=SHADE)
    d.ellipse([x - 22 * s, y - 108 * s, x + 22 * s, y - 78 * s], fill=SHADE)
    w = int(11 * s)
    d.line(
        [(x - 20 * s, y - 54 * s), (x - 52 * s, y - 50 * s), (x - 16 * s, y - 72 * s)],
        fill=SHADE,
        width=w,
    )
    hand = (
        (x + (56 + arm) * s, y - 112 * s) if wave else (x + 16 * s, y - (72 + arm) * s)
    )
    d.line(
        [(x + 20 * s, y - 54 * s), (x + 52 * s, y - (50 + arm) * s), hand],
        fill=SHADE,
        width=w,
    )
    if wave:
        r = 9 * s
        d.ellipse([hand[0] - r, hand[1] - r, hand[0] + r, hand[1] + r], fill=SHADE)


def photo(kind: str, wave: bool = False, arm: float = 0) -> Panel:
    """One page of the album with one photo; her shadow lies along its lower edge."""
    p = Panel("#6b4a3a")
    ground = {"beach": "#ecd9a0"}.get(kind, "#a9c987")
    p.box(30, 40, 360, 400, "#d5e6ec")
    p.box(30, 230, 360, 210, ground)
    if kind == "wedding":
        p.person(150, 330, 150, "#ffffff", hair="#8a4a20")
        p.person(230, 330, 160, "#333344", hair="#222222")
        for i, (x, y) in enumerate(((330, 300), (345, 262), (362, 230))):
            p.box(x - 28 + 6 * i, y, 56 - 12 * i, 34, "#fff4f6")
    elif kind == "beach":
        p.box(30, 190, 360, 44, "#5fa8cc")
        p.person(120, 330, 130, "#d8503a", "up")
        p.person(210, 330, 90, "#e0a030", "up", hair="#8a4a20")
        p.dot(320, 312, 34, "#c98a4a", 17)
        p.dot(352, 288, 15, "#c98a4a")
        p.dot(372, 292, 12, "#e04a5a")
    else:
        p.box(60, 110, 150, 125, "#d8a070")
        p.box(115, 170, 40, 65, "#6a4a30")
        p.person(270, 330, 110, "#3c6fb0", hair="#8a4a20")
        p.box(296, 262, 26, 52, "#e04a5a")
        p.person(150, 330, 150, "#d8503a")
    shadow(p, 215, 438, 1, wave, arm)
    for x, y in ((30, 40), (390, 40), (30, 440), (390, 440)):
        p.dot(x, y, 9, "#2a1c16")
    return p


def grandma(p: Panel, x: float, y: float, s: float, arms: str) -> None:
    p.person(x, y, s, "#7a4fa0", arms, hair="#e6e6e6")


def finger(p: Panel, x: float, y: float) -> None:
    p.line((x, y), (x + 55, y + 120), fill="#f0c09a", w=26)


def album() -> list:
    p1 = photo("wedding")
    finger(p1, 240, 215)
    p2 = Panel("#f0dfc4")
    grandma(p2, 285, 480, 300, "up")
    p2.line((240, 270), (285, 320), (330, 270), w=3)
    p2.box(255, 315, 60, 40, "#333333")
    p2.dot(285, 335, 14, "#9fb4c4")
    p2.person(105, 480, 190, "#3c8f6a", "front", hair="#8a4a20")
    p2.box(45, 372, 120, 60, "#6b4a3a")
    p2.box(55, 380, 45, 42, "#d5e6ec")
    p2.box(110, 380, 45, 42, "#d5e6ec")
    p3 = photo("beach", arm=8)
    p4 = photo("school", arm=-6)
    p5 = photo("school", arm=-6)
    finger(p5, 262, 350)
    p5.dot(85, 385, 72, "#b98a4a", 20)
    p5.dot(85, 368, 36, "#b98a4a", 28)
    p5.d.line([(51, 376), (119, 376)], fill="#7a2f35", width=9)
    p5.line((40, 520), (62, 398), fill="#f0c09a", w=24)
    p6 = Panel("#f0dfc4")
    for i, kind in enumerate(("wedding", "beach", "school")):
        im = photo(kind, True, (-14, 4, 22)[i]).im.crop((25, 35, 396, 446))
        im = im.resize((134, 200))
        p6.im.paste(im, (5 + 138 * i, 24))
    grandma(p6, 300, 515, 220, "up")
    p6.person(120, 515, 160, "#3c8f6a", "up", hair="#8a4a20")
    return [p1, p2, p3, p4, p5, p6]


if __name__ == "__main__":
    for name, story in (("a", wind), ("b", mill), ("c", album)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
