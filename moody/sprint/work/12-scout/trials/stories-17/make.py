# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the third story of `stories-16.md` as six rough pictures: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py` and the balloons of `../stories-16/make.py`, and leaves
`first.png` and `second.png`.
"""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "last", Path(__file__).parent.parent / "stories-16" / "make.py"
)
last = importlib.util.module_from_spec(spec)
spec.loader.exec_module(last)
Panel, W, H, text, balloon = last.Panel, last.W, last.H, last.text, last.balloon
SKIN, COAT, GRAY = "#f0c09a", "#3c8f6a", "#8a8f98"


def face(p: Panel, x: float, y: float, r: float, marks: bool, mood: str) -> None:
    """His face with mole and freckles (`marks`), or the same one with nothing but eyes."""
    p.dot(x, y, r, SKIN, 1.2 * r)
    for k in (-1, 1):
        p.dot(x + 0.38 * k * r, y - 0.2 * r, 0.17 * r, "#ffffff")
        p.dot(x + 0.38 * k * r, y - 0.2 * r, 0.07 * r, "#111")
    if mood == "none":
        return
    for k in (-1, 1):
        p.line(
            (x + 0.18 * k * r, y - 0.52 * r),
            (x + 0.6 * k * r, y - 0.48 * r),
            fill="#4a2e1c",
            w=max(3, int(0.12 * r)),
        )
    box = [x - 0.4 * r, y + 0.4 * r, x + 0.4 * r, y + 0.85 * r]
    turn = (180, 360) if mood == "sad" else (0, 180)
    p.d.arc(box, *turn, fill="#9a3a34", width=max(3, int(0.07 * r)))
    p.d.arc(
        [x - 0.15 * r, y - 0.1 * r, x + 0.15 * r, y + 0.25 * r],
        0,
        180,
        fill="#a8704c",
        width=max(2, int(0.06 * r)),
    )
    if marks:
        p.dot(x + 0.3 * r, y + 0.18 * r, 0.12 * r, "#7a4426")
        for a, b in ((0.5, 0.2), (0.62, 0.1), (0.7, 0.28), (0.52, 0.38)):
            for k in (-1, 1):
                p.dot(x + k * (a + 0.06) * r, y + b * r, 0.045 * r, "#7a4426")


def body(p: Panel, x: float, y: float, s: float, c: str) -> None:
    """Shoulders to feet of somebody `s` tall whose feet stand at (x, y)."""
    for k in (-1, 1):
        p.line((x + 0.09 * k * s, y - 0.3 * s), (x + 0.09 * k * s, y), w=int(0.08 * s))
    p.poly(
        [
            (x - 0.14 * s, y - 0.64 * s),
            (x + 0.14 * s, y - 0.64 * s),
            (x + 0.21 * s, y - 0.24 * s),
            (x - 0.21 * s, y - 0.24 * s),
        ],
        c,
    )


def man(p: Panel, x: float, y: float, s: float, mood: str) -> None:
    body(p, x, y, s, COAT)
    face(p, x, y - 0.8 * s, 0.155 * s, True, mood)


def hat(p: Panel, x: float, y: float, r: float) -> None:
    p.box(x - 0.7 * r, y - 1.75 * r, 1.4 * r, 0.9 * r, "#d8304a")
    p.box(x - 1.25 * r, y - 0.95 * r, 2.5 * r, 0.2 * r, "#d8304a")


def dummy(p: Panel, x: float, y: float, s: float) -> None:
    """The shop-window dummy: a pole and a foot for legs, and a face with eyes only."""
    p.line((x, y - 0.25 * s), (x, y), fill=GRAY, w=int(0.05 * s))
    p.box(x - 0.14 * s, y - 0.03 * s, 0.28 * s, 0.04 * s, GRAY)
    p.poly(
        [
            (x - 0.14 * s, y - 0.64 * s),
            (x + 0.14 * s, y - 0.64 * s),
            (x + 0.17 * s, y - 0.24 * s),
            (x - 0.17 * s, y - 0.24 * s),
        ],
        "#e8dcc8",
    )
    face(p, x, y - 0.8 * s, 0.155 * s, False, "none")
    hat(p, x, y - 0.8 * s, 0.155 * s)


def officer(p: Panel, x: float, y: float, s: float, mood: str) -> None:
    body(p, x, y, s, "#2c3e63")
    face(p, x, y - 0.8 * s, 0.155 * s, False, mood)
    p.box(x - 0.17 * s, y - 1.03 * s, 0.34 * s, 0.08 * s, "#2c3e63")


def passport(p: Panel, x: float, y: float, s: float) -> None:
    p.box(x, y, 90 * s, 110 * s, "#fffaf0")
    face(p, x + 45 * s, y + 55 * s, 32 * s, False, "none")


def screen(p: Panel) -> None:
    p.box(40, 40, 340, 350, "#20242c")
    p.box(58, 58, 304, 314, "#cfd8e2")
    p.box(180, 390, 60, 40, GRAY)
    p.box(-5, 430, W + 10, 100, "#a8794c")


def brush(p: Panel, x: float, y: float, r: float) -> None:
    p.d.ellipse([x - r, y - r, x + r, y + r], outline="#8a2be2", width=6)


def gate(p: Panel) -> None:
    p.box(-5, 430, W + 10, 100, "#c8ccd4")
    p.box(110, 20, 200, 44, "#2c3e63")
    p.d.text(
        (150, 28),
        "BORDER",
        fill="#ffffff",
        font=last.six.ImageFont.truetype(last.six.FONT, 28),
    )


def egg() -> list:
    out = []
    p = Panel("#e6dcc8")
    p.box(-5, 440, W + 10, 90, "#a8794c")
    p.box(70, 20, 280, 44, "#ffffff")
    text(p, 210, 42, "PASSPORT PHOTOS", 24)
    dummy(p, 70, 470, 300)
    man(p, 220, 480, 340, "smile")
    p.box(335, 250, 70, 50, "#333")
    p.dot(335, 275, 18, "#9ad")
    p.line((370, 300), (345, 480), w=5)
    p.line((370, 300), (400, 480), w=5)
    out.append(p)
    p = Panel("#d8c8e8")
    screen(p)
    face(p, 210, 215, 115, True, "smile")
    p.dot(244, 236, 15, SKIN)
    p.d.ellipse([228, 220, 260, 252], fill=SKIN)
    brush(p, 244, 236, 24)
    balloon(p, 330, 140, "POP", 26, (262, 222))
    p.box(120, 445, 180, 40, "#8060d0")
    p.d.text(
        (132, 452),
        "Spot Healing",
        fill="#ffffff",
        font=last.six.ImageFont.truetype(last.six.FONT, 22),
    )
    out.append(p)
    p = Panel("#d8c8e8")
    screen(p)
    face(p, 250, 215, 95, False, "none")
    brush(p, 250, 280, 40)
    man(p, 95, 520, 270, "smile")
    balloon(p, 120, 75, "PERFECT!", 30, (95, 255))
    out.append(p)
    p = Panel("#e4ecf2")
    gate(p)
    officer(p, 105, 490, 330, "sad")
    man(p, 330, 490, 330, "sad")
    passport(p, 172, 215, 0.95)
    balloon(p, 160, 105, "THAT IS NOT YOU.", 26, (115, 190))
    out.append(p)
    p = Panel("#e4ecf2")
    gate(p)
    officer(p, 80, 490, 310, "smile")
    passport(p, 130, 300, 0.7)
    dummy(p, 255, 490, 310)
    p.box(290, 420, 50, 60, "#b5713a")
    man(p, 380, 510, 230, "sad")
    balloon(p, 150, 105, "HAVE A NICE FLIGHT!", 22, (90, 200))
    out.append(p)
    p = Panel("#8fcbee")
    p.d.ellipse([-120, 60, 400, 230], fill="#ffffff", outline="#222", width=3)
    p.poly([(150, 200), (290, 200), (200, 290)], "#c8ccd4")
    for x in (60, 330):
        p.dot(x, 135, 22, "#bfe3f5", 28)
    p.dot(200, 145, 62, "#bfe3f5", 66)
    face(p, 200, 155, 40, False, "none")
    hat(p, 200, 150, 34)
    p.box(-5, 440, W + 10, 90, "#86b46a")
    man(p, 110, 510, 230, "sad")
    p.box(200, 340, 150, 160, "#fffaf0")
    face(p, 275, 420, 56, True, "none")
    for x, y in ((244, 430), (252, 442), (262, 432), (300, 432), (308, 444)):
        p.dot(x, y, 4, "#7a4426")
    p.line((150, 390), (310, 444), fill=COAT, w=12)
    p.line((310, 444), (335, 415), fill="#d8304a", w=7)
    out.append(p)
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    pictures = egg()
    last.six.sheet(pictures[:4]).save(folder / "first.png")
    last.six.sheet(pictures).save(folder / "second.png")
