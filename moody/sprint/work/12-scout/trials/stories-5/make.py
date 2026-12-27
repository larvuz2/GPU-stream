# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw six stories of `stories-5.md`, or their versions, as six rough pictures each: `python3 make.py <folder>`.

Every story gets a folder with `first.png`, its first four pictures, and `second.png`, all six.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 420, 520
INK = "#222"


class Panel:
    """One picture, with the few shapes the stories need."""

    def __init__(self, sky: str) -> None:
        self.im = Image.new("RGB", (W, H), sky)
        self.d = ImageDraw.Draw(self.im)

    def box(self, x: float, y: float, w: float, h: float, fill: str) -> None:
        self.d.rectangle([x, y, x + w, y + h], fill=fill, outline=INK, width=2)

    def poly(self, pts: list, fill: str) -> None:
        self.d.polygon(pts, fill=fill, outline=INK)

    def dot(self, x: float, y: float, r: float, fill: str, ry: float = 0) -> None:
        self.d.ellipse(
            [x - r, y - (ry or r), x + r, y + (ry or r)],
            fill=fill,
            outline=INK,
            width=2,
        )

    def line(self, *pts: tuple, fill: str = INK, w: int = 4) -> None:
        self.d.line(pts, fill=fill, width=w, joint="curve")

    def person(
        self,
        x: float,
        y: float,
        s: float,
        coat: str,
        arms: str = "down",
        hair: str = "#5a3820",
        sad: bool = False,
    ) -> None:
        """A figure whose feet stand at (x, y) and who is `s` tall."""
        u = s / 10
        for k in (-1, 1):
            self.line((x + k * u, y - 3 * u), (x + k * u, y), w=max(2, int(u * 0.8)))
            tip = {"down": (2.6, -4), "up": (2.4, -10.5), "front": (4 * k, -6)}[arms]
            self.line(
                (x + k * 1.4 * u, y - 6 * u),
                (x + k * tip[0] * u, y + tip[1] * u),
                fill=coat,
                w=max(2, int(u)),
            )
        self.poly(
            [
                (x - 1.4 * u, y - 7 * u),
                (x + 1.4 * u, y - 7 * u),
                (x + 2 * u, y - 2.6 * u),
                (x - 2 * u, y - 2.6 * u),
            ],
            coat,
        )
        self.dot(x, y - 8.4 * u, 1.6 * u, "#f0c09a")
        self.d.pieslice(
            [x - 1.7 * u, y - 10.2 * u, x + 1.7 * u, y - 6.8 * u], 180, 360, fill=hair
        )
        for k in (-1, 1):
            self.dot(x + k * 0.6 * u, y - 8.1 * u, 0.2 * u, INK)
        self.d.arc(
            [
                x - 0.7 * u,
                y - 7.9 * u + (0.4 * u if sad else 0),
                x + 0.7 * u,
                y - 7.1 * u + (0.4 * u if sad else 0),
            ],
            180 if sad else 0,
            360 if sad else 180,
            fill=INK,
            width=2,
        )


def sunset(sun: float, gold: float) -> Panel:
    """The beach; `sun` is how much of the sun stands over the sea, `gold` how far down the lighthouse is lit."""
    p = Panel("#e79a63" if sun else "#8d6f93")
    if sun:
        p.d.pieslice(
            [110, 250 - 180 * sun, 290, 430 - 180 * sun],
            0,
            360,
            fill="#ffe27a",
            outline="#fff3b0",
            width=4,
        )
    p.box(-5, 250, W + 10, 120, "#c06a5a" if sun else "#4d4a78")
    p.box(-5, 370, W + 10, 160, "#b08a6a" if sun else "#6f6078")
    p.poly([(350, 372), (358, 90), (392, 90), (400, 372)], "#5d5670")
    p.poly(
        [
            (358 - 8 * gold, 90 + 282 * gold),
            (358, 90),
            (392, 90),
            (392 + 8 * gold, 90 + 282 * gold),
        ],
        "#ffc94d",
    )
    p.box(354, 62, 42, 28, "#ffd970")
    return p


def again() -> list:
    out = [p1 := sunset(0.06, 0.8)]
    p1.person(120, 480, 90, "#c33", "up")
    p1.person(210, 490, 170, "#357")
    out.append(p2 := sunset(0, 0.7))
    p2.person(120, 480, 90, "#c33", "up", sad=True)
    p2.person(210, 490, 170, "#357")
    out.append(p3 := sunset(0.12, 0.6))
    p3.person(210, 340, 90, "#c33", "up")
    p3.person(210, 490, 170, "#357", "up")
    out.append(p4 := sunset(0, 0.45))
    p4.person(210, 340, 90, "#c33", "up", sad=True)
    p4.person(210, 490, 170, "#357")
    p4.person(60, 480, 120, "#2a8", hair="#ccc")
    p4.person(310, 485, 130, "#a72", hair="#222")
    out.append(p5 := sunset(0.22, 0.3))
    for x, y in (
        (110, 500),
        (170, 505),
        (230, 505),
        (290, 500),
        (140, 400),
        (200, 400),
        (260, 400),
        (170, 300),
        (230, 300),
    ):
        p5.person(
            x,
            y,
            110,
            ["#2a8", "#a72", "#357", "#848"][(x // 30) % 4],
            "up",
            hair=["#ccc", "#222", "#a52"][(x // 30) % 3],
        )
    p5.person(200, 205, 80, "#c33", "up")
    out.append(p6 := sunset(0, 0.15))
    p6.person(150, 400, 330, "#2a8", "up", hair="#ccc")
    p6.person(290, 330, 150, "#c33", "down")
    return out


def sea(
    split: bool,
    ship: float,
    ice: float,
    sail: bool,
    rope: bool = False,
    boot: tuple | None = None,
) -> Panel:
    """Ship and ice at the places given; the flag and the smoke always blow left."""
    p = Panel("#bfe3f5")
    top = 200 if split else 330
    p.box(-5, top, W + 10, H, "#3f86b5" if split else "#4a90bd")
    p.poly(
        [
            (ice - 45, top + 6),
            (ice - 20, top - 50),
            (ice + 15, top - 40),
            (ice + 45, top + 6),
        ],
        "#f2fbff",
    )
    if split:
        p.poly(
            [
                (ice - 45, top + 4),
                (ice + 45, top + 4),
                (ice + 110, top + 120),
                (ice + 70, H + 9),
                (ice - 90, H + 9),
                (ice - 120, top + 130),
            ],
            "#8fd0ea",
        )
    else:
        p.poly(
            [
                (ice - 45, top + 6),
                (ice + 45, top + 6),
                (ice + 80, H + 9),
                (ice - 80, H + 9),
            ],
            "#62a8cc",
        )
    p.dot(ice, top - 66, 11, "#222", 20)
    p.dot(ice + 2, top - 60, 6, "#fff", 12)
    p.poly([(ice + 8, top - 78), (ice + 20, top - 74), (ice + 8, top - 71)], "#f90")
    p.poly(
        [
            (ship - 70, top - 30),
            (ship + 80, top - 30),
            (ship + 50, top + 14),
            (ship - 55, top + 14),
        ],
        "#8a5530",
    )
    p.line((ship, top - 30), (ship, top - 170), w=6)
    if sail:
        p.d.chord(
            [ship - 75, top - 160, ship + 45, top - 45],
            90,
            270,
            fill="#fff",
            outline=INK,
            width=2,
        )
    else:
        p.line((ship - 40, top - 150), (ship + 40, top - 150), w=12, fill="#fff")
    p.poly([(ship, top - 170), (ship - 46, top - 160), (ship, top - 150)], "#d33")
    p.person(
        ship + 45, top - 30, 62, "#226", "up" if sail else "down", hair="#113", sad=sail
    )
    for k in range(4):
        p.line(
            (20 + 95 * k, 40 + 22 * (k % 2)),
            (80 + 95 * k, 40 + 22 * (k % 2)),
            fill="#fff",
            w=3,
        )
        p.line(
            (20 + 95 * k, 40 + 22 * (k % 2)),
            (32 + 95 * k, 32 + 22 * (k % 2)),
            fill="#fff",
            w=3,
        )
    if rope:
        p.line((ship + 80, top - 30), (ice - 35, top - 10), fill="#eed9a0", w=4)
    if boot:
        for (x, y), n in zip(boot, range(9)):
            p.poly(
                [
                    (x, y),
                    (x + 14, y),
                    (x + 14, y + 20),
                    (x + 30, y + 20),
                    (x + 30, y + 30),
                    (x, y + 30),
                ],
                "#5a3a1a" if n == len(boot) - 1 else "#456f8a",
            )
    return p


def ice() -> list:
    out = [
        sea(False, 250, 40, True),
        sea(False, 150, 345, True),
        sea(
            True,
            110,
            330,
            True,
            boot=((150, 250), (110, 310), (120, 380), (190, 430), (270, 450)),
        ),
    ]
    out.append(sea(False, 130, 330, False, True))
    out.append(sea(True, 90, 300, False, True))
    p = Panel("#bfe3f5")
    p.box(-5, 180, W + 10, H, "#4a90bd")
    p.poly([(330, 190), (350, 140), (375, 145), (405, 190)], "#f2fbff")
    p.dot(362, 126, 9, "#222", 16)
    last = (335, 180)
    for i, (x, y, k) in enumerate(
        (
            (255, 220, 0.8),
            (165, 270, 0.9),
            (70, 330, 1.0),
            (170, 410, 1.1),
            (310, 480, 1.2),
        )
    ):
        p.line(last, (x + 40 * k, y - 16 * k), fill="#eed9a0", w=4)
        p.poly(
            [
                (x - 40 * k, y - 16 * k),
                (x + 40 * k, y - 16 * k),
                (x + 26 * k, y + 8 * k),
                (x - 28 * k, y + 8 * k),
            ],
            ["#8a5530", "#a33", "#383", "#557", "#a72"][i],
        )
        p.line((x, y - 16 * k), (x, y - 70 * k), w=4)
        p.line((x - 20 * k, y - 60 * k), (x + 20 * k, y - 60 * k), fill="#fff", w=8)
        p.person(x + 20 * k, y - 16 * k, 30 * k, "#226", hair="#113")
        last = (x - 40 * k, y - 16 * k)
    out.append(p)
    return out


def postman(p: Panel, x: float, y: float, s: float, beard: float, holes: bool) -> None:
    p.person(x, y, s, "#2456a8")
    u = s / 10
    p.box(x - 1.9 * u, y - 11 * u, 3.8 * u, 1.4 * u, "#2456a8")
    p.dot(x, y - 7.8 * u, 0.7 * u, "#e05a4a")
    p.box(x + 1.2 * u, y - 5.4 * u, 2.4 * u, 2.4 * u, "#a5682c")
    if beard:
        p.poly(
            [
                (x - 1.4 * u, y - 7.2 * u),
                (x + 1.4 * u, y - 7.2 * u),
                (x, y - (7.2 - beard) * u),
            ],
            "#ddd",
        )
    if holes:
        for k in (-1, 1):
            p.dot(x + k * 1.2 * u, y, 0.8 * u, "#f0c09a", 0.4 * u)


def land(rounds: int, beard: float) -> Panel:
    """The map with both houses side by side and the way of the letter drawn `rounds` times."""
    p = Panel("#9ec9dd")
    p.poly(
        [
            (30, 90),
            (150, 30),
            (300, 50),
            (395, 150),
            (380, 330),
            (300, 440),
            (140, 470),
            (40, 380),
            (60, 240),
        ],
        "#dfe6b8",
    )
    stops = [
        (112, 330),
        (90, 190),
        (180, 90),
        (320, 130),
        (330, 280),
        (250, 390),
        (138, 330),
    ]
    for r in range(rounds):
        p.line(*[(x + 7 * r, y - 6 * r) for x, y in stops], fill="#d22", w=5)
    for x, y in stops[1:-1]:
        p.box(x - 14, y - 12, 28, 24, "#fff")
    for x, n in ((90, "7"), (130, "8")):
        p.box(x, 330, 36, 34, "#f7d08a" if n == "7" else "#a9d6c0")
        p.poly([(x - 3, 330), (x + 18, 308), (x + 39, 330)], "#b04a3a")
        p.d.text((x + 13, 338), n, fill=INK, font_size=20)
    postman(p, 235, 260, 90, beard, rounds > 1)
    return p


def doors(p: Panel) -> None:
    for x, n, c in ((20, "7", "#d98b2b"), (270, "8", "#3a9a7a")):
        p.box(x, 140, 130, 280, c)
        p.dot(x + 110, 290, 6, "#fc3")
        p.d.text((x + 52, 165), n, fill="#fff", font_size=44)
    p.box(-5, 420, W + 10, 110, "#b9ada0")


def letter() -> list:
    p1 = Panel("#f2d9c0")
    p1.box(205, -5, 12, H, "#888")
    p1.poly([(300, 230), (225, 190), (225, 300), (300, 260)], "#e5b52a")
    p1.line((300, 245), (360, 245), fill="#e5b52a", w=12)
    p1.person(365, 480, 260, "#3a9a7a", "front")
    for y in (150, 240, 330):
        p1.line((190, y), (150, y - 15), w=5)
    p1.poly([(20, 60), (80, 40), (95, 100), (35, 120)], "#9bd")
    p1.person(90, 480, 220, "#d98b2b", "up", hair="#a33", sad=True)
    p2 = Panel("#f4e8d4")
    doors(p2)
    p2.person(110, 500, 210, "#d98b2b", hair="#a33", sad=True)
    p2.box(150, 330, 100, 64, "#fff")
    p2.line((150, 330), (200, 366), (250, 330), w=3)
    p2.d.text((190, 362), "8", fill="#d22", font_size=28)
    postman(p2, 330, 500, 190, 0, False)
    p5 = land(4, 4)
    p6 = Panel("#f4e8d4")
    doors(p6)
    p6.person(60, 420, 210, "#d98b2b", "front", hair="#a33")
    p6.person(360, 420, 210, "#3a9a7a", "front")
    postman(p6, 210, 470, 190, 4, False)
    p6.poly([(150, 450), (270, 450), (255, 500), (165, 500)], "#9ab")
    p6.box(118, 330, 44, 28, "#fff")
    p6.box(258, 330, 44, 28, "#fff")
    p6.line((160, 344), (258, 344), fill="#d22", w=5)
    return [p1, p2, land(1, 0), land(3, 2), p5, p6]


def chair(p: Panel, x: float, y: float, s: float, c: str) -> None:
    p.line((x - s / 2, y - s), (x - s / 2, y - 2.1 * s), fill=c, w=8)
    p.line((x - s / 2, y - 1.9 * s), (x - s / 2 + 6, y - 1.9 * s), fill=c, w=12)
    for k in (-1, 1):
        p.line((x + k * s / 2, y), (x + k * s / 2, y - s), fill=c, w=8)
    p.line((x - s / 2 - 4, y - s), (x + s / 2 + 4, y - s), fill=c, w=11)


def square(far: float, eating: bool = True) -> Panel:
    """The flooded square; the house at the far side is `far` large, and somebody in its window eats standing up."""
    p = Panel("#d9eefa")
    for x, c, h in ((-10, "#e8c9a0", 190), (90, "#e6b0a0", 160), (180, "#c9d8a8", 200)):
        p.box(x, 300 - h, 100, h, c)
        p.box(x + 34, 330 - h, 32, 40, "#7aa")
    w = 110 * far
    p.box(410 - w, 300 - 1.7 * w, w, 1.7 * w, "#f3dc7a")
    a, b, q = 410 - 0.85 * w, 300 - 1.3 * w, 0.7 * w
    p.box(a, b, q, 1.05 * w, "#fff6d8")
    if eating:
        p.person(a + 0.3 * q, b + 1.05 * w, 0.75 * w, "#7b4fa0", "front", hair="#222")
    p.line((a + 0.5 * q, b + 0.75 * w), (a + q, b + 0.75 * w), w=4)
    p.dot(a + 0.72 * q, b + 0.7 * w, 0.08 * w, "#fff", 0.05 * w)
    p.box(-5, 300, W + 10, H, "#7fb9d6")
    return p


def chairs() -> list:
    p1 = square(0.8)
    chair(p1, 110, 470, 70, "#c33")
    p1.person(110, 400, 180, "#e0a020", "front", hair="#532")
    chair(p1, 190, 340, 50, "#26a")
    p2 = square(0.85)
    chair(p2, 90, 480, 60, "#c33")
    chair(p2, 200, 460, 60, "#26a")
    p2.person(200, 400, 170, "#e0a020", "front", hair="#532")
    p2.box(300, 380, 50, 26, "#b98246")
    p3 = square(1.0)
    chair(p3, 230, 480, 60, "#26a")
    p3.person(230, 420, 160, "#e0a020", "front", hair="#532")
    chair(p3, 100, 480, 60, "#c33")
    p3.dot(100, 402, 30, "#fff", 20)
    p3.line((122, 395), (128, 355), fill="#fff", w=12)
    p3.poly([(126, 348), (150, 354), (128, 362)], "#f80")
    p3.dot(172, 350, 10, "#c98a3a")
    p3.box(330, 370, 40, 40, "#d9c")
    p4 = square(1.1)
    p4.poly([(10, 420), (170, 420), (145, 465), (35, 465)], "#8a5530")
    p4.person(80, 425, 120, "#484", "up", hair="#222")
    chair(p4, 260, 490, 60, "#c33")
    p4.person(260, 430, 150, "#e0a020", "front", hair="#532")
    chair(p4, 340, 420, 45, "#26a")
    p5 = square(2.3, eating=False)
    p5.box(-5, 300, W + 10, H, "#7fb9d6")
    p5.person(330, 420, 200, "#7b4fa0", "up", hair="#222")
    p5.person(110, 450, 190, "#e0a020", "front", hair="#532")
    chair(p5, 60, 440, 55, "#c33")
    chair(p5, 190, 440, 55, "#26a")
    p6 = Panel("#fff6d8")
    p6.box(150, 40, 120, 130, "#d9eefa")
    p6.box(158, 75, 104, 95, "#e6b0a0")
    p6.person(195, 165, 78, "#a44", "front", hair="#999")
    p6.line((215, 135), (255, 135), w=4)
    p6.box(-5, 430, W + 10, 100, "#7fb9d6")
    chair(p6, 80, 470, 75, "#c33")
    p6.im.paste(
        p6.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).crop((330, 0, W, H)), (330, 0)
    )
    chair(p6, 340, 470, 75, "#26a")
    p6.person(85, 430, 180, "#e0a020", "front", hair="#532")
    p6.person(335, 430, 180, "#7b4fa0", "front", hair="#222")
    p6.box(140, 340, 140, 14, "#8a5530")
    p6.line((210, 354), (210, 470), w=8)
    p6.dot(180, 334, 20, "#fff", 8)
    p6.dot(240, 334, 20, "#fff", 8)
    return [p1, p2, p3, p4, p5, p6]


def letter_again() -> list:
    """Story 3 with its second ending: the postman moves into number 7, beside the trumpet."""
    first = letter()[:4]
    p5 = Panel("#f4e8d4")
    doors(p5)
    p5.person(330, 490, 210, "#3a9a7a", "front")
    p5.person(260, 490, 200, "#d98b2b", hair="#a33")
    p5.box(155, 390, 60, 70, "#a5682c")
    postman(p5, 90, 490, 190, 4, True)
    p5.poly([(110, 330), (150, 330), (150, 345), (110, 345)], "#fc3")
    p6 = Panel("#f2d9c0")
    p6.box(205, -5, 12, H, "#888")
    p6.poly([(300, 230), (225, 190), (225, 300), (300, 260)], "#e5b52a")
    p6.line((300, 245), (345, 245), fill="#e5b52a", w=12)
    p6.person(345, 480, 230, "#3a9a7a", "front")
    p6.person(395, 490, 200, "#d98b2b", "up", hair="#a33")
    for y in (150, 240, 330):
        p6.line((190, y), (150, y - 15), w=5)
    p6.poly([(20, 60), (80, 40), (95, 100), (35, 120)], "#9bd")
    postman(p6, 80, 470, 200, 4, False)
    p6.poly([(30, 440), (130, 440), (118, 490), (42, 490)], "#9ab")
    p6.box(110, 340, 70, 46, "#fff")
    p6.line((110, 340), (145, 366), (180, 340), w=3)
    p6.d.text((139, 360), "8", fill="#d22", font_size=22)
    return [*first, p5, p6]


def coated(p: Panel, x: float, y: float, s: float, shut: bool) -> None:
    """The sculptor; open, his coat flies up over his eyes, for its middle button is missing."""
    p.person(x, y, s, "#e8dcc0" if not shut else "#b5432e", "front", hair="#444")
    u = s / 10
    if shut:
        p.dot(x, y - 5 * u, 0.7 * u, "#fff")
        return
    p.poly(
        [
            (x - 1.6 * u, y - 7 * u),
            (x - 0.5 * u, y - 7 * u),
            (x - 1.2 * u, y - 2 * u),
            (x - 2.4 * u, y - 2.4 * u),
        ],
        "#b5432e",
    )
    p.poly(
        [
            (x + 0.6 * u, y - 7 * u),
            (x + 1.6 * u, y - 6.4 * u),
            (x - 0.2 * u, y - 8.1 * u),
            (x - 3.4 * u, y - 9.4 * u),
            (x - 3 * u, y - 7.8 * u),
        ],
        "#b5432e",
    )
    p.line((x - 1.1 * u, y - 5 * u), (x - 0.8 * u, y - 4.4 * u), fill="#fff", w=3)


def yard(chips: int) -> Panel:
    p = Panel("#cfe6f2")
    p.box(-5, 430, W + 10, 100, "#b7c48a")
    for k in range(3):
        p.line(
            (250 + 40 * k, 40 + 26 * k), (330 + 40 * k, 34 + 26 * k), fill="#fff", w=4
        )
    for k in range(chips):
        p.poly(
            [
                (10 + k * 37 % 390, 450 + k * 23 % 60),
                (34 + k * 37 % 390, 446 + k * 23 % 60),
                (26 + k * 37 % 390, 464 + k * 23 % 60),
            ],
            "#f4f4f4",
        )
    return p


def giant(p: Panel, button: bool) -> None:
    stone = "#f4f4f4"
    p.box(180, 200, 190, 240, stone)
    p.box(215, 60, 120, 140, stone)
    for x in (245, 305):
        p.dot(x, 115, 8, "#999")
    p.line((250, 172), (300, 172), fill="#999")
    if button:
        p.poly([(275, 120), (262, 150), (290, 150)], "#ddd")
        p.line((275, 200), (275, 440), fill="#999")
        p.dot(275, 300, 24, "#ddd")


def sculptor() -> list:
    p1 = yard(4)
    giant(p1, False)
    p1.poly([(160, 200), (140, 250), (185, 240)], "#f4f4f4")
    coated(p1, 90, 460, 190, False)
    p2 = yard(12)
    p2.dot(290, 340, 80, "#f4f4f4", 45)
    p2.poly([(340, 320), (360, 220), (400, 235), (375, 340)], "#f4f4f4")
    for x in (230, 270, 340):
        p2.box(x, 370, 16, 70, "#f4f4f4")
    p2.poly([(180, 440), (196, 440), (200, 480), (184, 480)], "#f4f4f4")
    coated(p2, 90, 460, 190, False)
    p3 = yard(22)
    p3.box(230, 380, 110, 60, "#8a5530")
    p3.dot(285, 350, 38, "#f4f4f4", 22)
    p3.dot(325, 325, 17, "#f4f4f4")
    for x in (258, 300):
        p3.box(x, 362, 8, 20, "#f4f4f4")
    p3.line((200, 420), (212, 440), fill="#f4f4f4", w=9)
    coated(p3, 110, 460, 190, False)
    p4 = yard(30)
    p4.box(230, 380, 110, 60, "#8a5530")
    p4.dot(285, 370, 13, "#f4f4f4", 9)
    coated(p4, 130, 460, 210, False)
    p5 = Panel("#cfe6f2")
    p5.poly([(0, 60), (200, 60), (200, H), (0, H)], "#b5432e")
    p5.poly([(215, 60), (W, 60), (W, H), (215, H)], "#c04c36")
    p5.dot(208, 290, 62, "#f4f4f4")
    for x, y in ((190, 272), (226, 272), (190, 308), (226, 308)):
        p5.dot(x, y, 8, "#555")
    p5.line((190, 272), (226, 308), fill="#224", w=5)
    p5.line((226, 308), (350, 200), fill="#224", w=3)
    p5.poly([(300, 230), (360, 180), (430, 200), (430, 290), (340, 270)], "#f0c09a")
    p6 = yard(30)
    giant(p6, True)
    coated(p6, 90, 460, 190, True)
    return [p1, p2, p3, p4, p5, p6]


def sheet(panels: list) -> Image.Image:
    im = Image.new("RGB", (3 * (W + 12), (len(panels) + 2) // 3 * (H + 12)), "white")
    for i, p in enumerate(panels):
        im.paste(p.im, (i % 3 * (W + 12) + 6, i // 3 * (H + 12) + 6))
    return im


if __name__ == "__main__":
    for n, story in enumerate((again, ice, letter, chairs, letter_again, sculptor), 1):
        folder = Path(sys.argv[1]) / f"s{n}"
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        sheet(pictures[:4]).save(folder / "first.png")
        sheet(pictures).save(folder / "second.png")
