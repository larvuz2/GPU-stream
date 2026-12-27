# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw stories 1, 4, 2, and 5 of `stories-6.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the `Panel` and the `sheet` of `../stories-5/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

from PIL import ImageFont

spec = importlib.util.spec_from_file_location(
    "five", Path(__file__).parent.parent / "stories-5" / "make.py"
)
five = importlib.util.module_from_spec(spec)
spec.loader.exec_module(five)
Panel, sheet, W, H = five.Panel, five.sheet, five.W, five.H
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GRAIN, FLOUR = "#e0ac3c", "#fbfaf4"


def text(p: Panel, x: float, y: float, words: str, size: float) -> None:
    font = ImageFont.truetype(FONT, int(size))
    p.d.text((x, y), words, fill="#222", font=font, anchor="mm")


def hill(basin: str | None, smoke: bool, pedestal: bool = True) -> Panel:
    """The hill from the left foot to the flat top; `basin` is the color of what lies in the basin."""
    p = Panel("#bfe0f0")
    p.poly([(-5, 450), (290, 170), (430, 170), (430, 530), (-5, 530)], "#86b46a")
    p.box(8, 330, 74, 70, "#e8d3b0")
    p.poly([(0, 332), (45, 285), (90, 332)], "#a5523a")
    p.box(60, 280, 13, 34, "#a5523a")
    if smoke:
        for i in range(4):
            p.dot(68 + 9 * i, 262 - 24 * i, 9 + 3 * i, "#e8e8e8")
    if basin:
        p.box(96, 420, 110, 34, "#8d8d92")
        p.box(102, 408, 98, 16, basin)
    if pedestal:
        p.box(345, 140, 60, 30, "#d8c8e8")
    return p


def stone(p: Panel, x: float, y: float, r: float, white: float) -> None:
    """The stone, with as many flecks of flour as `white` says, 0 to 1."""
    p.dot(x, y, r, "#8b8178")
    for i in range(int(26 * white)):
        a, q = i * 2.4, r * 0.85 * math.sqrt((i + 0.5) / 26)
        p.d.ellipse(
            [
                x + q * math.cos(a) - r * 0.14,
                y + q * math.sin(a) - r * 0.14,
                x + q * math.cos(a) + r * 0.14,
                y + q * math.sin(a) + r * 0.14,
            ],
            fill=FLOUR,
        )


def ribbon(p: Panel, x: float, y: float, r: float) -> None:
    p.line((x - r, y), (x + r, y), fill="#d8304a", w=9)
    for k in (-1, 1):
        p.poly([(x, y), (x + k * 22, y - 15), (x + k * 22, y + 13)], "#d8304a")


def mill() -> list:
    p1 = hill(None, False)
    stone(p1, 285, 128, 44, 0)
    p1.person(208, 252, 100, "#3c6fb0", "up", sad=True)
    p2 = hill(GRAIN, False)
    stone(p2, 172, 268, 42, 0)
    for i in range(3):
        p2.line((225 + 24 * i, 180 - 22 * i), (250 + 24 * i, 158 - 22 * i), w=3)
    p2.person(322, 170, 100, "#3c6fb0", "up", sad=True)
    p3 = Panel("#bfe0f0")
    p3.box(-5, 380, W + 10, 160, "#86b46a")
    p3.box(40, 330, 260, 90, "#8d8d92")
    p3.box(52, 312, 100, 26, GRAIN)
    p3.box(152, 312, 136, 26, FLOUR)
    stone(p3, 170, 220, 100, 0.25)
    p3.d.arc([45, 95, 295, 345], 200, 320, fill="#222", width=5)
    p3.poly([(296, 350), (390, 440), (300, 440)], FLOUR)
    p3.person(360, 470, 190, "#f6f6f6", "front", hair="#ffffff")
    p4 = hill(GRAIN, True)
    p4.person(44, 480, 95, "#f6f6f6", "down", hair="#ffffff")
    stone(p4, 262, 146, 44, 0.8)
    p4.person(190, 270, 100, "#3c6fb0", "up", sad=True)
    p5 = hill(GRAIN, False)
    stone(p5, 372, 97, 42, 0.9)
    ribbon(p5, 372, 97, 42)
    p5.person(300, 168, 100, "#3c6fb0", "down")
    p5.person(44, 480, 105, "#f6f6f6", "up", hair="#ffffff", sad=True)
    p6 = hill(GRAIN, False)
    stone(p6, 190, 250, 42, 0.9)
    ribbon(p6, 190, 250, 42)
    for i in range(3):
        p6.line((240 + 24 * i, 170 - 22 * i), (265 + 24 * i, 148 - 22 * i), w=3)
    p6.person(318, 168, 110, "#3c6fb0", "down")
    p6.dot(352, 128, 15, "#d99a4a", 10)
    p6.person(44, 480, 105, "#f6f6f6", "up", hair="#ffffff")
    return [p1, p2, p3, p4, p5, p6]


def cock(p: Panel, x: float, y: float, s: float, k: int) -> None:
    """The tin rooster on its pole, beak toward `k`."""
    p.line((x, y), (x, y + 62 * s), w=int(7 * s))
    p.poly(
        [
            (x - k * 20 * s, y - 8 * s),
            (x - k * 62 * s, y - 48 * s),
            (x - k * 58 * s, y + 6 * s),
        ],
        "#8e1f1f",
    )
    p.dot(x, y - 10 * s, 32 * s, "#d23b32", 22 * s)
    p.dot(x + k * 28 * s, y - 38 * s, 15 * s, "#d23b32")
    p.poly(
        [
            (x + k * 41 * s, y - 43 * s),
            (x + k * 62 * s, y - 36 * s),
            (x + k * 41 * s, y - 30 * s),
        ],
        "#f2b632",
    )
    p.dot(x + k * 24 * s, y - 56 * s, 8 * s, "#ff6a5a")
    p.dot(x + k * 31 * s, y - 41 * s, 3 * s, "#111")


def hen(p: Panel, x: float, y: float, k: int) -> None:
    p.dot(x, y - 26, 26, "#ffffff", 19)
    p.dot(x + k * 22, y - 46, 12, "#ffffff")
    p.poly(
        [(x + k * 33, y - 49), (x + k * 45, y - 44), (x + k * 33, y - 40)], "#f2b632"
    )
    p.dot(x + k * 20, y - 59, 5, "#e0453a")
    p.dot(x + k * 25, y - 48, 2, "#111")
    for j in (-6, 6):
        p.line((x + j, y - 8), (x + j, y + 2), fill="#d08a1a", w=3)


def farm(wind: int, rain: bool = False) -> Panel:
    """The house and its washing, which flies toward `wind`; a piece of trodden path shows on each side."""
    p = Panel("#9fb4c4" if rain else "#c4e4f4")
    p.box(-5, 360, W + 10, 170, "#8fbc6e")
    p.line((0, 462), (70, 446), (112, 420), fill="#c9a876", w=15)
    p.line((420, 462), (350, 446), (308, 420), fill="#c9a876", w=15)
    p.box(125, 270, 170, 150, "#f0dcb8")
    p.poly([(105, 272), (210, 175), (315, 272)], "#8a4a3a")
    p.box(190, 340, 40, 80, "#6a4a30")
    for x in (118, 302):
        p.line((x, 510), (x, 440), w=5)
    p.line((118, 444), (302, 444), w=2)
    for x, c in ((145, "#ffffff"), (200, "#f0a0b0"), (255, "#ffffff")):
        p.poly(
            [(x, 444), (x + 28, 444), (x + 28 + wind * 34, 484), (x + wind * 34, 484)],
            c,
        )
    if rain:
        for i in range(28):
            x, y = i * 97 % 420, i * 61 % 480
            p.line((x, y), (x + wind * 12, y + 20), fill="#5a7894", w=2)
    return p


def wind() -> list:
    p1 = farm(-1)
    cock(p1, 210, 112, 1, 1)
    hen(p1, 52, 455, -1)
    p2 = farm(1)
    cock(p2, 210, 112, 1, -1)
    hen(p2, 52, 455, 1)
    p3 = Panel("#c4e4f4")
    p3.poly([(-5, 530), (210, 400), (430, 530)], "#8a4a3a")
    cock(p3, 225, 240, 2.6, -1)
    p3.line((150, 372), (300, 335), fill="#6b4a22", w=13)
    p3.line((180, 364), (165, 335), fill="#6b4a22", w=6)
    p3.dot(162, 330, 9, "#6fae3c")
    p4 = farm(-1, True)
    cock(p4, 210, 112, 1, -1)
    p4.line((192, 158), (230, 148), fill="#6b4a22", w=6)
    p5 = farm(-1)
    cock(p5, 210, 112, 1, -1)
    p5.line((192, 158), (230, 148), fill="#6b4a22", w=6)
    hen(p5, 368, 455, -1)
    p6 = Panel("#8fbc6e")
    p6.d.ellipse([45, 95, 375, 425], outline="#c9a876", width=22)
    p6.box(140, 175, 140, 170, "#8a4a3a")
    p6.line((210, 175), (210, 345), w=3)
    p6.poly([(175, 246), (238, 246), (268, 260), (238, 274), (175, 274)], "#d23b32")
    p6.dot(268, 260, 11, "#d23b32")
    p6.poly([(278, 253), (298, 260), (278, 267)], "#f2b632")
    p6.dot(364, 250, 22, "#ffffff", 27)
    p6.dot(364, 280, 12, "#ffffff")
    p6.poly([(358, 290), (370, 290), (364, 303)], "#f2b632")
    p6.d.arc([190, 200, 335, 320], 20, 70, fill="#222", width=4)
    p6.d.arc([30, 80, 390, 440], 20, 50, fill="#222", width=4)
    return [p1, p2, p3, p4, p5, p6]


def tie(p: Panel, x: float, y: float, s: float, moth: bool = False) -> None:
    """A black bow tie, or the moth with its wings spread, which has the same outline."""
    for k in (-1, 1):
        p.poly(
            [
                (x, y),
                (x + k * 26 * s, y - 16 * s),
                (x + k * 30 * s, y),
                (x + k * 26 * s, y + 16 * s),
            ],
            "#15151a",
        )
        if moth:
            p.dot(x + k * 18 * s, y, 4 * s, "#c9a24a")
            p.line((x, y - 6 * s), (x + k * 9 * s, y - 24 * s), w=max(2, int(2 * s)))
    p.dot(x, y, 6 * s, "#15151a", 9 * s if moth else 6 * s)


def folded(p: Panel, x: float, y: float, s: float) -> None:
    """The moth at rest, seen from the side, its wings shut."""
    p.poly([(x - 12 * s, y), (x + 10 * s, y - 24 * s), (x + 16 * s, y)], "#15151a")
    p.dot(x + 6 * s, y - 9 * s, 3 * s, "#c9a24a")
    p.line((x - 12 * s, y - 2 * s), (x - 22 * s, y - 12 * s), w=max(2, int(2 * s)))


def player(
    p: Panel, x: float, y: float, s: float, bow: bool, mood: str = "smile"
) -> None:
    """Head and shoulders of somebody in the orchestra, `s` times life."""
    p.poly(
        [
            (x - 60 * s, y + 150 * s),
            (x - 48 * s, y + 52 * s),
            (x + 48 * s, y + 52 * s),
            (x + 60 * s, y + 150 * s),
        ],
        "#2d2d38",
    )
    p.poly(
        [(x - 20 * s, y + 50 * s), (x + 20 * s, y + 50 * s), (x, y + 120 * s)],
        "#ffffff",
    )
    p.dot(x, y, 40 * s, "#f0c09a", 46 * s)
    p.d.pieslice(
        [x - 43 * s, y - 52 * s, x + 43 * s, y + 38 * s], 180, 360, fill="#5a3820"
    )
    for k in (-1, 1):
        p.dot(x + k * 15 * s, y + 4 * s, (7 if mood == "wide" else 4) * s, "#111")
    a, b = (180, 360) if mood == "sad" else (0, 180)
    p.d.arc(
        [x - 14 * s, y + 14 * s, x + 14 * s, y + 32 * s], a, b, fill="#222", width=3
    )
    if bow:
        tie(p, x, y + 58 * s, 0.9 * s)


def cymbal(p: Panel, x: float, y: float, rx: float, ry: float) -> None:
    p.dot(x, y, rx, "#e9be45", ry)
    p.dot(x, y, rx * 0.3, "#f6dc86", ry * 0.3)


def stage() -> Panel:
    p = Panel("#7a2f35")
    p.box(-5, 430, W + 10, 100, "#b98a58")
    return p


def note() -> list:
    p1 = stage()
    player(p1, 80, 250, 0.8, True)
    player(p1, 340, 250, 0.8, True)
    player(p1, 210, 170, 1.1, False, "sad")
    cymbal(p1, 140, 330, 16, 62)
    cymbal(p1, 280, 330, 16, 62)
    folded(p1, 84, 210, 0.7)
    p2 = Panel("#f7f1de")
    for r in range(4):
        for j in range(5):
            p2.line((30, 70 + 115 * r + 13 * j), (390, 70 + 115 * r + 13 * j), w=1)
        if r < 3:
            for x in (110, 210, 310):
                p2.box(x - 14, 83 + 115 * r, 28, 9, "#222")
    p2.dot(320, 448, 15, "#111", 11)
    p2.line((333, 446), (333, 396), w=4)
    p2.d.ellipse([275, 385, 370, 480], outline="#d8202a", width=7)
    p3 = stage()
    player(p3, 60, 230, 0.9, True)
    player(p3, 360, 230, 0.9, True)
    player(p3, 210, 180, 1.2, False, "wide")
    cymbal(p3, 60, 400, 20, 80)
    cymbal(p3, 360, 400, 20, 80)
    folded(p3, 82, 396, 0.9)
    p4 = Panel("#7a2f35")
    cymbal(p4, 150, 280, 125, 190)
    cymbal(p4, 390, 280, 60, 190)
    folded(p4, 150, 300, 3)
    p4.dot(205, 60, 34, "#f0c09a", 38)
    for k in (-1, 1):
        p4.dot(205 + k * 13, 66, 7, "#111")
    p5 = stage()
    p5.poly([(150, 0), (270, 0), (330, 430), (90, 430)], "#b5686a")
    tie(p5, 212, 95, 0.9, True)
    player(p5, 60, 300, 0.8, True, "wide")
    player(p5, 360, 300, 0.8, True, "wide")
    player(p5, 210, 260, 1.0, False)
    cymbal(p5, 130, 440, 60, 14)
    cymbal(p5, 290, 440, 60, 14)
    p6 = stage()
    player(p6, 210, 190, 2.1, False)
    tie(p6, 210, 318, 2.0, True)
    for x, y, c in (
        (60, 460, "#e0506a"),
        (90, 440, "#f2d24a"),
        (340, 470, "#e0506a"),
        (370, 445, "#ffffff"),
    ):
        p6.line((x, y), (x + 10, y + 50), fill="#3c7a3c", w=4)
        p6.dot(x, y, 13, c)
    return [p1, p2, p3, p4, p5, p6]


def dog(p: Panel, x: float, y: float, s: float) -> None:
    """A dog that sits, seen from the front, with its name on a tag."""
    p.dot(x, y - 32 * s, 24 * s, "#c98a4a", 34 * s)
    p.dot(x, y - 76 * s, 24 * s, "#c98a4a", 21 * s)
    for k in (-1, 1):
        p.dot(x + k * 24 * s, y - 72 * s, 8 * s, "#7a4a24", 18 * s)
        p.dot(x + k * 9 * s, y - 80 * s, 3 * s, "#111")
    p.dot(x, y - 68 * s, 5 * s, "#111")
    p.box(x - 20 * s, y - 56 * s, 40 * s, 6 * s, "#d8304a")
    p.d.rectangle(
        [x - 25 * s, y - 50 * s, x + 25 * s, y - 34 * s], fill="#ffd84a", outline="#222"
    )
    text(p, x, y - 42 * s, "BISCUIT", 11 * s)


def paper(
    x: float, y: float, w: float, h: float, name: bool, p: Panel, people: int = 0
) -> None:
    """The map: a river, two roads that cross, one tree, and the coffee stain."""
    p.box(x, y, w, h, "#f6ecc8")
    p.line(
        (x + w * 0.1, y),
        (x + w * 0.22, y + h * 0.5),
        (x + w * 0.12, y + h),
        fill="#6fb0dc",
        w=int(w * 0.035),
    )
    p.line((x, y + h * 0.62), (x + w, y + h * 0.5), fill="#b08a5a", w=int(w * 0.02))
    p.line((x + w * 0.62, y), (x + w * 0.56, y + h), fill="#b08a5a", w=int(w * 0.02))
    p.d.ellipse(
        [x + w * 0.7, y + h * 0.72, x + w * 0.93, y + h * 0.95],
        outline="#8a5a2a",
        width=max(2, int(w * 0.02)),
    )
    if name:
        text(p, x + w * 0.68, y + h * 0.4, "BISCUIT", w * 0.085)


def trap() -> list:
    p1 = Panel("#a8794c")
    paper(18, 40, 185, 260, False, p1)
    paper(217, 40, 185, 260, False, p1)
    p1.person(130, 510, 190, "#7a4fa0", sad=True)
    dog(p1, 310, 500, 1.3)
    p2 = Panel("#a8794c")
    paper(20, 30, 380, 340, True, p2)
    p2.line((330, 190), (395, 290), fill="#d8304a", w=10)
    p2.poly([(380, 280), (420, 275), (420, 340), (385, 330)], "#f0c09a")
    dog(p2, 90, 505, 1.35)
    p3 = Panel("#cfe6f2")
    p3.box(-5, 260, W + 10, 270, "#8fbc6e")
    p3.line((0, 420), (420, 350), fill="#c9a876", w=36)
    p3.line((250, 260), (180, 530), fill="#c9a876", w=36)
    p3.box(300, 180, 12, 90, "#7a5530")
    p3.dot(306, 165, 42, "#4f9a4a")
    p3.person(150, 380, 110, "#3c8f6a", "front", sad=True)
    p3.box(122, 296, 56, 34, "#f6ecc8")
    p3.box(290, 380, 80, 8, "#8a5530")
    for x in (296, 358):
        p3.box(x, 388, 6, 34, "#8a5530")
    p3.person(330, 378, 90, "#c86a3a")
    p4 = Panel("#c9b08c")
    paper(90, 30, 240, 230, True, p4)
    p4.person(110, 500, 210, "#7a4fa0", "front", sad=True)
    p4.person(320, 500, 210, "#4a5a6a", "front", hair="#222222")
    p4.line((180, 372), (232, 230), fill="#7a4fa0", w=12)
    p5 = Panel("#cfe6f2")
    p5.box(-5, 330, W + 10, 200, "#8fbc6e")
    for x, c in ((20, "#e8c9a0"), (150, "#f0a0a0"), (290, "#a8c8e0")):
        p5.box(x, 210, 100, 130, c)
        p5.poly([(x - 12, 212), (x + 50, 150), (x + 112, 212)], "#a5523a")
    p5.box(85, 60, 250, 64, "#ffffff")
    text(p5, 210, 80, "WELCOME TO", 20)
    text(p5, 210, 105, "BISCUIT", 28)
    p5.person(130, 510, 150, "#7a4fa0", "up")
    p5.person(290, 510, 150, "#4a5a6a", hair="#222222")
    p6 = Panel("#cfe6f2")
    p6.box(-5, 300, W + 10, 230, "#8fbc6e")
    for x, c in ((40, "#c86a3a"), (100, "#3c8f6a"), (320, "#d8a030"), (382, "#4a78b0")):
        p6.person(x, 400, 120, c)
        p6.box(x - 18, 424, 36, 12, "#333")
    p6.box(130, 420, 160, 80, "#d8c8e8")
    dog(p6, 210, 420, 2.0)
    p6.d.arc([140, 230, 280, 390], 20, 160, fill="#e8b020", width=12)
    p6.dot(210, 392, 17, "#ffd84a")
    return [p1, p2, p3, p4, p5, p6]


if __name__ == "__main__":
    for name, story in (("a", mill), ("b", wind), ("c", note), ("d", trap)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        sheet(pictures[:4]).save(folder / "first.png")
        sheet(pictures).save(folder / "second.png")
