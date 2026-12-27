# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the two stories of `stories-16.md` as six rough pictures each: `python3 make.py <folder>`.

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
GOLD, RED, BLUE, WATER = "#f2b632", "#d8304a", "#4a78c0", "#8ecbe6"
HERS, HIS = "#ffd25a", "#a9c8ff"
"""The colors of her voice and of his, whoever plays it."""


def balloon(
    p: Panel, x: float, y: float, say: str, size: float, tip: tuple, fill: str = "#fff"
) -> None:
    """Words in a speech balloon round (x, y), whose tail ends at `tip`."""
    w, h = 0.36 * size * len(say) + 14, 0.8 * size + 6
    p.poly([(x - 14, y), (x + 14, y), tip], fill)
    p.d.rounded_rectangle(
        [x - w, y - h, x + w, y + h], 14, fill=fill, outline="#222", width=3
    )
    text(p, x, y, say, size)


def hippo(p: Panel, x: float, y: float, s: float) -> None:
    """A hippo that faces us, sitting, its feet at (x, y)."""
    body = "#9a8fb0"
    p.dot(x, y - 48 * s, 58 * s, body, 48 * s)
    for k in (-1, 1):
        p.dot(x + k * 34 * s, y - 6 * s, 16 * s, body, 9 * s)
        p.dot(x + k * 26 * s, y - 142 * s, 9 * s, body, 11 * s)
    p.dot(x, y - 116 * s, 33 * s, body, 28 * s)
    p.dot(x, y - 88 * s, 45 * s, "#b3a8c6", 25 * s)
    for k in (-1, 1):
        p.dot(x + k * 14 * s, y - 122 * s, 7 * s, "#fff")
        p.dot(x + k * 14 * s, y - 121 * s, 3 * s, "#111")
        p.dot(x + k * 17 * s, y - 98 * s, 4 * s, "#5a4f70")
    p.d.arc(
        [x - 26 * s, y - 100 * s, x + 26 * s, y - 72 * s],
        15,
        165,
        fill="#222",
        width=max(2, int(3 * s)),
    )


def girl(
    p: Panel, x: float, y: float, s: float, arms: str = "front", sad: bool = False
) -> None:
    p.person(x, y, s, GOLD, arms, hair="#a33", sad=sad)


def father(
    p: Panel, x: float, y: float, s: float, paper: bool, sad: bool = False
) -> None:
    """The father in his armchair, behind his newspaper or not."""
    p.box(x - 0.36 * s, y - 0.72 * s, 0.72 * s, 0.62 * s, "#3c8f6a")
    p.person(x, y, s, BLUE, "front", hair="#333", sad=sad)
    if paper:
        p.box(x - 0.36 * s, y - 0.86 * s, 0.72 * s, 0.46 * s, "#f4f0e4")
        for i in range(5):
            yy = y - 0.78 * s + 0.07 * s * i
            p.line((x - 0.3 * s, yy), (x + 0.3 * s, yy), fill="#999", w=3)


def wave(p: Panel, y: float, back: bool, c: str) -> None:
    """The outline of "say": a thin hiss, then a loud vowel that fades; `back` turns it round."""
    for i in range(100):
        t = (99 - i if back else i) / 99
        loud = 12 if t < 0.32 else 58 * math.exp(-3.2 * (t - 0.36))
        loud *= 0.6 + 0.4 * abs(math.sin(i * 1.9))
        p.d.line([60 + 3 * i, y - loud, 60 + 3 * i, y + loud], fill=c, width=2)


def machine(p: Panel, x: float, y: float) -> None:
    p.box(x - 34, y - 46, 68, 46, "#444")
    for k in (-1, 1):
        p.dot(x + 15 * k, y - 26, 11, "#ddd")


def room(rug: str = "#c98a5a") -> Panel:
    p = Panel("#f1dcb4")
    p.box(-5, 420, W + 10, 110, rug)
    return p


def say_yes() -> list:
    out = []
    p = room()
    p.box(-5, 90, 215, 335, "#6f8fae")
    hippo(p, 100, 440, 1.35)
    girl(p, 215, 500, 180)
    father(p, 345, 500, 230, True)
    balloon(p, 180, 45, "SAY, CAN HE STAY?", 20, (215, 300), HERS)
    balloon(p, 345, 215, "NO.", 28, (345, 300), HIS)
    out.append(p)
    p = room()
    father(p, 330, 500, 260, True)
    girl(p, 110, 500, 200, "up", True)
    for x, y, z in ((120, 60, 34), (250, 110, 42), (330, 200, 52)):
        balloon(p, x, y, "NO.", z, (330, 280), HIS)
    out.append(p)
    p = room()
    father(p, 300, 500, 300, False, True)
    for k in (-1, 1):
        p.d.ellipse(
            [300 + k * 17 - 14, 208, 300 + k * 17 + 14, 232], outline="#c00", width=4
        )
    balloon(p, 200, 45, "SAY...", 40, (285, 205), HIS)
    balloon(p, 200, 115, "WHERE ARE MY GLASSES?", 19, (285, 205), HIS)
    girl(p, 90, 500, 170)
    machine(p, 160, 440)
    p.dot(160, 380, 9, RED)
    out.append(p)
    p = Panel("#20242c")
    wave(p, 130, False, "#8db4ff")
    p.d.text((60, 30), "SAY", fill=HIS, font=six.ImageFont.truetype(six.FONT, 40))
    p.box(120, 218, 180, 50, "#8060d0")
    p.d.text(
        (136, 228), "Reverse", fill="#ffffff", font=six.ImageFont.truetype(six.FONT, 30)
    )
    wave(p, 390, True, "#8db4ff")
    p.d.text((290, 290), "YES", fill=HIS, font=six.ImageFont.truetype(six.FONT, 52))
    out.append(p)
    p = room()
    hippo(p, 95, 500, 1.2)
    father(p, 330, 500, 250, False)
    p.dot(330, 300, 9, "#8a2a2a", 12)
    girl(p, 215, 505, 170, "up")
    machine(p, 215, 285)
    balloon(p, 135, 50, "CAN HE STAY?", 24, (190, 365), HERS)
    balloon(p, 260, 155, "YES!", 44, (225, 245), HIS)
    out.append(p)
    p = Panel("#6b7f92")
    p.box(-5, 430, W + 10, 100, "#56704e")
    p.box(230, 40, 185, 210, "#ffe6a0")
    p.person(320, 250, 150, BLUE, "front", hair="#333")
    machine(p, 270, 250)
    balloon(p, 200, 30, "WHO WALKS HIM?", 20, (305, 110), HIS)
    balloon(p, 130, 150, "YES!", 40, (245, 225), HERS)
    hippo(p, 290, 500, 1.15)
    girl(p, 90, 500, 170, "front", True)
    p.line((125, 400), (250, 420), fill="#a33", w=5)
    for i in range(42):
        x, y = i * 97 % 420, 180 + i * 61 % 330
        p.line((x, y), (x - 8, y + 20), fill="#cfe2f0", w=2)
    out.append(p)
    return out


def tub(p: Panel, x: float, y: float, s: float, ice: bool = False) -> None:
    """A wooden tub whose rim is centered on (x, y)."""
    p.poly(
        [
            (x - 100 * s, y),
            (x + 100 * s, y),
            (x + 84 * s, y + 92 * s),
            (x - 84 * s, y + 92 * s),
        ],
        "#a06a3c",
    )
    p.dot(x, y, 100 * s, WATER, 20 * s)
    if ice:
        for i in range(8):
            q = x - 88 * s + 25 * s * i
            p.poly(
                [
                    (q - 7, y + 14 * s),
                    (q + 7, y + 14 * s),
                    (q, y + (40 + 14 * (i % 3)) * s),
                ],
                "#eefaff",
            )


def cabin(night: bool = False) -> Panel:
    p = Panel("#8a6f58" if night else "#d9b58a")
    p.box(-5, 430, W + 10, 100, "#7a5236")
    return p


def old_man(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = True
) -> None:
    """He comes out of the snow: blue, and white on cap and shoulders."""
    p.person(x, y, s, "#5aa0e0", arms, hair="#ffffff", sad=sad)
    for k in range(-2, 3):
        p.dot(x + 0.07 * s * k, y - 0.98 * s, 0.05 * s, "#ffffff")
    for k in (-1, 1):
        p.dot(x + 0.13 * s * k, y - 0.63 * s, 0.05 * s, "#ffffff")


def old_woman(
    p: Panel, x: float, y: float, s: float, arms: str = "down", sad: bool = True
) -> None:
    """She comes from the oven: red, with a bun."""
    p.person(x, y, s, "#e2603a", arms, hair="#bbbbbb", sad=sad)
    p.dot(x, y - 1.05 * s, 0.07 * s, "#bbbbbb")


def doors(p: Panel) -> None:
    """Snow outside on the left, and the burning oven on the right."""
    p.box(-5, 90, 90, 342, "#e6f2fb")
    for i in range(14):
        p.dot(8 + i * 31 % 70, 110 + i * 47 % 300, 5, "#ffffff")
    p.box(345, 200, 80, 232, "#4a4a52")
    p.box(358, 300, 60, 70, "#ffa030")


def bath() -> list:
    out = []
    p = cabin()
    doors(p)
    old_man(p, 105, 470, 220)
    old_woman(p, 320, 470, 220)
    tub(p, 212, 410, 0.85)
    p.line((130, 345), (170, 408), fill="#5aa0e0", w=18)
    p.line((295, 345), (255, 408), fill="#e2603a", w=18)
    out.append(p)
    p = cabin()
    doors(p)
    old_man(p, 95, 440, 220, "up")
    old_woman(p, 330, 440, 220, "up")
    tub(p, 212, 410, 0.9)
    balloon(p, 110, 60, "TOO HOT!", 28, (100, 215), "#ffb0a0")
    balloon(p, 310, 130, "TOO COLD!", 26, (325, 215), "#b8defa")
    out.append(p)
    p = cabin()
    tub(p, 212, 400, 0.9)
    old_man(p, 60, 480, 230)
    old_woman(p, 365, 480, 230)
    p.line((85, 350), (140, 330), fill="#5aa0e0", w=18)
    p.box(125, 300, 50, 40, "#8a94a0")
    for k in range(9):
        p.dot(132 + 18 * (k % 3), 350 + 16 * (k // 3), 6, "#ffffff")
    p.line((340, 350), (290, 330), fill="#e2603a", w=18)
    p.box(250, 300, 50, 40, "#c0392b")
    p.poly([(250, 340), (264, 340), (252, 398), (240, 398)], "#dff2fa")
    for k in (0, 14, 28):
        p.d.arc([254 + k, 262, 266 + k, 296], 90, 270, fill="#ffffff", width=3)
    balloon(p, 90, 60, "HOT!", 34, (62, 240), "#ffb0a0")
    balloon(p, 330, 60, "COLD!", 34, (362, 240), "#b8defa")
    p.person(212, 520, 110, GOLD, "down", hair="#a33")
    out.append(p)
    p = cabin()
    p.person(210, 500, 300, GOLD, "down", hair="#a33")
    p.poly([(20, 420), (75, 330), (130, 420)], "#ffffff")
    p.line((175, 320), (90, 375), fill="#f0c09a", w=20)
    p.line((245, 320), (315, 365), fill="#f0c09a", w=20)
    p.box(300, 325, 80, 85, "#c0392b")
    for k in (0, 24, 48):
        p.d.arc([306 + k, 268, 324 + k, 318], 90, 270, fill="#ffffff", width=4)
    balloon(p, 75, 460, "SNOW", 22, (75, 430))
    balloon(p, 340, 460, "HOT TEA", 20, (340, 420))
    out.append(p)
    p = cabin()
    p.person(210, 470, 330, GOLD, "down", hair="#a33")
    tub(p, 210, 385, 1.5)
    p.line((160, 285), (120, 385), fill="#f0c09a", w=20)
    p.line((260, 285), (300, 385), fill="#f0c09a", w=20)
    balloon(p, 90, 240, "HOT!", 32, (118, 370), "#ffb0a0")
    balloon(p, 330, 240, "COLD!", 32, (302, 370), "#b8defa")
    out.append(p)
    p = cabin(True)
    p.box(270, 40, 130, 130, "#1c2c50")
    p.dot(365, 75, 16, "#fff6d0")
    old_man(p, 150, 480, 230, "down", False)
    old_woman(p, 265, 480, 230, "down", False)
    tub(p, 208, 350, 1.25, True)
    balloon(p, 140, 60, "JUST RIGHT.", 26, (175, 235))
    p.person(390, 520, 150, GOLD, "up", hair="#a33", sad=True)
    balloon(p, 350, 230, "BRRR!", 26, (385, 370), "#b8defa")
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", say_yes), ("b", bath)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
