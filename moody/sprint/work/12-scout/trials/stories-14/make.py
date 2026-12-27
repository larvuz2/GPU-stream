# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the other four stories of `stories-13.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "six", Path(__file__).parent.parent / "stories-6" / "make.py"
)
six = importlib.util.module_from_spec(spec)
spec.loader.exec_module(six)
Panel, W, H, text = six.Panel, six.W, six.H, six.text
RED, GOLD, BLUE = "#d8304a", "#f2b632", "#4a78c0"


def words(p: Panel, x: float, y: float, say: str, size: float, fill: str) -> None:
    font = six.ImageFont.truetype(six.FONT, int(size))
    p.d.text((x, y), say, fill=fill, font=font, anchor="mm")


def boy(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = False
) -> None:
    p.person(x, y, s, BLUE, arms, hair="#222", sad=sad)


def girl(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = False
) -> None:
    p.person(x, y, s, GOLD, arms, hair="#a33", sad=sad)


def aunt(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = True
) -> None:
    p.person(x, y, s, "#3a3a4a", arms, hair="#ddd", sad=sad)
    p.dot(x, y - 1.04 * s, 0.09 * s, "#ddd")


def hall(night: bool = False) -> Panel:
    """A round room from the inside: a curved wall, a gallery, and a dome."""
    p = Panel("#8a86a8" if night else "#f2e6cc")
    p.d.ellipse(
        [-60, 300, W + 60, 640],
        fill="#77728f" if night else "#d8b98a",
        outline="#222",
        width=3,
    )
    p.d.arc([-60, -120, W + 60, 200], 0, 180, fill="#222", width=3)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        x = 210 + 260 * math.cos(a)
        p.line(
            (x, 40 + 160 * math.sin(a)),
            (x, 470 - 170 * math.sin(a)),
            fill="#b7a27c",
            w=4,
        )
    return p


def plan(p: Panel, x: float, y: float, r: float, way: str) -> None:
    """The same room from above, with the sound going round the wall or straight across."""
    p.dot(x, y, r, "#fffaf0")
    if way == "wall":
        for i in range(13):
            a = math.pi * (1 + (i + 0.5) / 13)
            p.dot(x + 0.88 * r * math.cos(a), y + 0.88 * r * math.sin(a), 6, RED)
    else:
        for i in range(1, 4):
            p.d.arc(
                [x - r - 26 * i, y - 26 * i, x - r + 26 * i, y + 26 * i],
                -60,
                60,
                fill=RED,
                width=5,
            )
    p.dot(x - 0.86 * r, y, 11, BLUE)
    p.dot(x + 0.86 * r, y, 11, GOLD)
    p.dot(x, y, 13, "#3a3a4a")


def whisper() -> list:
    out = []
    p = hall()
    boy(p, 50, 420, 120, "down", True)
    girl(p, 370, 420, 120, "down", True)
    aunt(p, 210, 500, 260, "front")
    out.append(p)
    p = hall()
    boy(p, 55, 430, 140, "up")
    text(p, 105, 235, "HEY!", 40)
    aunt(p, 230, 500, 260, "up")
    text(p, 330, 190, "SHH!", 52)
    girl(p, 385, 420, 110, "down", True)
    out.append(p)
    p = Panel("#f2e6cc")
    p.box(-5, -5, 85, 540, "#d8b98a")
    p.dot(175, 330, 95, "#f0c09a")
    p.d.pieslice([75, 225, 275, 430], 180, 360, fill="#222")
    p.dot(130, 335, 7, "#222")
    p.dot(90, 372, 12, "#a33")
    p.line((130, 440), (100, 380), fill="#f0c09a", w=26)
    text(p, 180, 90, "psst", 34)
    for i in range(6):
        p.dot(64, 340 - 60 * i, 8, RED)
    plan(p, 330, 440, 70, "wall")
    out.append(p)
    p = hall()
    plan(p, 210, 110, 95, "wall")
    boy(p, 40, 430, 130, "front")
    girl(p, 375, 430, 130, "up")
    aunt(p, 210, 505, 220, "down")
    text(p, 275, 330, "?", 60)
    out.append(p)
    p = hall(True)
    p.box(-5, -5, 60, 540, "#5d5876")
    aunt(p, 95, 505, 280, "front")
    words(p, 215, 215, "...hello?", 40, "#ffffff")
    p.box(300, 420, 60, 12, "#5a3820")
    p.line((330, 432), (330, 500), w=6)
    p.dot(330, 415, 14, "#ffffff", 6)
    out.append(p)
    p = hall(True)
    plan(p, 210, 110, 95, "wall")
    p.dot(210, 110, 14, "#fffaf0")
    p.dot(210 - 82, 110, 13, "#3a3a4a")
    boy(p, 385, 430, 120, "front")
    girl(p, 335, 440, 120, "front")
    words(p, 330, 270, "HELLO!", 34, "#ffffff")
    aunt(p, 80, 505, 260, "up", sad=False)
    out.append(p)
    return out


SEA, DEEP = "#2f6f9f", "#1c3f63"


def boat(p: Panel, x: float, y: float, s: float) -> None:
    p.poly(
        [
            (x - 40 * s, y - 14 * s),
            (x + 40 * s, y - 14 * s),
            (x + 26 * s, y + 10 * s),
            (x - 28 * s, y + 10 * s),
        ],
        "#8a5530",
    )
    p.line((x - 8 * s, y - 14 * s), (x - 8 * s, y - 90 * s), w=max(2, int(4 * s)))
    p.poly(
        [(x - 8 * s, y - 88 * s), (x + 34 * s, y - 30 * s), (x - 8 * s, y - 30 * s)],
        "#ffffff",
    )


def bowl(p: Panel, x: float, y: float, s: float, steam: bool = True) -> None:
    p.d.pieslice(
        [x - 24 * s, y - 24 * s, x + 24 * s, y + 24 * s],
        0,
        180,
        fill="#e8503a",
        outline="#222",
        width=2,
    )
    if steam:
        for k in (-9, 3, 15):
            p.d.arc(
                [x + (k - 7) * s, y - 34 * s, x + (k + 7) * s, y - 6 * s],
                90,
                270,
                fill="#ffffff",
                width=3,
            )


def sailor(
    p: Panel, x: float, y: float, s: float, arms: str = "front", sad: bool = False
) -> None:
    p.person(x, y, s, GOLD, arms, hair="#7a3a1a", sad=sad)


def deck(sky: str) -> Panel:
    p = Panel(sky)
    p.box(-5, 330, W + 10, 60, SEA if sky != "#111830" else "#16294a")
    p.box(-5, 390, W + 10, 140, "#8a5530")
    p.box(190, 370, 130, 12, "#e8d3b0")
    p.line((255, 382), (255, 480), w=8)
    return p


def station(p: Panel, x: float, y: float, s: float) -> None:
    p.box(x - 12 * s, y - 6 * s, 24 * s, 12 * s, "#ffffff")
    for k in (-1, 1):
        p.box(x + k * 28 * s - 14 * s, y - 14 * s, 28 * s, 28 * s, "#ffd970")


def nemo() -> list:
    out = []
    p = deck("#bfe3f5")
    bowl(p, 225, 366, 1.1)
    bowl(p, 290, 366, 1.1)
    sailor(p, 130, 480, 250, "front", True)
    text(p, 330, 260, "?", 80)
    out.append(p)
    p = Panel(SEA)
    for r, say in ((60, "500 km"), (120, "1000 km"), (180, "1500 km")):
        p.d.ellipse([210 - r, 260 - r, 210 + r, 260 + r], outline="#ffffff", width=3)
        words(p, 210, 260 - r - 14, say, 20, "#ffffff")
    boat(p, 210, 270, 0.4)
    out.append(p)
    p = Panel(SEA)
    p.d.ellipse([30, 80, 390, 440], outline="#ffffff", width=3)
    words(p, 210, 100, "2700 km", 26, "#ffffff")
    for a in (60, 200, 320):
        p.dot(
            210 + 180 * math.cos(math.radians(a)),
            260 + 180 * math.sin(math.radians(a)),
            12,
            "#e8d3a0",
            8,
        )
    boat(p, 210, 265, 0.22)
    words(p, 210, 480, "0", 40, "#ffffff")
    p.person(260, 500, 45, "#ffffff", hair="#ffffff")
    out.append(p)
    p = deck("#111830")
    for i in range(30):
        p.dot(17 + i * 97 % 400, 14 + i * 53 % 290, 2, "#ffffff")
    p.line((20, 210), (250, 90), fill="#566", w=3)
    station(p, 268, 82, 0.6)
    words(p, 330, 130, "400 km", 24, "#ffffff")
    bowl(p, 225, 366, 1.1)
    bowl(p, 290, 366, 1.1)
    sailor(p, 120, 490, 240, "up")
    out.append(p)
    p = Panel("#cfd6de")
    p.dot(230, 230, 175, "#8a94a0")
    p.dot(230, 230, 155, DEEP)
    p.dot(230, 290, 5, "#ffe08a")
    p.person(95, 520, 300, "#e07a30", "front", hair="#222")
    bowl(p, 330, 420, 1.2, False)
    for x, y in ((315, 380), (345, 360), (330, 335)):
        p.dot(x, y, 8, "#e8503a")
    out.append(p)
    p = deck("#111830")
    for i in range(30):
        p.dot(17 + i * 97 % 400, 14 + i * 53 % 290, 2, "#ffffff")
    p.dot(75, 75, 46, "#ffffff")
    p.line((75, 75), (75, 45), w=4)
    p.line((75, 75), (100, 86), w=4)
    words(p, 190, 75, "+ 1 h 30", 30, "#ffffff")
    station(p, 300, 170, 1.1)
    p.line((300, 190), (290, 335), fill="#ffe08a", w=3)
    bowl(p, 290, 366, 1.3)
    sailor(p, 120, 490, 240, "up")
    p.dot(205, 330, 5, "#ffe08a")
    out.append(p)
    return out


def goat(
    p: Panel, x: float, y: float, s: float, k: int = 1, c: str = "#ffffff"
) -> None:
    for j in (-16, -8, 8, 16):
        p.line((x + j * s, y - 18 * s), (x + j * s, y), w=max(2, int(4 * s)))
    p.dot(x, y - 26 * s, 25 * s, c, 14 * s)
    p.dot(x + k * 28 * s, y - 42 * s, 11 * s, c, 9 * s)
    p.line(
        (x + k * 24 * s, y - 50 * s), (x + k * 14 * s, y - 64 * s), w=max(2, int(4 * s))
    )
    p.dot(x + k * 31 * s, y - 44 * s, 2 * s, "#222")


GRASS = "#8cc06a"


def fence(p: Panel, x: float, y: float, w: float, h: float, c: str) -> None:
    p.d.rectangle([x, y, x + w, y + h], fill="#a9d884", outline=c, width=7)


def board(p: Panel) -> None:
    p.box(20, 20, 380, 480, "#20242c")


def fields() -> list:
    out = []
    p = Panel(GRASS)
    fence(p, 10, 60, 400, 46, BLUE)
    fence(p, 150, 170, 215, 215, RED)
    goat(p, 60, 102, 0.7)
    goat(p, 260, 300, 1.2, -1)
    boy(p, 75, 480, 190, "up")
    girl(p, 330, 500, 180, "front", True)
    p.box(100, 400, 190, 40, "#ffffff")
    words(p, 195, 420, "100 m = 100 m", 21, "#222")
    out.append(p)
    p = Panel("#d8dce4")
    board(p)
    fence(p, 40, 60, 340, 40, BLUE)
    words(p, 210, 126, "225", 40, "#ffffff")
    fence(p, 115, 180, 190, 190, RED)
    words(p, 210, 275, "625", 56, "#222")
    p.box(130, 420, 160, 50, "#8060d0")
    words(p, 210, 445, "Area", 28, "#ffffff")
    p.poly(
        [
            (262, 446),
            (262, 486),
            (273, 477),
            (281, 492),
            (288, 488),
            (281, 473),
            (295, 473),
        ],
        "#ffffff",
    )
    out.append(p)
    p = Panel(GRASS)
    fence(p, 10, 60, 400, 46, BLUE)
    goat(p, 60, 102, 0.7)
    fence(p, 230, 170, 180, 180, RED)
    goat(p, 320, 280, 1.2, -1)
    boy(p, 110, 490, 250, "down", True)
    girl(p, 320, 500, 190, "down")
    text(p, 190, 230, "!", 80)
    out.append(p)
    p = Panel(GRASS)
    for i in range(5):
        p.line((30 + 45 * i, 110), (30 + 45 * i, 60), fill=BLUE, w=8)
    girl(p, 270, 490, 240, "front")
    boy(p, 100, 490, 230, "front")
    for i in range(4):
        p.line((160 + 12 * i, 400 - 5 * i), (195 + 12 * i, 290 - 5 * i), fill=RED, w=8)
    goat(p, 360, 180, 1.1, -1)
    goat(p, 280, 170, 0.9, 1)
    out.append(p)
    p = Panel("#d8dce4")
    board(p)
    fence(p, 45, 50, 330, 330, RED)
    p.line((45, 50), (45, 380), (375, 380), fill=BLUE, w=8)
    words(p, 210, 215, "2500", 92, "#222")
    p.d.rectangle([55, 395, 185, 411], fill="#a9d884", outline=BLUE, width=3)
    p.d.rectangle([215, 392, 287, 464], fill="#a9d884", outline=RED, width=3)
    words(p, 120, 435, "225", 24, "#ffffff")
    words(p, 250, 428, "625", 24, "#222")
    words(p, 200, 430, "+", 30, "#ffffff")
    out.append(p)
    p = Panel("#f0c890")
    p.box(-5, 220, W + 10, 320, "#a9d884")
    for i in range(10):
        p.line((20 + 42 * i, 240), (20 + 42 * i, 180), fill=(RED, BLUE)[i % 2], w=9)
    p.line((0, 205), (W, 205), fill="#fff", w=7)
    boy(p, 60, 260, 130, "up")
    girl(p, 130, 260, 130, "front")
    goat(p, 130, 430, 2.2, 1)
    goat(p, 310, 430, 2.2, -1)
    for x in (195, 240):
        goat(p, x, 490, 0.8, 1)
    out.append(p)
    return out


def kitchen() -> Panel:
    p = Panel("#e8c890")
    p.box(-5, 420, W + 10, 110, "#a8683c")
    p.box(30, 300, 130, 120, "#8a5530")
    return p


def jar(p: Panel, x: float, y: float, full: bool = True) -> None:
    p.box(x - 24, y - 56, 48, 56, "#e6f4fa")
    if full:
        for i in range(6):
            p.dot(x - 13 + 13 * (i % 3), y - 12 - 16 * (i // 3), 9, "#b0703a")
    p.box(x - 28, y - 66, 56, 12, RED)


def head(p: Panel, x: float, y: float, r: float, hair: str, mood: str) -> None:
    """A large face over a small body: `wide` awake, or in the middle of a `yawn`."""
    p.dot(x, y, r, "#f0c09a")
    p.d.pieslice(
        [x - 1.08 * r, y - 1.12 * r, x + 1.08 * r, y + r],
        180,
        360,
        fill=hair,
        outline="#222",
    )
    for k in (-1, 1):
        if mood == "yawn":
            p.line((x + k * 0.6 * r, y + 0.12 * r), (x + k * 0.2 * r, y + 0.2 * r), w=5)
        else:
            p.dot(x + k * 0.38 * r, y + 0.15 * r, 0.2 * r, "#ffffff")
            p.dot(x + k * 0.38 * r - 3, y + 0.15 * r, 0.08 * r, "#222")
    if mood == "yawn":
        p.dot(x, y + 0.6 * r, 0.26 * r, "#8a2a2a", 0.32 * r)
    elif mood == "glad":
        p.d.arc(
            [x - 0.4 * r, y + 0.25 * r, x + 0.4 * r, y + 0.8 * r],
            0,
            180,
            fill="#222",
            width=4,
        )
    else:
        p.line((x - 0.25 * r, y + 0.62 * r), (x + 0.25 * r, y + 0.62 * r), w=4)


def sitter(p: Panel, x: float, mood: str) -> None:
    """Grandmother in her armchair beside the cupboard, on guard."""
    p.box(x - 70, 290, 140, 180, "#3c8f6a")
    p.poly([(x - 48, 330), (x + 48, 330), (x + 58, 470), (x - 58, 470)], "#7a4fa0")
    head(p, x, 275, 58, "#eeeeee", mood)


def kid(p: Panel, x: float, y: float, s: float, mood: str) -> None:
    for k in (-1, 1):
        p.line((x + 12 * k * s, y - 40 * s), (x + 12 * k * s, y), w=int(12 * s))
    p.poly(
        [
            (x - 22 * s, y - 100 * s),
            (x + 22 * s, y - 100 * s),
            (x + 30 * s, y - 34 * s),
            (x - 30 * s, y - 34 * s),
        ],
        GOLD,
    )
    head(p, x, y - 132 * s, 40 * s, "#a33", mood)


def yawn() -> list:
    out = []
    p = kitchen()
    jar(p, 95, 300)
    sitter(p, 235, "wide")
    kid(p, 370, 500, 0.9, "wide")
    out.append(p)
    p = Panel("#e8c890")
    kid(p, 290, 510, 2, "yawn")
    p.box(-5, 200, 130, 340, "#3c8f6a")
    head(p, 60, 200, 62, "#eeeeee", "wide")
    out.append(p)
    p = kitchen()
    jar(p, 95, 300)
    sitter(p, 235, "yawn")
    kid(p, 340, 510, 0.95, "glad")
    for i in range(3):
        p.line((385, 420 + 25 * i), (412, 420 + 25 * i), w=4)
    out.append(p)
    p = kitchen()
    jar(p, 95, 300)
    sitter(p, 300, "yawn")
    kid(p, 165, 510, 0.95, "glad")
    p.line((150, 415), (112, 290), fill=GOLD, w=14)
    out.append(p)
    p = kitchen()
    jar(p, 95, 300)
    sitter(p, 315, "wide")
    p.line((280, 380), (215, 330), fill="#7a4fa0", w=18)
    kid(p, 150, 510, 1.15, "yawn")
    out.append(p)
    p = kitchen()
    p.box(230, 290, 140, 180, "#3c8f6a")
    kid(p, 95, 510, 1.1, "wide")
    text(p, 60, 240, "?!", 50)
    p.poly([(245, 330), (345, 330), (360, 470), (235, 470)], "#7a4fa0")
    head(p, 295, 270, 62, "#eeeeee", "glad")
    jar(p, 300, 440)
    p.dot(228, 330, 15, "#b0703a")
    p.dot(262, 300, 6, "#b0703a")
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", whisper), ("b", nemo), ("c", fields), ("d", yawn)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
