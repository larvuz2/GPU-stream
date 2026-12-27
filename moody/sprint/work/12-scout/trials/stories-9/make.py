# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the three stories of `stories-9.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location(
    "six", Path(__file__).parent.parent / "stories-6" / "make.py"
)
six = importlib.util.module_from_spec(spec)
spec.loader.exec_module(six)
Panel, W, H, text = six.Panel, six.W, six.H, six.text
GIRL, WALL, SHADE, SILVER = "#f2b632", "#8d86a8", "#4a4460", "#e6ecf2"


def tablet(p: Panel, x: float, y: float, w: float, h: float, label: str) -> None:
    p.box(x, y, w, h, "#20242c")
    p.box(x + 8, y + 8, w - 16, h - 16, "#dfeaf5")
    text(p, x + w / 2, y + h / 2, label, h * 0.36)


def monster(p: Panel, x: float, y: float, s: float) -> None:
    """The shadow on the wall that the sound seems to belong to: round, with two stalks."""
    p.d.ellipse([x - s, y - 1.5 * s, x + s, y], fill=SHADE)
    for k in (-1, 1):
        p.line(
            (x + k * 0.4 * s, y - 1.3 * s),
            (x + k * 0.6 * s, y - 2 * s),
            fill=SHADE,
            w=max(3, int(s / 8)),
        )
        r = s / 9
        p.d.ellipse(
            [x + k * 0.6 * s - r, y - 2 * s - r, x + k * 0.6 * s + r, y - 2 * s + r],
            fill=SHADE,
        )


def hum(p: Panel, x: float, y: float, size: float, rows: int) -> None:
    """The sound as waves that leave (x, y); the larger, the deeper."""
    for i in range(1, rows + 1):
        r = i * size
        p.d.arc([x - r, y - r, x + r, y + r], 200, 340, fill="#ffffff", width=5)


def note(p: Panel, x: float, y: float) -> None:
    p.dot(x, y, 9, "#222", 7)
    p.line((x + 8, y), (x + 8, y - 32), (x + 20, y - 25))


def snail(p: Panel, x: float, y: float, s: float, asleep: bool = False) -> None:
    p.d.ellipse(
        [x - 46 * s, y - 14 * s, x + 50 * s, y + 2 * s],
        fill="#d8b48a",
        outline="#222",
        width=2,
    )
    p.dot(x - 6 * s, y - 28 * s, 26 * s, "#b5643c")
    p.d.arc(
        [x - 22 * s, y - 44 * s, x + 10 * s, y - 12 * s], 0, 300, fill="#222", width=3
    )
    for j in (38, 50):
        p.line(
            (x + j * s, y - 10 * s),
            (x + (j + 6) * s, y - 40 * s),
            fill="#d8b48a",
            w=max(3, int(5 * s)),
        )
        if asleep:
            p.line((x + j * s, y - 42 * s), (x + (j + 12) * s, y - 42 * s), w=3)
        else:
            p.dot(x + (j + 6) * s, y - 43 * s, 5 * s, "#ffffff")


def room(sky: str = WALL) -> Panel:
    p = Panel(sky)
    p.box(-5, 420, W + 10, 110, "#7a5a44")
    p.box(-5, 402, W + 10, 20, "#c9c2d8")
    return p


def groan() -> list:
    p1 = room()
    monster(p1, 215, 400, 185)
    hum(p1, 60, 400, 42, 5)
    p1.line((20, 412), (74, 412), fill=SILVER, w=6)
    p1.box(240, 440, 190, 60, "#e8e0f0")
    p1.person(350, 505, 150, GIRL, "up", hair="#8a4a20", sad=True)
    p2 = room()
    monster(p2, 250, 400, 170)
    hum(p2, 60, 400, 42, 4)
    p2.line((20, 412), (74, 412), fill=SILVER, w=6)
    p2.person(190, 500, 220, GIRL, "front", hair="#8a4a20", sad=True)
    tablet(p2, 70, 330, 92, 70, "1x")
    p3 = room()
    for x, s, label in ((95, 78, "2x"), (300, 40, "4x")):
        monster(p3, x + 20, 300, s)
        tablet(p3, x - 40, 318, 120, 78, label)
    p3.person(215, 510, 170, GIRL, "front", hair="#8a4a20")
    p4 = room()
    tablet(p4, 225, 60, 170, 110, "8x")
    for x, y in ((60, 210), (120, 170), (175, 215)):
        note(p4, x, y)
    p4.line((0, 412), (60, 412), fill=SILVER, w=6)
    snail(p4, 110, 410, 1.1)
    p4.person(320, 510, 240, GIRL, "down", hair="#8a4a20")
    p5 = Panel("#2c3050")
    p5.box(-5, 430, W + 10, 100, "#3c5a44")
    p5.poly([(60, 230), (210, 110), (360, 215), (352, 440), (76, 440)], "#c9a27a")
    for x, y in ((100, 250), (270, 245)):
        p5.box(x, y, 60, 60, "#ffe9a0")
    p5.box(180, 320, 70, 118, "#ffe9a0")
    p5.person(214, 436, 90, GIRL, "front", hair="#8a4a20")
    tablet(p5, 150, 20, 130, 74, "1/8x")
    for k in range(4):
        r = 70 + 45 * k
        p5.d.arc(
            [210 - r, 300 - r, 210 + r, 300 + r], 160, 200, fill="#ffffff", width=6
        )
        p5.d.arc([210 - r, 300 - r, 210 + r, 300 + r], 340, 20, fill="#ffffff", width=6)
    for x, c in ((30, "#d8d8e8"), (385, "#c8d8c8")):
        p5.person(x, 515, 110, c, "up", sad=True)
    p6 = room("#f2dfc0")
    p6.line((0, 470), (215, 470), fill=SILVER, w=8)
    tablet(p6, 262, 395, 120, 84, "1/8x")
    snail(p6, 215, 474, 1.0)
    p6.poly(
        [(214, 392), (190, 366), (202, 350), (214, 362), (226, 350), (238, 366)],
        "#e0455a",
    )
    p6.person(70, 390, 190, GIRL, "down", hair="#8a4a20")
    return [p1, p2, p3, p4, p5, p6]


def plates(p: Panel, x: float, y: float, n: int) -> None:
    for i in range(n):
        p.dot(x, y - 11 * i, 42, "#ffffff", 8)


def bits(p: Panel, x: float, y: float, w: float, n: int, high: float = 26) -> None:
    for i in range(n):
        u, v = (i * 0.618) % 1, (i * 0.414) % 1
        a, b, r = x + (u - 0.5) * w, y - v * high, 8 + 8 * ((i * 0.27) % 1)
        p.poly([(a - r, b), (a + r, b - r / 2), (a + r / 3, b + r)], "#ffffff")


def waiter(
    p: Panel, x: float, y: float, s: float, arms: str = "front", sad: bool = False
) -> None:
    p.person(x, y, s, "#23242e", arms, hair="#c8662c", sad=sad)
    u = s / 10
    for k in (-1, 1):
        p.poly(
            [(x, y - 6.7 * u), (x + k * u, y - 7.2 * u), (x + k * u, y - 6.2 * u)],
            "#d8304a",
        )


def back(p: Panel, x: float, y: float, s: float, coat: str, hair: str) -> None:
    """Somebody seen from behind, coming toward us backward: no face, and arrows that say which way."""
    p.person(x, y, s, coat, "down", hair=hair)
    u = s / 10
    p.dot(x, y - 8.4 * u, 1.7 * u, hair)
    p.line((x, y + 8), (x, y + 34), w=5)
    p.poly([(x - 9, y + 30), (x + 9, y + 30), (x, y + 46)], "#222")


def crash() -> list:
    p1 = Panel("#f3dfc0")
    p1.box(-5, 430, W + 10, 100, "#a8683c")
    waiter(p1, 130, 470, 250, "front", True)
    for i, (x, y) in enumerate(((235, 270), (262, 310), (280, 360), (300, 405))):
        p1.dot(x, y, 38, "#ffffff", 8 + 6 * (i % 2))
    bits(p1, 270, 480, 160, 16)
    p1.person(365, 440, 210, "#f6f6f6", "front", hair="#ffffff", sad=True)
    p2 = Panel("#cfe0ea")
    p2.box(-5, 430, W + 10, 100, "#8a7a6a")
    p2.box(20, 260, 80, 54, "#20242c")
    p2.dot(104, 287, 17, "#9fd0f0")
    for x in (25, 60, 95):
        p2.line((60, 314), (x, 460), w=6)
    p2.dot(38, 274, 6, "#ff3030")
    waiter(p2, 255, 480, 240, "up", True)
    bits(p2, 275, 500, 240, 26)
    p3 = Panel("#1d2026")
    p3.box(50, 40, 320, 330, "#cfe0ea")
    p3.box(50, 320, 320, 50, "#8a7a6a")
    waiter(p3, 170, 345, 200)
    plates(p3, 280, 215, 6)
    bits(p3, 285, 310, 90, 6, 40)
    for x in (250, 310):
        p3.line((x, 300), (x, 250), w=6, fill="#d8304a")
        p3.poly([(x - 13, 254), (x + 13, 254), (x, 232)], "#d8304a")
    p3.box(50, 410, 320, 46, "#6a3fc0")
    for x in (180, 225):
        p3.poly([(x, 433), (x + 34, 414), (x + 34, 452)], "#ffffff")
    p4 = Panel("#f7e6d0")
    p4.box(-5, 430, W + 10, 100, "#a8683c")
    p4.person(130, 480, 260, "#7a2f4a", "front", hair="#222")
    tablet(p4, 185, 280, 110, 80, "")
    plates(p4, 240, 338, 3)
    p4.box(320, 200, 90, 250, "#5a3820")
    p4.box(330, 210, 70, 90, "#cfe6f2")
    waiter(p4, 365, 300, 90, "down", True)
    text(p4, 180, 110, "!", 80)
    p5 = Panel("#f7e6d0")
    p5.box(-5, 330, W + 10, 200, "#a8683c")
    p5.box(160, 90, 100, 245, "#5a3820")
    back(p5, 210, 460, 250, "#23242e", "#c8662c")
    for k in (-1, 1):
        p5.poly([(210, 290), (210 + k * 24, 278), (210 + k * 24, 302)], "#d8304a")
    back(p5, 65, 420, 170, "#f6f6f6", "#e8e8e8")
    back(p5, 355, 420, 170, "#23242e", "#222222")
    p6 = Panel("#dfe6e8")
    p6.box(-5, 400, W + 10, 130, "#9aa4a8")
    bits(p6, 210, 400, 330, 90, 170)
    p6.person(60, 500, 190, "#7a2f4a", "front", hair="#222")
    waiter(p6, 170, 510, 190)
    p6.person(275, 505, 190, "#f6f6f6", "front", hair="#ffffff")
    p6.person(370, 500, 190, "#23242e", "front", hair="#222222")
    for x in (110, 222, 322):
        p6.line((x, 330), (x + 8, 490), fill="#8a5a2a", w=7)
        p6.poly([(x - 10, 488), (x + 28, 486), (x + 34, 512), (x - 14, 514)], "#e0b050")
    return [p1, p2, p3, p4, p5, p6]


def grate(pitch: float, tilt: float, shift: float) -> np.ndarray:
    """How much light one comb lets through: teeth `pitch` pixels apart, turned by `tilt` radians."""
    y, x = np.mgrid[0:690, 0 : 3 * W] / 3
    u = np.abs(((x + y * tilt + shift) / pitch) % 1 - 0.5) * 2
    return np.clip((u - 0.42) / 0.16, 0.15, 1)


def crossed(turn: float, combs: int) -> Image.Image:
    """The combs' shadow: two equal ones, turned against each other, leave level bands a pitch / `turn` apart."""
    light = grate(5, 0, 0)
    if combs == 2:
        light = light * grate(5, turn, 1.5)
    light = light.reshape(230, 3, W, 3).mean(axis=(1, 3))
    low, high = np.array([24, 60, 110]), np.array([190, 235, 255])
    rgb = low + (high - low) * np.clip(light[..., None] * 1.5, 0, 1)
    return Image.fromarray(rgb.astype(np.uint8))


def stage(turn: float, combs: int) -> Panel:
    """The stage: the backdrop with the combs' shadow, the ship, the lamp's light, and the heads of the first row."""
    p = Panel("#5a2230")
    if combs:
        p.im.paste(crossed(turn, combs), (0, 60))
    else:
        p.box(-5, 60, W + 10, 230, "#e8dcc0")
    p.box(-5, 290, W + 10, 70, "#b07a48")
    for k in (0, 1):
        p.poly(
            [
                (k * W, 0),
                (k * W + (1 - 2 * k) * 55, 0),
                (k * W + (1 - 2 * k) * 28, 330),
                (k * W, 330),
            ],
            "#a02838",
        )
    return p


def ship(p: Panel, y: float, tip: float, green: bool = False) -> None:
    c, s = math.cos(tip), math.sin(tip)

    def at(x: float, v: float) -> tuple:
        return 210 + x * c - v * s, y + x * s + v * c

    p.line(at(0, 0), at(0, -120), fill="#5a3820", w=8)
    p.poly([at(6, -118), at(70, -40), at(6, -30)], "#ffffff")
    p.dot(*at(-40, -34), 17, "#9ac86a" if green else "#f0c09a")
    p.poly([at(-64, -44), at(-16, -44), at(-28, -66), at(-52, -66)], "#23304a")
    p.poly([at(-90, -8), at(90, -8), at(60, 34), at(-60, 34)], "#8a4a2a")


def heads(p: Panel) -> None:
    for i, c in enumerate(("#222", "#8a4a20", "#c8a060", "#444", "#a03020")):
        p.dot(40 + 85 * i, 480, 34, c)


def comb(p: Panel, x: float, y: float, s: float) -> None:
    p.box(x, y, 130 * s, 16 * s, "#e07a2a")
    for i in range(16):
        p.line(
            (x + (4 + 8 * i) * s, y + 14 * s),
            (x + (4 + 8 * i) * s, y + 52 * s),
            fill="#e07a2a",
            w=max(2, int(4 * s)),
        )


def wild(p: Panel, x: float, y: float, s: float, arms: str, sad: bool) -> None:
    """The stagehand with the wild hair."""
    u = s / 10
    for i in range(9):
        a = math.pi * (1 + i / 8)
        p.line(
            (x, y - 8.6 * u),
            (x + 3 * u * math.cos(a), y - 8.6 * u + 3 * u * math.sin(a)),
            fill="#c8662c",
            w=max(4, int(u * 0.7)),
        )
    p.person(x, y, s, "#3c6fb0", arms, hair="#c8662c", sad=sad)


def bald(p: Panel, x: float, y: float, s: float, arms: str) -> None:
    p.person(x, y, s, "#5a4a7a", arms, hair="#f0c09a")
    u = s / 10
    p.d.arc(
        [x - u, y - 11.6 * u, x + 1.4 * u, y - 9 * u], 180, 330, fill="#222", width=4
    )


def sea() -> list:
    p1 = stage(0, 0)
    p1.poly([(30, 250), (150, 240), (170, 300), (120, 350), (30, 345)], "#4a90c8")
    p1.poly([(260, 300), (290, 235), (392, 250), (392, 345), (310, 355)], "#4a90c8")
    ship(p1, 300, 0)
    heads(p1)
    p2 = stage(0, 1)
    p2.box(-5, 360, W + 10, 170, "#3a2a30")
    p2.dot(40, 440, 26, "#ffe27a")
    wild(p2, 300, 520, 190, "front", True)
    comb(p2, 95, 415, 1.1)
    p3 = Panel("#3a2a30")
    wild(p3, 120, 500, 300, "front", False)
    bald(p3, 310, 500, 280, "front")
    comb(p3, 40, 330, 0.9)
    comb(p3, 205, 330, 0.9)
    p4 = stage(0.12, 2)
    ship(p4, 285, -0.12)
    p4.box(-5, 360, W + 10, 170, "#3a2a30")
    p4.dot(40, 440, 26, "#ffe27a")
    comb(p4, 95, 400, 1.1)
    comb(p4, 125, 440, 1.1)
    wild(p4, 330, 520, 190, "front", False)
    p5 = stage(0.06, 2)
    ship(p5, 262, 0.42, True)
    for x in range(20, 420, 85):
        p5.box(x - 4, 440, 62, 90, "#8a2a3a")
    for i, c in enumerate(("#c0503a", "#3c8f6a", "#d8a030", "#7a4fa0", "#4a78b0")):
        p5.person(47 + 85 * i, 440, 115, c, "up", sad=True)
    p6 = stage(0, 0)
    ship(p6, 300, 0)
    for x in range(20, 420, 85):
        p6.box(x - 4, 440, 62, 90, "#8a2a3a")
    for i, c in enumerate(("#c0503a", "#3c8f6a", "#d8a030", "#7a4fa0", "#4a78b0")):
        p6.person(47 + 85 * i, 440, 115, c)
    wild(p6, 90, 345, 130, "up", False)
    bald(p6, 345, 345, 130, "up")
    comb(p6, 318, 190, 0.45)
    return [p1, p2, p3, p4, p5, p6]


if __name__ == "__main__":
    for name, story in (("a", groan), ("b", crash), ("c", sea)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
