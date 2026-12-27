# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the first two stories of `stories-13.md` as six rough pictures each: `python3 make.py <folder>`.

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
Panel, W, H, text = six.Panel, six.W, six.H, six.text
SNOW, DENT, RED, ICE = "#f4f8fc", "#a9bfd6", "#d8304a", "#dcebf7"
COATS = ("#3c6fb0", "#3c8f6a", "#7a4fa0", "#8a6a3a")


def foot(p: Panel, x: float, y: float, s: float, toes: int = 1) -> None:
    """A bare footprint in the snow, toes up (1) or down (-1)."""
    p.dot(x, y, 22 * s, DENT, 36 * s)
    for i in range(5):
        p.dot(x + (i - 2) * 11 * s, y - toes * 46 * s, 6 * s, DENT, 8 * s)


def house(p: Panel, x: float, y: float, s: float) -> None:
    p.box(x - 40 * s, y - 60 * s, 80 * s, 60 * s, "#c9945a")
    p.poly([(x - 52 * s, y - 60 * s), (x, y - 105 * s), (x + 52 * s, y - 60 * s)], SNOW)
    p.box(x - 11 * s, y - 34 * s, 22 * s, 34 * s, "#5a3820")


def mitten(p: Panel, x: float, y: float, s: float) -> None:
    p.dot(x, y - 14 * s, 15 * s, RED, 20 * s)
    p.dot(x + 17 * s, y - 8 * s, 7 * s, RED, 11 * s)
    p.box(x - 14 * s, y + 2 * s, 28 * s, 12 * s, "#ffffff")


def giant(p: Panel, x: float, y: float, s: float) -> None:
    """Somebody made of snow, standing at (x, y)."""
    for k in (-1, 1):
        p.dot(x + k * 22 * s, y - 18 * s, 17 * s, ICE, 22 * s)
        p.line(
            (x + k * 38 * s, y - 100 * s),
            (x + k * 66 * s, y - 52 * s),
            fill=ICE,
            w=max(4, int(20 * s)),
        )
    p.dot(x, y - 75 * s, 50 * s, ICE, 52 * s)
    p.dot(x, y - 145 * s, 34 * s, ICE)
    for k in (-1, 1):
        p.dot(x + k * 11 * s, y - 150 * s, max(2, 4 * s), "#222")
    p.d.arc(
        [x - 14 * s, y - 145 * s, x + 14 * s, y - 126 * s], 0, 180, fill="#222", width=3
    )


def fork(p: Panel, x: float, y: float, h: float) -> None:
    p.line((x, y), (x, y - h), fill="#6a4a2a", w=6)
    for k in (-10, 0, 10):
        p.line((x + k, y - h), (x + k, y - h - 26), fill="#555", w=4)
    p.line((x - 10, y - h), (x + 10, y - h), fill="#555", w=4)


def crowd(p: Panel, y: float, s: float, xs: tuple, sad: bool = True) -> None:
    for i, x in enumerate(xs):
        fork(p, x + 0.22 * s, y, 1.05 * s)
        p.person(
            x, y, s, COATS[i % 4], hair=("#8a4a20", "#ddd", "#222")[i % 3], sad=sad
        )


def girl(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = False
) -> None:
    p.person(x, y, s, "#f2b632", arms, hair="#8a4a20", sad=sad)


def prints() -> list:
    out = []
    p = Panel(SNOW)
    p.box(-5, -5, W + 10, 120, "#c4d6ea")
    for x in (50, 370):
        house(p, x, 150, 0.9)
    foot(p, 210, 330, 3.4, -1)
    crowd(p, 505, 95, (50, 120, 300, 365))
    text(p, 210, 90, "!!", 60)
    out.append(p)

    p = Panel(SNOW)
    p.box(-5, -5, W + 10, 200, "#c4d6ea")
    p.poly([(90, 195), (230, 20), (400, 195)], "#e6eef6")
    for x, y, s in ((235, 100, 0.35), (205, 160, 0.4)):
        foot(p, x, y, s, -1)
    for x, y, s in (
        (90, 270, 1.7),
        (200, 330, 1.3),
        (285, 385, 0.95),
        (350, 430, 0.65),
    ):
        foot(p, x, y, s, -1)
    crowd(p, 505, 110, (60, 130, 200))
    out.append(p)

    p = Panel(SNOW)
    for i in range(5):
        s = 1.1 - 0.2 * i
        foot(p, 60 + 78 * i, 180 + 12 * i, s, -1)
        p.dot(60 + 78 * i, 255 + 6 * i, 30 * s, "#8cc4e8", 9 * s)
    crowd(p, 505, 170, (90, 210))
    text(p, 320, 380, "?", 90)
    out.append(p)

    p = Panel(SNOW)
    p.box(230, 60, 200, 330, "#c9945a")
    p.box(275, 150, 100, 240, "#5a3820")
    p.box(255, 390, 140, 22, "#b8b8c0")
    for i in range(6):
        foot(p, 40 + 40 * i, 470 - 10 * i, 0.32 - 0.03 * i, -1)
    crowd(p, 330, 150, (50, 130))
    out.append(p)

    p = Panel("#5a3820")
    p.box(-5, 330, W + 10, 210, "#b8b8c0")
    p.dot(150, 440, 125, "#8cc4e8", 40)
    mitten(p, 150, 425, 2)
    girl(p, 335, 505, 250, "down", sad=False)
    mitten(p, 378, 418, 1)
    p.dot(130, 140, 118, "#ffffff", 100)
    for r, x, y in ((14, 230, 245), (8, 265, 275)):
        p.dot(x, y, r, "#ffffff")
    for x, s in ((75, 0.85), (155, 0.5), (205, 0.25)):
        giant(p, x, 200, s)
        mitten(p, x + 60 * s, 200 - 45 * s, 0.35)
    out.append(p)

    p = Panel("#c4d6ea")
    p.poly([(-5, 530), (-5, 400), (210, 330), (430, 400), (430, 530)], SNOW)
    giant(p, 215, 400, 1.7)
    for k in (-1, 1):
        mitten(p, 215 + k * 118, 318, 2)
    girl(p, 215, 505, 95, "up")
    for i, x in enumerate((60, 130, 300, 365)):
        p.person(x, 510, 95, COATS[i], "front", hair=("#8a4a20", "#ddd", "#222")[i % 3])
        p.line((x - 18, 470), (x + 14, 445), fill="#555", w=4)
        p.line((x + 18, 470), (x - 14, 445), fill="#555", w=4)
        p.dot(x, 470, 10, RED)
    out.append(p)
    return out


NIGHT = "#28304c"


def street(lamp: float | None = None) -> Panel:
    p = Panel(NIGHT)
    p.box(-5, 430, W + 10, 110, "#4a4f66")
    for x, h in ((-10, 250), (110, 300), (230, 230), (330, 280)):
        p.box(x, 430 - h, 110, h, "#363e5e")
    if lamp:
        p.poly([(lamp, 150), (lamp - 95, 490), (lamp + 95, 490)], "#8a7a58")
        p.line((lamp, 440), (lamp, 140), fill="#111", w=8)
        p.dot(lamp, 138, 18, "#ffe08a")
    return p


def light(p: Panel, x: float, y: float, words: str, size: float) -> None:
    font = six.ImageFont.truetype(six.FONT, int(size))
    p.d.text((x, y), words, fill="#ffffff", font=font, anchor="mm")


def man(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = True
) -> None:
    p.person(x, y, s, "#4a78c0", arms, hair="#111", sad=sad)
    p.line(
        (x - 0.12 * s, y - 0.7 * s),
        (x + 0.12 * s, y - 0.7 * s),
        fill=RED,
        w=max(5, int(0.07 * s)),
    )


def scarf(p: Panel, *pts: tuple) -> None:
    p.line(*pts, fill=RED, w=12)


def lantern(p: Panel, x: float, y: float, s: float, lit: bool) -> None:
    if lit:
        p.dot(x, y, 62 * s, "#8a7a58")
    p.box(x - 12 * s, y - 16 * s, 24 * s, 32 * s, "#ffe08a" if lit else "#1a1a22")
    p.d.arc(
        [x - 10 * s, y - 32 * s, x + 10 * s, y - 8 * s], 180, 360, fill="#ddd", width=3
    )


def gran(
    p: Panel, x: float, y: float, s: float, arms: str = "front", sad: bool = False
) -> None:
    p.person(x, y, s, "#a05a8a", arms, hair="#eeeeee", sad=sad)


def steps() -> list:
    out = []
    p = street()
    man(p, 270, 495, 260)
    scarf(p, (262, 320), (150, 345), (-5, 330))
    p.box(-5, 180, 70, 360, "#0c0f1c")
    light(p, 95, 250, "tap", 34)
    light(p, 60, 210, "tap", 26)
    out.append(p)
    p = street(330)
    man(p, 300, 495, 200, "up")
    scarf(p, (292, 360), (180, 385), (-5, 365))
    p.box(-5, 130, 130, 410, "#0c0f1c")
    p.dot(170, 465, 30, "#7a5a3a", 38)
    light(p, 190, 240, "...", 50)
    out.append(p)
    p = street()
    man(p, 330, 480, 220, "up")
    for k in range(3):
        p.line((230, 340 + 45 * k), (275, 340 + 45 * k), fill="#ffffff", w=4)
    scarf(p, (322, 332), (180, 322), (-5, 340))
    p.box(-5, 130, 90, 410, "#0c0f1c")
    light(p, 130, 230, "tap tap tap", 34)
    light(p, 110, 180, "tap tap", 26)
    out.append(p)
    p = Panel(NIGHT)
    p.box(-5, 430, W + 10, 110, "#4a4f66")
    p.box(300, 110, 125, 330, "#7a4a2a")
    p.box(-5, -5, 190, 540, "#0c0f1c")
    man(p, 290, 495, 270, "front")
    p.line((250, 400), (190, 190), fill="#111", w=9)
    p.poly([(190, 190), (160, 240), (225, 235)], "#3a8a6a")
    scarf(p, (282, 312), (200, 350), (100, 385))
    for x in (68, 100):
        p.dot(x, 340, 9, "#ffffff")
        p.dot(x + 2, 340, 4, "#111")
    out.append(p)
    p = Panel(NIGHT)
    p.box(-5, 430, W + 10, 110, "#4a4f66")
    p.box(300, 110, 125, 330, "#7a4a2a")
    p.box(-5, -5, 60, 540, "#0c0f1c")
    man(p, 310, 495, 270, "down")
    gran(p, 135, 495, 165, "front", sad=True)
    scarf(p, (302, 312), (230, 380), (165, 412))
    lantern(p, 85, 440, 1, False)
    for k in (-1, 1):
        p.line(
            (135 + 48 * k, 335),
            (135 + 58 * k, 350),
            (135 + 48 * k, 365),
            fill="#ffffff",
            w=4,
        )
    out.append(p)
    p = street()
    p.dot(385, 262, 85, "#8a7a58")
    man(p, 320, 495, 240, "up", sad=False)
    lantern(p, 385, 262, 1.4, False)
    p.box(371, 243, 28, 38, "#ffe08a")
    scarf(p, (312, 332), (250, 380), (210, 400))
    for i, c in enumerate(("#3c8f6a", "#8a6a3a", "#7a4fa0")):
        x = 125 - 55 * i
        p.person(x, 490, 150 - 15 * i, c, "front", hair=("#8a4a20", "#ddd", "#111")[i])
        lantern(p, x - 20, 470, 0.7, False)
    gran(p, 195, 495, 165)
    lantern(p, 165, 460, 0.8, False)
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", prints), ("b", steps)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
