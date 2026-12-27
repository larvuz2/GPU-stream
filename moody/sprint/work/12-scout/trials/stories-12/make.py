# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the other four stories of `stories-11.md` as six rough pictures each: `python3 make.py <folder>`.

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
RED, BLUE, GREEN, SNOW, SAND = "#e8503a", "#3a6fd0", "#3c8f4a", "#eef6fa", "#ecca86"


def cake(p: Panel, x: float, y: float, s: float, lit: int) -> None:
    """A cake on a plate whose bottom stands at (x, y), with three candles, `lit` of them burning."""
    p.dot(x, y, 34 * s, "#ffffff", 6 * s)
    p.box(x - 24 * s, y - 26 * s, 48 * s, 24 * s, "#f0a0b8")
    for i in range(3):
        cx = x + (i - 1) * 15 * s
        p.line((cx, y - 26 * s), (cx, y - 42 * s), fill="#4a78c0", w=max(3, int(5 * s)))
        if i < lit:
            p.dot(cx, y - 49 * s, 5 * s, "#ffc020", 8 * s)


def house(p: Panel, x: float, y: float, s: float, c: str) -> None:
    p.box(x - 32 * s, y - 50 * s, 64 * s, 50 * s, c)
    p.poly(
        [(x - 42 * s, y - 50 * s), (x, y - 88 * s), (x + 42 * s, y - 50 * s)], "#a5523a"
    )
    p.box(x - 10 * s, y - 28 * s, 20 * s, 28 * s, "#ffe9a0")


def girl(p: Panel, x: float, y: float, s: float, arms: str = "down", sad=False) -> None:
    p.person(x, y, s, "#f2b632", arms, hair="#8a4a20", sad=sad)


def granny(p: Panel, x: float, y: float, s: float, arms: str = "down") -> None:
    p.person(x, y, s, "#7a4fa0", arms, hair="#e8e8e8")


def penguin(p: Panel, x: float, y: float, s: float) -> None:
    p.dot(x, y - 22 * s, 13 * s, "#222", 22 * s)
    p.dot(x, y - 18 * s, 8 * s, "#ffffff", 16 * s)
    p.poly(
        [(x + 6 * s, y - 38 * s), (x + 20 * s, y - 34 * s), (x + 6 * s, y - 31 * s)],
        "#f0a020",
    )


def camel(p: Panel, x: float, y: float, s: float, scarf: bool = False) -> None:
    c = "#c08a4a"
    for j in (-26, -14, 14, 26):
        p.line((x + j * s, y - 30 * s), (x + j * s, y), fill=c, w=int(7 * s))
    p.dot(x, y - 40 * s, 36 * s, c, 15 * s)
    p.dot(x, y - 56 * s, 14 * s, c)
    p.line((x + 30 * s, y - 42 * s), (x + 48 * s, y - 78 * s), fill=c, w=int(11 * s))
    p.dot(x + 56 * s, y - 82 * s, 13 * s, c, 8 * s)
    if scarf:
        p.line(
            (x + 32 * s, y - 56 * s), (x + 50 * s, y - 60 * s), fill=RED, w=int(9 * s)
        )
        p.line(
            (x + 36 * s, y - 56 * s), (x + 32 * s, y - 28 * s), fill=RED, w=int(8 * s)
        )


def paper_map(p: Panel, y: float, h: float, crease: bool = False) -> None:
    """The country as one sheet: green on the left, sand, sea, and snow on the right."""
    bands = (
        (10, 90, "#a8d08a"),
        (100, 100, SAND),
        (200, 110, "#6ab0d8"),
        (310, 100, SNOW),
    )
    for x, w, c in bands:
        p.d.rectangle([x, y, x + w, y + h], fill=c)
    p.d.rectangle([10, y, 410, y + h], outline="#222", width=3)
    if crease:
        p.line((210, y), (210, y + h), fill="#777", w=3)


def fold() -> list:
    desk = "#7a5a44"
    out = []
    p = Panel(desk)
    paper_map(p, 110, 300)
    for i in range(12):
        x = 95 + 20 * i
        p.line(
            (x, 300 + 14 * math.sin(i)),
            (x + 9, 300 + 14 * math.sin(i + 0.5)),
            fill=RED,
            w=5,
        )
    house(p, 50, 290, 0.8, "#f2d27a")
    girl(p, 60, 395, 105, "up")
    cake(p, 60, 292, 0.8, 3)
    house(p, 362, 290, 0.8, "#c8a0d8")
    granny(p, 362, 385, 85)
    camel(p, 150, 240, 0.7)
    penguin(p, 330, 200, 0.9)
    out.append(p)
    p = Panel(desk)
    paper_map(p, 110, 300)
    camel(p, 170, 220, 0.7)
    house(p, 50, 240, 0.6, "#f2d27a")
    house(p, 375, 240, 0.6, "#c8a0d8")
    girl(p, 140, 400, 130, "up", sad=True)
    cake(p, 140, 270, 0.9, 1)
    p.dot(300, 380, 18, "#ffffff")
    for i in range(9):
        p.line((190 + 20 * i, 330), (199 + 20 * i, 330), fill=RED, w=5)
    out.append(p)
    p = Panel(desk)
    p.poly([(10, 250), (210, 330), (210, 510), (10, 430)], SAND)
    p.poly([(210, 330), (330, 120), (400, 290), (210, 510)], "#6ab0d8")
    p.poly([(330, 120), (385, 30), (415, 190), (400, 290)], SNOW)
    house(p, 382, 120, 0.4, "#c8a0d8")
    girl(p, 150, 430, 240, "front")
    p.line((185, 292), (330, 130), fill="#f2b632", w=15)
    p.dot(334, 126, 10, "#f0c09a")
    cake(p, 50, 420, 0.8, 1)
    p.d.arc([190, 20, 390, 220], 190, 270, fill="#ffffff", width=8)
    p.poly([(186, 118), (206, 112), (192, 92)], "#ffffff")
    out.append(p)
    p = Panel(desk)
    p.poly([(10, 200), (210, 260), (210, 500), (10, 440)], "#a8d08a")
    p.poly([(410, 200), (210, 260), (210, 500), (410, 440)], SNOW)
    house(p, 70, 260, 1, "#f2d27a")
    house(p, 350, 260, 1, "#c8a0d8")
    girl(p, 150, 440, 160, "front")
    granny(p, 280, 440, 160, "front")
    cake(p, 214, 372, 1, 1)
    out.append(p)
    p = Panel(desk)
    p.poly([(10, 120), (210, 200), (210, 500), (10, 440)], SAND)
    p.poly([(410, 120), (210, 200), (210, 500), (410, 440)], SNOW)
    camel(p, 110, 400, 1.6)
    penguin(p, 255, 400, 1.7)
    penguin(p, 320, 380, 1.5)
    penguin(p, 375, 390, 1.3)
    text(p, 240, 220, "!", 60)
    text(p, 200, 180, "?", 60)
    out.append(p)
    p = Panel(desk)
    paper_map(p, 110, 300, crease=True)
    house(p, 50, 240, 0.7, "#f2d27a")
    girl(p, 50, 330, 70)
    house(p, 375, 200, 0.6, "#c8a0d8")
    camel(p, 345, 395, 0.95, scarf=True)
    penguin(p, 328, 270, 0.9)
    penguin(p, 140, 300, 1.1)
    p.line((172, 310), (172, 215), w=4)
    p.d.pieslice([128, 180, 216, 260], 180, 360, fill=RED, outline="#222")
    out.append(p)
    return out


COATS = ("#c0503a", "#3c8f6a", "#7a4fa0", "#4a78b0", "#8a8a4a", "#b05a80", "#557")


def hero(p: Panel, x: float, y: float, s: float, arms="down", sad=False) -> None:
    p.person(x, y, s, "#f2b632", arms, hair="#222", sad=sad)


def row(p: Panel, x: float, y: float, s: float, n: int, step: float) -> None:
    for i in range(n - 1, -1, -1):
        p.person(
            x + step * i,
            y - 3 * i,
            s,
            COATS[i % 7],
            hair=("#8a4a20", "#ddd", "#222")[i % 3],
        )


def street() -> Panel:
    p = Panel("#cfe0ea")
    p.box(-5, 60, W + 10, 350, "#c9a27a")
    for y in range(90, 400, 40):
        p.line((0, y), (W, y), fill="#b58c62", w=2)
    p.box(-5, 410, W + 10, 120, "#9aa0a8")
    return p


def kneel(p: Panel, x: float, y: float) -> None:
    """The man on one knee, both hands at his shoe."""
    p.line((x, y - 70), (x + 40, y - 60), (x + 42, y), w=18)
    p.line((x, y - 70), (x - 20, y - 5), (x - 65, y - 5), w=18)
    p.poly(
        [(x - 22, y - 70), (x + 22, y - 70), (x + 42, y - 150), (x + 2, y - 160)],
        "#f2b632",
    )
    p.line((x + 30, y - 140), (x + 48, y - 14), fill="#f2b632", w=15)
    p.dot(x + 34, y - 182, 28, "#f0c09a")
    p.d.pieslice([x + 4, y - 212, x + 64, y - 154], 180, 360, fill="#222")
    p.box(x + 28, y - 12, 44, 14, "#ffffff")


def queue() -> list:
    out = []
    p = street()
    kneel(p, 110, 490)
    cake(p, 215, 495, 1, 1)
    p.person(330, 495, 220, COATS[0], hair="#8a4a20")
    out.append(p)
    p = street()
    row(p, 175, 495, 180, 6, 48)
    hero(p, 80, 500, 200, "front", True)
    cake(p, 28, 440, 0.8, 1)
    text(p, 80, 250, "?", 60)
    out.append(p)
    p = Panel("#dfe8d8")
    p.box(-5, 410, W + 10, 120, "#9aa0a8")
    for x in (20, 160, 300):
        p.box(x, 170, 100, 240, "#c9a27a")
        p.poly([(x - 10, 170), (x + 50, 110), (x + 110, 170)], "#a5523a")
    row(p, 165, 495, 150, 7, 40)
    hero(p, 75, 500, 165, "front", True)
    cake(p, 34, 432, 0.8, 1)
    p.line((130, 60), (40, 60), w=8)
    p.poly([(46, 42), (46, 78), (16, 60)], "#222")
    out.append(p)
    p = Panel("#f2e2c0")
    p.box(-5, 420, W + 10, 110, "#a8683c")
    p.box(290, 150, 105, 275, "#cfe0ea")
    row(p, 330, 425, 170, 3, 34)
    p.box(100, 370, 130, 14, "#ffffff")
    p.line((165, 384), (165, 490), w=8)
    cake(p, 165, 368, 1, 1)
    p.box(40, 380, 46, 10, "#7a4a2a")
    p.line((40, 300), (40, 490), w=7)
    p.line((84, 390), (84, 490), w=7)
    p.box(60, 70, 130, 60, "#ffffff")
    text(p, 125, 100, "40!", 40)
    hero(p, 250, 500, 210, "front", True)
    out.append(p)
    p = Panel("#f2e2c0")
    p.box(-5, 420, W + 10, 110, "#a8683c")
    p.box(60, 40, 130, 60, "#ffffff")
    text(p, 125, 70, "40!", 40)
    for i in range(6):
        p.person(35 + 70 * i, 400, 150, COATS[i], "up", hair=("#ddd", "#222")[i % 2])
    hero(p, 210, 480, 200, "up")
    p.box(-5, 470, W + 10, 60, "#ffffff")
    for i in range(6):
        p.dot(35 + 70 * i, 490, 24, "#dfeaf5", 8)
        p.poly([(25 + 70 * i, 488), (47 + 70 * i, 488), (47 + 70 * i, 468)], "#f0a0b8")
    out.append(p)
    p = street()
    p.box(20, 200, 110, 210, "#5a3820")
    p.box(35, 215, 80, 60, "#ffe9a0")
    p.person(215, 495, 200, COATS[1], "front", hair="#ddd")
    row(p, 290, 495, 180, 4, 42)
    hero(p, 75, 500, 200, "up")
    text(p, 215, 200, "?", 56)
    p.poly([(120, 430), (150, 430), (150, 402)], "#f0a0b8")
    out.append(p)
    return out


def bean(p: Panel, x: float, y: float, lean: float, sweep: bool = False) -> None:
    """A pot at (x, y) with a shoot whose tip leans `lean` pixels to the side; `sweep` shows the tip's round."""
    if sweep:
        p.d.ellipse([x - 78, y - 235, x + 78, y - 195], outline="#ffffff", width=6)
        for k in (-70, -30, 30):
            p.line((x, y - 130), (x + k, y - 215), fill="#a8d8a8", w=6)
    p.line(
        (x, y - 50),
        (x + 4, y - 130),
        (x + lean * 0.6, y - 190),
        (x + lean, y - 215),
        fill=GREEN,
        w=10,
    )
    for k, q in ((-1, 95), (1, 125)):
        p.dot(x + 20 * k, y - q, 19, "#5ab86a", 10)
    p.poly([(x - 36, y - 55), (x + 36, y - 55), (x + 26, y), (x - 26, y)], "#b5643c")


def sill(sky: str = "#cfe4f2") -> Panel:
    p = Panel(sky)
    p.box(-5, 400, W + 10, 130, "#c8a070")
    return p


def speed(p: Panel, words: str) -> None:
    """The timeline under the picture: a short clip, and its speed."""
    p.box(20, 440, 380, 60, "#2a2a34")
    p.box(30, 450, 130, 40, "#8060d0")
    font = six.ImageFont.truetype(six.FONT, 30)
    p.d.text((262, 453), words, fill="#ffffff", font=font)


def beans() -> list:
    out = []
    p = sill()
    bean(p, 75, 400, 0)
    bean(p, 270, 400, 0)
    p.box(150, 415, 70, 44, "#20242c")
    p.dot(185, 412, 16, "#9fd0f0")
    girl(p, 372, 520, 200, "down", sad=True)
    text(p, 372, 280, "z z", 34)
    out.append(p)
    p = Panel("#1d2026")
    p.box(30, 30, 360, 390, "#cfe4f2")
    p.box(30, 370, 360, 50, "#c8a070")
    bean(p, 115, 400, 72, True)
    bean(p, 305, 400, -72, True)
    speed(p, "5000%")
    out.append(p)
    p = Panel("#cfe4f2")
    p.line((-5, 440), (110, 330), (165, 270), fill=GREEN, w=30)
    p.line((425, 440), (320, 320), (262, 270), fill=GREEN, w=30)
    p.d.arc([60, 150, 180, 290], 270, 30, fill="#ffffff", width=8)
    p.d.arc([245, 150, 365, 290], 150, 270, fill="#ffffff", width=8)
    p.line((178, 330), (250, 330), fill=RED, w=5)
    for x in (178, 250):
        p.line((x, 315), (x, 345), fill=RED, w=5)
    out.append(p)
    p = sill()
    bean(p, 130, 400, 0)
    bean(p, 255, 400, 0)
    girl(p, 365, 520, 260, "front")
    p.line((330, 370), (292, 372), fill="#f2b632", w=18)
    p.line((370, 440), (300, 440), w=7)
    p.poly([(306, 426), (306, 454), (282, 440)], "#222")
    out.append(p)
    p = Panel("#1d2026")
    p.box(30, 30, 360, 390, "#cfe4f2")
    p.box(30, 370, 360, 50, "#c8a070")
    bean(p, 150, 400, 40)
    bean(p, 270, 400, -40)
    pts = [[], []]
    for i in range(60):
        for k in (0, 1):
            pts[k].append((210 + 20 * math.sin(i / 5 + k * math.pi), 190 - 2.2 * i))
    for k in (0, 1):
        p.line((190 + 40 * k, 188), *pts[k], fill=(GREEN, "#2f7040")[k], w=9)
    speed(p, "5000%")
    out.append(p)
    p = sill("#f6dcb8")
    bean(p, 60, 400, 20)
    bean(p, 140, 400, -10)
    p.dot(330, 370, 62, "#f0c09a")
    p.d.pieslice([266, 300, 394, 430], 180, 360, fill="#8a4a20")
    for x in (308, 350):
        p.line((x - 10, 375), (x + 10, 375), w=4)
    p.d.arc([312, 385, 348, 405], 0, 180, fill="#222", width=3)
    p.line((420, 440), (250, 440), fill="#f2b632", w=34)
    p.line((250, 440), (180, 300), fill="#f0c09a", w=20)
    p.line((130, 190), (150, 250), (170, 300), fill=GREEN, w=9)
    for i in range(6):
        x, y = 184 + 10 * i, 306 + 22 * i
        p.line((x - 20, y + 4), (x + 20, y - 8), fill=GREEN, w=8)
    out.append(p)
    return out


def figure(
    p: Panel, x: float, y: float, r: float, t: float, mood: str = "glad", arm=None
) -> None:
    """Somebody between round (`t` 0) and square (`t` 1), as the Blend command makes them."""
    pts = []
    for i in range(72):
        a = i * math.tau / 72
        c, s = math.cos(a), math.sin(a)
        q = (1 - t) + t / max(abs(c), abs(s))
        pts.append((x + r * q * c, y - r - 0.4 * r + r * q * s))
    mix = [round((1 - t) * a + t * b) for a, b in zip((232, 80, 58), (58, 111, 208))]
    for k in (-1, 1):
        p.line(
            (x + 0.4 * k * r, y - 0.5 * r), (x + 0.4 * k * r, y), w=max(3, int(r / 9))
        )
    p.d.polygon(pts, fill=tuple(mix), outline="#222")
    for k in (-1, 1):
        p.dot(x + 0.35 * k * r, y - 1.65 * r, 0.12 * r, "#222")
    up = mood == "glad"
    low = 0 if up else 0.2 * r
    p.d.arc(
        [x - 0.35 * r, y - 1.4 * r + low, x + 0.35 * r, y - 0.95 * r + low],
        0 if up else 180,
        180 if up else 360,
        fill="#222",
        width=3,
    )
    if arm:
        p.line(
            (x + math.copysign(0.95 * r, arm[0] - x), y - 1.2 * r),
            arm,
            w=max(3, int(r / 9)),
        )


def flower(p: Panel, x: float, y: float, s: float = 1) -> None:
    p.line((x, y), (x, y - 34 * s), fill=GREEN, w=4)
    for i in range(5):
        a = i * math.tau / 5
        p.dot(
            x + 9 * s * math.cos(a), y - 42 * s + 9 * s * math.sin(a), 7 * s, "#ffd23a"
        )


def page() -> Panel:
    p = Panel("#fbfaf4")
    p.line((0, 400), (W, 400), fill="#bbb", w=3)
    return p


def blend() -> list:
    out = []
    p = page()
    figure(p, 62, 400, 46, 0, arm=(125, 320))
    flower(p, 127, 325)
    figure(p, 358, 400, 46, 1, "sad")
    text(p, 358, 240, "?!", 44)
    out.append(p)
    p = page()
    for i in range(7):
        figure(p, 33 + 59 * i, 400, 25, i / 6, "sad" if i == 6 else "glad")
    p.box(95, 60, 230, 56, "#8060d0")
    text(p, 210, 88, "Blend", 30)
    p.poly(
        [
            (290, 92),
            (290, 136),
            (301, 126),
            (309, 142),
            (317, 138),
            (309, 122),
            (324, 122),
        ],
        "#ffffff",
    )
    out.append(p)
    p = page()
    for i in range(3):
        figure(
            p,
            75 + 135 * i,
            400,
            52,
            (1 + i) / 6,
            arm=(147 + 135 * i, 300) if i < 2 else None,
        )
    flower(p, 147, 305, 1.2)
    p.line((160, 215), (290, 215), w=6)
    p.poly([(284, 200), (284, 230), (310, 215)], "#222")
    out.append(p)
    p = page()
    figure(p, 60, 400, 38, 4 / 6)
    figure(p, 175, 400, 42, 5 / 6, arm=(248, 310))
    flower(p, 250, 318, 1.2)
    figure(p, 335, 400, 52, 1, arm=(256, 320))
    out.append(p)
    p = page()
    figure(p, 130, 400, 60, 0, arm=(205, 315))
    figure(p, 290, 400, 60, 1, arm=(212, 315))
    flower(p, 210, 318, 1.2)
    for i, x in enumerate((25, 60, 365, 398)):
        figure(p, x, 250 if i in (0, 3) else 215, 13, (1, 2, 4, 5)[i] / 6)
    figure(p, 210, 500, 32, 0.5)
    out.append(p)
    p = Panel("#d8c8a8")
    p.box(40, 50, 340, 400, "#8a5a2a")
    p.box(62, 72, 296, 356, "#fbfaf4")
    figure(p, 135, 400, 56, 0, arm=(195, 350))
    figure(p, 285, 400, 56, 1, arm=(225, 350))
    figure(p, 210, 405, 30, 0.5)
    flower(p, 210, 318, 0.8)
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", fold), ("b", queue), ("c", beans), ("d", blend)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
