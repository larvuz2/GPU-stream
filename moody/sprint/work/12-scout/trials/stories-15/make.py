# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the second try of four stories of `stories-13.md`, six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-14/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "old", Path(__file__).parent.parent / "stories-14" / "make.py"
)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
Panel, W, H, text, words = old.Panel, old.W, old.H, old.text, old.words
RED, BLUE, GOLD, GRASS = old.RED, old.BLUE, old.GOLD, old.GRASS
MOSS = "#5f7f4f"


def sweeper(
    p: Panel, x: float, y: float, s: float, arms: str = "front", sad: bool = False
) -> None:
    """The old man with the broom, who is there from the first picture on."""
    p.person(x, y, s, MOSS, arms, hair="#bbb", sad=sad)
    p.dot(x, y - 0.75 * s, 0.09 * s, "#bbb", 0.05 * s)
    p.line((x + 0.4 * s, y - 0.75 * s), (x + 0.4 * s, y - 0.1 * s), fill="#8a5530", w=5)
    p.poly([(x + 0.4 * s, y - 0.14 * s), (x + 0.3 * s, y), (x + 0.5 * s, y)], "#e0b040")


def whisper() -> list:
    out = old.whisper()[:4]
    for p, x in ((out[0], 290), (out[1], 300), (out[3], 100)):
        sweeper(p, x, 370, 85)
    p = old.hall(True)
    p.box(-5, -5, 60, 540, "#5d5876")
    old.aunt(p, 100, 505, 280, "front")
    words(p, 225, 215, "...hello?", 40, "#ffffff")
    old.boy(p, 330, 440, 110, "down")
    old.girl(p, 380, 440, 110, "down")
    out.append(p)
    p = old.hall(True)
    p.dot(210, 105, 92, "#fffaf0")
    for i in range(13):
        a = math.pi * (1 + (i + 0.5) / 13)
        p.dot(210 + 81 * math.cos(a), 105 + 81 * math.sin(a), 6, RED)
    p.dot(131, 105, 13, "#3a3a4a")
    p.dot(289, 105, 13, MOSS)
    p.dot(202, 105, 9, BLUE)
    p.dot(219, 105, 9, GOLD)
    old.aunt(p, 60, 505, 240, "up", sad=False)
    sweeper(p, 335, 505, 240, "front")
    words(p, 300, 235, "Hello, Rosa.", 30, "#ffffff")
    old.boy(p, 180, 420, 100, "front")
    old.girl(p, 235, 420, 100, "down")
    text(p, 208, 290, "?", 50)
    out.append(p)
    return out


def nemo() -> list:
    out = old.nemo()[:4]
    out[2].d.rectangle([150, 445, 300, 519], fill=old.SEA)
    p = Panel("#cfd6de")
    p.dot(230, 230, 175, "#8a94a0")
    p.dot(230, 230, 155, "#0f2740")
    p.dot(230, 260, 6, "#ffe08a")
    p.line((330, 90), (240, 250), w=4)
    p.person(95, 520, 300, "#e07a30", "front", hair="#222")
    p.box(290, 420, 100, 60, "#c0c8d0")
    words(p, 340, 450, "SOUP", 28, "#222")
    p.line((340, 420), (340, 390), w=5)
    out.append(p)
    p = Panel("#111830")
    for i, clock in enumerate(("19:00", "20:30", "22:00")):
        y = 173 * i
        p.box(-5, y, W + 10, 173, "#111830")
        p.box(-5, y + 140, W + 10, 33, "#8a5530")
        words(p, 60, y + 30, clock, 32, "#ffffff")
        old.station(p, 280, y + 28, 0.8)
        old.sailor(p, 130, y + 150, 105, "up")
        p.box(200, y + 100, 170, 8, "#e8d3b0")
        p.line((285, y + 108), (285, y + 145), w=6)
        for x in (235, 335):
            if i == 0:
                old.bowl(p, x, y + 92, 0.9)
            else:
                p.dot(x, y + 94, 30, "#ffffff", 7)
            if i == 1:
                p.dot(x, y + 85, 20, "#8fb8c8", 8)
                p.poly(
                    [(x + 17, y + 85), (x + 30, y + 76), (x + 30, y + 94)], "#8fb8c8"
                )
            if i == 2:
                p.poly(
                    [(x - 18, y + 90), (x + 18, y + 90), (x + 18, y + 66)], "#f0a0b8"
                )
                p.dot(x + 14, y + 62, 6, RED)
    out.append(p)
    return out


def corner() -> list:
    out = []
    first = old.fields()
    out.append(first[0])
    out.append(first[1])
    p = Panel("#d8dce4")
    old.board(p)
    old.fence(p, 45, 50, 330, 330, RED)
    p.line((45, 50), (45, 380), (375, 380), fill=BLUE, w=8)
    words(p, 210, 215, "2500", 92, "#222")
    p.box(130, 420, 160, 50, "#8060d0")
    words(p, 210, 445, "Area", 28, "#ffffff")
    out.append(p)
    p = Panel(GRASS)
    old.fence(p, 35, 90, 350, 350, RED)
    p.line((35, 90), (35, 440), (385, 440), fill=BLUE, w=8)
    old.boy(p, 75, 210, 105, "down", True)
    old.girl(p, 345, 425, 105, "down", True)
    old.goat(p, 190, 260, 1.2, 1)
    old.goat(p, 265, 260, 1.2, -1)
    out.append(p)
    p = Panel(GRASS)
    p.d.polygon(
        [
            (70, 90),
            (350, 90),
            (400, 60),
            (385, 130),
            (385, 400),
            (350, 440),
            (70, 440),
            (20, 470),
            (35, 400),
            (35, 130),
        ],
        fill="#a9d884",
        outline=RED,
        width=7,
    )
    old.goat(p, 335, 145, 1.5, 1)
    old.goat(p, 85, 430, 1.5, -1)
    for x, y in ((395, 40), (10, 495)):
        text(p, x, y, "!", 40)
    old.boy(p, 200, 230, 105, "up")
    old.girl(p, 230, 370, 105, "up")
    out.append(p)
    p = Panel(GRASS)
    p.d.ellipse([20, 70, 400, 450], fill="#a9d884", outline=RED, width=8)
    p.d.arc([20, 70, 400, 450], 90, 270, fill=BLUE, width=8)
    words(p, 210, 210, "3183", 92, "#222")
    old.boy(p, 110, 350, 110, "front")
    old.girl(p, 160, 350, 110, "front")
    old.goat(p, 280, 350, 1.5, -1)
    old.goat(p, 200, 425, 1.2, 1)
    out.append(p)
    return out


def yawn() -> list:
    out = old.yawn()
    for p, places in (
        (out[1], ((150, 80, 52, "yaaawn"),)),
        (out[2], ((235, 160, 46, "yaaawn"),)),
        (out[3], ((290, 160, 46, "yaaawn"),)),
        (out[4], ((170, 215, 44, "yaaawn"),)),
    ):
        for x, y, size, say in places:
            text(p, x, y, say, size)
    for p, x, y, s, c in (
        (out[1], 290, 306, 1.0, GOLD),
        (out[2], 235, 314, 0.65, "#7a4fa0"),
        (out[3], 300, 314, 0.65, "#7a4fa0"),
        (out[4], 150, 390, 0.6, GOLD),
    ):
        p.line(
            (x + 90 * s, y + 110 * s), (x + 34 * s, y + 6 * s), fill=c, w=int(24 * s)
        )
        p.dot(x + 22 * s, y + 2 * s, 20 * s, "#f0c09a", 15 * s)
    return out


if __name__ == "__main__":
    for name, story in (("a", whisper), ("b", nemo), ("c", corner), ("d", yawn)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        old.six.sheet(pictures[:4]).save(folder / "first.png")
        old.six.sheet(pictures).save(folder / "second.png")
