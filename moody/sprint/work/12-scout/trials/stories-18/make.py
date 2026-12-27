# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the three stories of `stories-18.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py` and the balloons of `../stories-16/make.py`, and leaves
`first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "last", Path(__file__).parent.parent / "stories-16" / "make.py"
)
last = importlib.util.module_from_spec(spec)
spec.loader.exec_module(last)
Panel, W, H, text, balloon = last.Panel, last.W, last.H, last.text, last.balloon
SKIN, NIGHT, WOOD, WALL = "#f0c09a", "#1c2c50", "#a8794c", "#d9c7a4"


# a: the quietest man in town


def cradle(p: Panel, x: float, y: float, s: float, awake: bool) -> None:
    """The cradle with the baby's head over its edge; its rockers stand at (x, y)."""
    p.dot(x, y - 74 * s, 27 * s, SKIN)
    if awake:
        p.dot(x, y - 64 * s, 11 * s, "#8a2a2a", 13 * s)
    for k in (-1, 1):
        a, b = x + (k * 11 - 5) * s, x + (k * 11 + 5) * s
        p.line((a, y - 82 * s), (b, y - 82 * s), w=max(2, int(3 * s)))
        if awake:
            p.dot(x + k * 27 * s, y - 72 * s, 5 * s, "#8ecbe6", 9 * s)
    p.poly(
        [
            (x - 58 * s, y - 56 * s),
            (x + 58 * s, y - 56 * s),
            (x + 42 * s, y - 10 * s),
            (x - 42 * s, y - 10 * s),
        ],
        "#c98d55",
    )
    p.d.arc([x - 55 * s, y - 40 * s, x + 55 * s, y], 20, 160, fill="#222", width=5)


def nursery(moon: bool = True) -> Panel:
    p = Panel("#8f86b4" if moon else "#f4dfae")
    p.box(-5, 430, W + 10, 100, WOOD)
    p.box(275, 50, 120, 150, NIGHT if moon else "#bfe3f5")
    if moon:
        p.dot(365, 80, 14, "#fff6d0")
    return p


def burglar(
    p: Panel, x: float, y: float, s: float, arms: str, sack: bool, sad: bool = False
) -> None:
    """A man in a striped shirt and a mask, his sack beside him."""
    if sack:
        p.dot(x + 0.3 * s, y - 0.14 * s, 0.15 * s, "#b9a077", 0.14 * s)
    p.person(x, y, s, "#f2f2f2", arms, hair="#222", sad=sad)
    for i in range(4):
        yy = y - (0.64 - 0.1 * i) * s
        p.line(
            (x - (0.14 + 0.013 * i) * s, yy),
            (x + (0.14 + 0.013 * i) * s, yy),
            w=max(2, int(0.035 * s)),
        )
    p.box(x - 0.15 * s, y - 0.85 * s, 0.3 * s, 0.075 * s, "#222")
    for k in (-1, 1):
        p.dot(x + 0.06 * k * s, y - 0.81 * s, 0.022 * s, "#fff")


def police(p: Panel, x: float, y: float, s: float, arms: str = "down") -> None:
    p.person(x, y, s, "#2c4a8a", arms, hair="#2c4a8a")
    p.box(x - 0.2 * s, y - 0.96 * s, 0.4 * s, 0.05 * s, "#2c4a8a")
    p.dot(x, y - 0.99 * s, 0.03 * s, "#f2b632")


def quiet() -> list:
    out = []
    p = nursery()
    p.person(90, 490, 260, "#d8304a", "up", hair="#a33", sad=True)
    p.person(335, 490, 270, "#3c8f6a", "up", sad=True)
    cradle(p, 212, 500, 1.25, True)
    balloon(p, 200, 270, "WAAAH!", 40, (212, 375), "#ffd25a")
    out.append(p)
    p = nursery()
    p.person(65, 480, 230, "#d8304a", "up", hair="#a33", sad=True)
    p.dot(150, 385, 46, "#e8dcc8")
    text(p, 150, 385, "BOOM", 22)
    p.person(350, 480, 240, "#3c8f6a", "front", sad=True)
    p.poly([(300, 330), (225, 285), (225, 365)], "#f2b632")
    text(p, 235, 260, "TOOT!", 28)
    police(p, 235, 440, 130, "up")
    text(p, 330, 230, "LA LA LA", 24)
    cradle(p, 212, 515, 0.95, True)
    balloon(p, 130, 120, "WAAAH!", 52, (205, 425), "#ffd25a")
    out.append(p)
    p = Panel(NIGHT)
    p.dot(60, 60, 26, "#fff6d0")
    p.box(-5, 460, W + 10, 70, "#38445f")
    p.box(200, 90, 230, 372, "#7c6f8e")
    p.box(240, 170, 120, 130, "#ffe08a")
    balloon(p, 270, 60, "WAAAH!", 34, (300, 170), "#ffd25a")
    burglar(p, 120, 490, 230, "front", False)
    for x in (30, 62, 92):
        p.dot(x, 497, 11, "#26304a", 5)
    balloon(p, 100, 200, "tip tip tip", 22, (60, 480), "#c9d4ee")
    out.append(p)
    p = nursery()
    for x, c in ((60, "#d8304a"), (120, "#3c8f6a")):
        p.dot(x, 455, 50, c, 24)
        p.dot(x - 20, 420, 22, SKIN)
    text(p, 90, 375, "Z z z", 30)
    burglar(p, 330, 480, 290, "up", True, True)
    cradle(p, 215, 510, 1.1, True)
    balloon(p, 150, 200, "WAAAH!", 40, (210, 410), "#ffd25a")
    out.append(p)
    p = nursery(False)
    burglar(p, 215, 480, 300, "front", False)
    cradle(p, 215, 515, 1.1, False)
    text(p, 290, 420, "z z z", 24)
    balloon(p, 110, 150, "tip tip tip", 22, (190, 480), "#c9d4ee")
    p.person(45, 490, 200, "#d8304a", "down", hair="#a33")
    p.person(110, 470, 200, "#3c8f6a", "down")
    police(p, 365, 490, 250)
    p.line((365, 300), (365, 278), fill=SKIN, w=9)
    balloon(p, 330, 215, "Shhh.", 30, (355, 275))
    out.append(p)
    p = Panel(NIGHT)
    p.dot(60, 50, 26, "#fff6d0")
    p.box(-5, 430, W + 10, 100, "#38445f")
    p.box(235, 90, 200, 342, "#7c6f8e")
    p.box(280, 230, 100, 202, "#ffe08a")
    burglar(p, 330, 440, 185, "up", False)
    police(p, 238, 480, 200)
    for i, c in enumerate(("#d8304a", "#3c8f6a", "#c07020")):
        x = 165 - 62 * i
        p.person(
            x, 455 + 12 * i, 150, c, "front", hair=("#a33", "#333", "#ccc")[i], sad=True
        )
        cradle(p, x + 8, 512, 0.5, True)
    balloon(p, 95, 210, "WAAAH!", 28, (100, 440), "#ffd25a")
    out.append(p)
    return out


# b: eight socks


def pier(p: Panel) -> None:
    p.box(-5, 300, 250, 22, WOOD)
    for x in (40, 200):
        p.box(x, 322, 18, 210, WOOD)


def shore(level: float = 380) -> Panel:
    p = Panel("#cfe4ee")
    p.box(-5, level, W + 10, H, "#3f86b5")
    pier(p)
    return p


def rod(p: Panel, x: float, y: float, depth: float) -> tuple:
    """The rod from the hand at (x, y), and its line down to `depth`; gives where the hook hangs."""
    p.line((x, y), (330, 110), fill="#6a4a2a", w=6)
    p.line((330, 110), (330, depth), w=2)
    return 330, depth


def sock(p: Panel, x: float, y: float, s: float) -> None:
    """A striped sock whose opening is at (x, y)."""
    p.poly(
        [
            (x - 14 * s, y),
            (x + 14 * s, y),
            (x + 14 * s, y + 40 * s),
            (x + 44 * s, y + 52 * s),
            (x + 40 * s, y + 70 * s),
            (x - 14 * s, y + 64 * s),
        ],
        "#d8304a",
    )
    for i in (1, 2):
        p.box(x - 14 * s, y + 13 * i * s, 28 * s, 6 * s, "#fff")


def fisher(p: Panel, x: float, y: float, s: float, sad: bool, socks: int) -> None:
    """The old man in his long underwear, barefoot or in `socks` socks."""
    p.person(x, y, s, "#efe6d2", "front", hair="#eee", sad=sad)
    for k in (-1, 1):
        if socks:
            p.box(
                x + k * 0.1 * s - 0.06 * s, y - 0.18 * s, 0.12 * s, 0.18 * s, "#d8304a"
            )
        else:
            p.dot(x + k * 0.12 * s, y - 2, 0.07 * s, SKIN, 0.035 * s)


def bucket(p: Panel, x: float, y: float) -> None:
    p.poly([(x - 28, y - 50), (x + 28, y - 50), (x + 20, y), (x - 20, y)], "#9aa4b0")
    fish(p, x, y - 26, 0.35, "#fff")


def fish(p: Panel, x: float, y: float, s: float, c: str = "#f2a03c") -> None:
    p.poly([(x + 38 * s, y), (x + 75 * s, y - 26 * s), (x + 75 * s, y + 26 * s)], c)
    p.dot(x, y, 48 * s, c, 26 * s)
    p.dot(x - 26 * s, y - 6 * s, 4 * s, "#111")


def jumper(p: Panel, x: float, y: float, s: float) -> None:
    """A jumper with eight sleeves, its neck at (x, y)."""
    for k in (-1, 1):
        for i in range(4):
            a = 0.15 + 0.38 * i
            x0, y0 = x + k * 34 * s, y + (14 + 20 * i) * s
            x1, y1 = x0 + k * 72 * s * math.cos(a), y0 + 72 * s * math.sin(a)
            p.line((x0, y0), (x1, y1), w=int(26 * s))
            p.line((x0, y0), (x1, y1), fill="#e8a020", w=int(20 * s))
    p.box(x - 40 * s, y, 80 * s, 100 * s, "#e8a020")


def octopus(p: Panel, x: float, y: float, s: float, sad: bool) -> None:
    for i in range(8):
        k = i - 3.5
        p.line(
            (x + 9 * k * s, y + 30 * s),
            (x + 20 * k * s, y + 75 * s),
            (x + 26 * k * s, y + (105 + 8 * (i % 2)) * s),
            fill="#a24c9c",
            w=int(12 * s),
        )
    p.dot(x, y, 46 * s, "#a24c9c", 50 * s)
    for k in (-1, 1):
        p.dot(x + 17 * k * s, y - 2 * s, 11 * s, "#fff")
        p.dot(x + 17 * k * s, y, 5 * s, "#111")
    box = [x - 15 * s, y + 18 * s, x + 15 * s, y + 36 * s]
    p.d.arc(box, 180 if sad else 0, 360 if sad else 180, fill="#222", width=4)


def peg(p: Panel, x: float, y: float) -> None:
    p.box(x - 4, y - 14, 8, 26, "#f2d08a")


def washing(p: Panel, y: float) -> None:
    p.line((10, y), (410, y), fill="#eee", w=4)
    for x in range(50, 400, 50):
        peg(p, x, y)


def socks() -> list:
    out = []
    p = shore()
    fisher(p, 130, 302, 220, True, 0)
    bucket(p, 45, 300)
    x, y = rod(p, 215, 170, 215)
    sock(p, x, y, 1.3)
    p.line((330, 330), (330, 370), fill="#3f86b5", w=4)
    balloon(p, 120, 40, "A SOCK?", 28, (130, 90))
    out.append(p)
    p = shore()
    fisher(p, 130, 302, 220, False, 2)
    x, y = rod(p, 215, 170, 215)
    sock(p, x, y, 1)
    p.line((5, 60), (290, 60), w=3)
    for i in range(7):
        sock(p, 24 + 38 * i, 62, 0.55)
    text(p, 330, 60, "8!", 40)
    out.append(p)
    p = shore()
    fisher(p, 125, 302, 230, False, 2)
    jumper(p, 125, 142, 0.95)
    bucket(p, 30, 300)
    rod(p, 215, 200, 380)
    balloon(p, 130, 40, "WARM!", 32, (125, 85))
    out.append(p)
    p = Panel("#cfe4ee")
    p.box(-5, 150, W + 10, H, "#3f86b5")
    p.box(-5, 110, 180, 14, WOOD)
    p.person(110, 110, 95, "#e8a020", "front", hair="#eee")
    p.line((150, 60), (300, 20), fill="#6a4a2a", w=4)
    p.line((300, 20), (300, 265), w=2)
    washing(p, 250)
    p.box(286, 262, 28, 90, "#3c8f6a")
    octopus(p, 140, 355, 1.0, True)
    balloon(p, 310, 430, "BRRR!", 30, (200, 370))
    out.append(p)
    p = Panel("#cfe4ee")
    p.box(-5, 150, W + 10, H, "#3f86b5")
    p.box(-5, 110, 180, 14, WOOD)
    fisher(p, 110, 110, 95, True, 0)
    p.line((150, 60), (300, 20), fill="#6a4a2a", w=4)
    p.line((300, 20), (300, 235), w=2)
    p.line((10, 230), (410, 230), fill="#eee", w=4)
    for i in range(8):
        sock(p, 25 + 26 * i, 232, 0.5)
        peg(p, 25 + 26 * i, 230)
    jumper(p, 320, 236, 0.6)
    octopus(p, 190, 380, 0.95, False)
    out.append(p)
    p = shore()
    fisher(p, 130, 302, 220, False, 0)
    bucket(p, 45, 300)
    x, y = rod(p, 215, 170, 235)
    fish(p, 325, 262, 1.1)
    p.box(320, 214, 14, 44, "#f2d08a")
    p.line((330, 520), (345, 430), (375, 350), fill="#a24c9c", w=18)
    p.line((375, 350), (395, 320), fill="#a24c9c", w=12)
    out.append(p)
    return out


# c: two globes


def globe(p: Panel, x: float, y: float, r: float) -> None:
    """The glass and its foot; what is in it is drawn after."""
    p.poly(
        [
            (x - 0.7 * r, y + 0.7 * r),
            (x + 0.7 * r, y + 0.7 * r),
            (x + 0.9 * r, y + 1.2 * r),
            (x - 0.9 * r, y + 1.2 * r),
        ],
        "#6a4a2a",
    )
    p.dot(x, y, r, "#cfe8f6")
    p.d.chord(
        [x - r, y - r, x + r, y + r], 25, 155, fill="#fff", outline="#222", width=2
    )


def flakes(p: Panel, x: float, y: float, w: float, h: float, n: int, r: float) -> None:
    for i in range(n):
        a, b = (i * 0.7549) % 1, (i * 0.5698) % 1
        p.d.ellipse(
            [x + a * w - r, y + b * h - r, x + a * w + r, y + b * h + r],
            fill="#fff",
            outline="#9ab",
        )


def her(p: Panel, x: float, y: float, s: float, arms: str, sad: bool = False) -> None:
    p.person(x, y, s, "#d8304a", arms, hair="#8a2a1a", sad=sad)


def him(p: Panel, x: float, y: float, s: float, arms: str, sad: bool = False) -> None:
    p.person(x, y, s, "#2f6fd0", arms, hair="#2f6fd0", sad=sad)


def hut(p: Panel, x: float, y: float, s: float, c: str) -> None:
    p.box(x - 40 * s, y - 60 * s, 80 * s, 60 * s, c)
    p.poly(
        [(x - 52 * s, y - 60 * s), (x, y - 105 * s), (x + 52 * s, y - 60 * s)], "#fff"
    )


def room(window: bool = True) -> Panel:
    p = Panel("#e8c99a")
    if window:
        p.box(280, 40, 120, 130, "#9fc3dc")
    p.box(-5, 440, W + 10, 90, WOOD)
    return p


def globes() -> list:
    out = []
    p = room()
    her(p, 210, 700, 560, "front")
    globe(p, 210, 400, 92)
    him(p, 210, 455, 90, "up", True)
    flakes(p, 145, 325, 130, 110, 34, 5)
    for k in (-1, 1):
        p.line((210 + 105 * k, 350), (210 + 122 * k, 400), (210 + 105 * k, 450), w=5)
    text(p, 80, 40, "SHAKE!", 32)
    out.append(p)
    p = Panel("#a9bccb")
    p.box(-5, 380, W + 10, 150, "#fff")
    hut(p, 290, 400, 1.9, "#b5503a")
    her(p, 120, 470, 220, "front", True)
    p.line((160, 370), (200, 480), fill="#6a4a2a", w=7)
    p.box(182, 470, 40, 34, "#8a8f98")
    flakes(p, 0, 0, W, 400, 90, 8)
    out.append(p)
    p = room()
    flakes(p, 285, 45, 110, 120, 30, 5)
    her(p, 210, 700, 560, "front", True)
    globe(p, 210, 400, 92)
    him(p, 200, 440, 90, "up", True)
    flakes(p, 135, 315, 150, 150, 90, 6)
    for k in (-1, 1):
        for j in (0, 18):
            p.line(
                (210 + (105 + j) * k, 340),
                (210 + (124 + j) * k, 400),
                (210 + (105 + j) * k, 460),
                w=6,
            )
    text(p, 140, 40, "SHAKE! SHAKE!", 32)
    out.append(p)
    p = Panel("#7f93a4")
    p.box(-5, 250, W + 10, 280, "#fff")
    hut(p, 290, 350, 1.9, "#b5503a")
    p.box(180, 300, 240, 230, "#fff")
    her(p, 110, 470, 220, "up", True)
    p.box(-5, 345, 230, 185, "#fff")
    flakes(p, 0, 0, W, 520, 170, 10)
    out.append(p)
    p = room(False)
    him(p, 210, 700, 560, "front")
    globe(p, 210, 400, 105)
    her(p, 180, 475, 125, "front")
    p.box(212, 440, 80, 8, "#7a5230")
    globe(p, 250, 413, 21)
    him(p, 250, 428, 28, "down")
    balloon(p, 110, 50, "Gently...", 28, (170, 230))
    balloon(p, 330, 260, "Gently...", 20, (190, 380))
    out.append(p)
    p = room()
    p.box(20, 330, 380, 20, "#7a5230")
    for x in (40, 370):
        p.box(x, 350, 14, 170, "#7a5230")
    him(p, 105, 480, 330, "front")
    p.box(20, 330, 380, 20, "#7a5230")
    p.box(150, 300, 26, 28, "#fff")
    globe(p, 290, 215, 98)
    her(p, 250, 275, 105, "front")
    p.box(230, 250, 110, 8, "#7a5230")
    p.box(266, 238, 10, 11, "#fff")
    globe(p, 312, 226, 19)
    him(p, 312, 240, 26, "down")
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", quiet), ("b", socks), ("c", globes)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        last.six.sheet(pictures[:4]).save(folder / "first.png")
        last.six.sheet(pictures).save(folder / "second.png")
