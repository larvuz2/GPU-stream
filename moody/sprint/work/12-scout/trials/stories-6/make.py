# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw stories 1 and 4 of `stories-6.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the `Panel` and the `sheet` of `../stories-5/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "five", Path(__file__).parent.parent / "stories-5" / "make.py"
)
five = importlib.util.module_from_spec(spec)
spec.loader.exec_module(five)
Panel, sheet, W, H = five.Panel, five.sheet, five.W, five.H
GRAIN, FLOUR = "#e0ac3c", "#fbfaf4"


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


if __name__ == "__main__":
    for name, story in (("a", mill), ("b", wind)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        sheet(pictures[:4]).save(folder / "first.png")
        sheet(pictures).save(folder / "second.png")
