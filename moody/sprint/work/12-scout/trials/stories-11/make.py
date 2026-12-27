# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the first three stories of `stories-11.md` as six rough pictures each: `python3 make.py <folder>`.

It draws with the shapes of `../stories-6/make.py`, and leaves `first.png` and `second.png` per story.
"""

import importlib.util
import math
import sys
from pathlib import Path

from PIL import ImageOps

spec = importlib.util.spec_from_file_location(
    "six", Path(__file__).parent.parent / "stories-6" / "make.py"
)
six = importlib.util.module_from_spec(spec)
spec.loader.exec_module(six)
Panel, W, H, text = six.Panel, six.W, six.H, six.text
GIRL, OLD, CAST, SHADE = "#f2b632", "#5f7f9f", "#ffffff", "#3b3350"
WALL, SKIN = "#f3dca8", "#f0c09a"


def ward(lit: bool = True) -> Panel:
    p = Panel(WALL if lit else "#cfe4ee")
    p.box(-5, 400, W + 10, 130, "#7d8f8a")
    return p


def bed(p: Panel, x: float, coat: str, hair: str, side: int, sad: bool) -> None:
    """Somebody sitting up in bed; the arm on `side` (-1 left, 1 right) is in plaster, in a sling."""
    p.box(x - 85, 415, 170, 75, "#ffffff")
    p.poly([(x - 34, 330), (x + 34, 330), (x + 44, 420), (x - 44, 420)], coat)
    p.dot(x, 295, 36, SKIN)
    p.d.pieslice([x - 38, 255, x + 38, 330], 180, 360, fill=hair)
    for k in (-1, 1):
        p.dot(x + 13 * k, 297, 4, "#222")
    low = 8 if sad else 0
    p.d.arc(
        [x - 14, 300 + low, x + 14, 320 + low],
        180 if sad else 0,
        360 if sad else 180,
        fill="#222",
        width=3,
    )
    p.line((x - side * 4, 332), (x + side * 38, 385), fill="#8a6a4a", w=4)
    p.poly(
        [
            (x + side * 40, 345),
            (x + side * 62, 372),
            (x - side * 12, 402),
            (x - side * 18, 382),
        ],
        CAST,
    )
    p.line((x + side * 20, 376), (x + side * 26, 392), fill="#e0455a", w=4)


def wing(p: Panel, x: float, y: float, s: float, k: int, up: float) -> None:
    """One hand's shadow: a wing of four fingers toward `k`."""
    for i in range(4):
        a = math.radians(up + 17 * i)
        tip = (x + k * 4 * s * math.cos(a), y - 4 * s * math.sin(a))
        p.line((x, y), tip, fill=SHADE, w=int(1.15 * s))
        r = 0.55 * s
        p.d.ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r], fill=SHADE)


def bird(p: Panel, x: float, y: float, s: float, wings: tuple, up: float = 5) -> None:
    for k in wings:
        wing(p, x, y, s, k, up)
    p.d.ellipse([x - 0.9 * s, y - 1.6 * s, x + 0.9 * s, y + 1.2 * s], fill=SHADE)


def hand(
    p: Panel, x: float, y: float, s: float, k: int, sleeve: str, to: tuple
) -> None:
    """A hand held up before the lamp, its fingers toward `k`, its arm going down to `to`."""
    p.line((x, y), to, fill=sleeve, w=int(1.6 * s))
    for i in range(4):
        a = math.radians(5 + 17 * i)
        p.line(
            (x, y),
            (x + k * 3 * s * math.cos(a), y - 3 * s * math.sin(a)),
            fill="#222",
            w=int(s) + 4,
        )
        p.line(
            (x, y),
            (x + k * 3 * s * math.cos(a), y - 3 * s * math.sin(a)),
            fill=SKIN,
            w=int(s),
        )
    p.dot(x, y, s, SKIN)


def lamp(p: Panel, x: float, y: float) -> None:
    p.line((x, y), (x, y + 60), w=6)
    p.dot(x, y, 18, "#fff6b0")


def two_hands() -> list:
    out = []
    p = ward()
    bird(p, 150, 150, 26, (-1,), 5)
    bed(p, 110, GIRL, "#8a4a20", 1, True)
    hand(p, 40, 300, 11, -1, GIRL, (80, 350))
    bed(p, 320, OLD, "#e8e8e8", -1, True)
    lamp(p, 215, 430)
    out.append(p)
    p = ward()
    p.d.ellipse([90, 330, 140, 372], fill=SHADE)
    wing(p, 115, 350, 14, -1, -50)
    p.line((150, 160), (128, 300), fill="#a08a60", w=4)
    p.poly([(120, 290), (138, 292), (127, 312)], "#a08a60")
    p.person(290, 505, 330, GIRL, "down", hair="#8a4a20", sad=True)
    p.poly([(320, 315), (345, 345), (255, 380), (250, 355)], CAST)
    out.append(p)
    p = ward()
    bird(p, 210, 150, 30, (-1, 1), 8)
    hand(p, 200, 350, 19, -1, GIRL, (60, 520))
    hand(p, 226, 350, 19, 1, OLD, (370, 520))
    out.append(p)
    p = ward()
    bird(p, 230, 110, 24, (-1, 1), 30)
    bed(p, 110, GIRL, "#8a4a20", 1, False)
    bed(p, 320, OLD, "#e8e8e8", -1, False)
    hand(p, 205, 330, 10, -1, GIRL, (140, 350))
    hand(p, 224, 330, 10, 1, OLD, (292, 350))
    lamp(p, 215, 430)
    out.append(p)
    p = ward(False)
    p.person(210, 515, 330, GIRL, "up", hair="#8a4a20")
    p.poly([(330, 455), (400, 430), (408, 455), (338, 480)], CAST)
    p.poly([(330, 485), (400, 462), (408, 487), (338, 508)], CAST)
    p.dot(70, 90, 40, "#fff0a0")
    out.append(p)
    p = ward()
    bird(p, 210, 130, 28, (-1, 1), 20)
    p.line((90, 352), (48, 392), (100, 425), fill=GIRL, w=22)
    p.dot(106, 426, 14, SKIN)
    p.poly([(82, 344), (138, 344), (152, 448), (68, 448)], GIRL)
    for x in (92, 128):
        p.line((x, 448), (x, 505), w=16)
    p.dot(110, 310, 36, SKIN)
    p.d.pieslice([72, 270, 148, 345], 180, 360, fill="#8a4a20")
    for x in (98, 124):
        p.dot(x, 312, 4, "#222")
    p.d.arc([96, 316, 126, 336], 0, 180, fill="#222", width=3)
    bed(p, 320, OLD, "#e8e8e8", -1, False)
    hand(p, 205, 330, 11, -1, GIRL, (140, 370))
    hand(p, 226, 330, 11, 1, OLD, (292, 350))
    lamp(p, 215, 430)
    out.append(p)
    return out


RED, SKY = "#d8304a", "#bfe2f2"
BALLOONS = ("#d8304a", "#f2b632", "#3c8f6a", "#4a78c0", "#b05aa8", "#e8803a", "#6ab8c8")


def balloon(p: Panel, x: float, y: float, r: float, c: str, to: tuple) -> None:
    p.line((x, y + r), to, w=2)
    p.dot(x, y, r, c, r * 1.15)


def bunch(p: Panel, x: float, y: float, r: float, n: int) -> None:
    """`n` balloons whose strings meet in a hand at (x, y)."""
    for i in range(n):
        a = i * 2.4
        q = r * 1.25 * math.sqrt(i)
        balloon(
            p,
            x + q * math.cos(a),
            y - 4.6 * r + 0.75 * q * math.sin(a),
            r,
            BALLOONS[i % 7],
            (x, y),
        )


def seller(p: Panel, x: float, y: float, s: float, sad: bool = False) -> None:
    """The balloon man, his feet at (x, y), with a small hat."""
    p.person(x, y, s, "#2f6f6a", "up", hair="#222", sad=sad)
    u = s / 10
    p.box(x - 1.2 * u, y - 11.4 * u, 2.4 * u, 1.4 * u, "#222")


def woman(p: Panel, x: float, y: float, s: float, arms: str = "down") -> None:
    p.person(x, y, s, RED, arms, hair="#b5501c")


def table(p: Panel, x: float, y: float, s: float, cups: int = 2) -> None:
    p.box(x, y, 90 * s, 10 * s, "#ffffff")
    p.line((x + 45 * s, y + 10 * s), (x + 45 * s, y + 60 * s), w=5)
    for i in range(cups):
        p.box(x + (12 + 44 * i) * s, y - 18 * s, 20 * s, 18 * s, "#f2d27a")


def town(p: Panel, y: float) -> None:
    """The square seen from above the roofs: houses and a tower whose tops stand at `y` and higher."""
    for i, c in enumerate(("#e0a878", "#d8c090", "#c88878")):
        x = 10 + 95 * i
        p.box(x, y + 60, 85, 480, c)
        p.poly([(x - 6, y + 60), (x + 42, y + 10), (x + 91, y + 60)], "#a5523a")
        p.box(x + 28, y + 90, 28, 34, "#ffe9a0")


def balloons() -> list:
    out = []
    p = Panel(SKY)
    bunch(p, 215, 215, 27, 9)
    seller(p, 205, 330, 115, True)
    for x in (0, 90, 290, 370):
        p.poly([(x, 470), (x + 28, 440), (x + 56, 470)], "#a5523a")
        p.box(x + 4, 470, 48, 60, "#e0c090")
    woman(p, 200, 512, 42, "up")
    table(p, 222, 494, 0.5)
    out.append(p)
    p = Panel(SKY)
    town(p, 270)
    p.poly([(320, 530), (330, 240), (365, 150), (400, 240), (410, 530)], "#c8c0b0")
    p.person(366, 240, 70, "#888", "up", hair="#444")
    balloon(p, 340, 110, 25, BALLOONS[6], (352, 172))
    bunch(p, 170, 190, 25, 6)
    seller(p, 162, 290, 100)
    p.line((262, 190), (262, 250), w=5)
    p.poly([(250, 246), (274, 246), (262, 268)], "#222")
    out.append(p)
    p = Panel(SKY)
    p.box(-5, 50, 190, 480, "#e0a878")
    p.box(60, 110, 90, 110, "#ffe9a0")
    p.person(105, 220, 95, "#4a78c0", "up", hair="#222")
    balloon(p, 160, 60, 24, BALLOONS[4], (128, 126))
    p.box(60, 320, 90, 100, "#ffe9a0")
    p.person(105, 420, 90, "#8a8a4a", "up", hair="#ddd")
    balloon(p, 165, 280, 24, BALLOONS[3], (127, 330))
    bunch(p, 300, 230, 27, 3)
    seller(p, 292, 345, 115)
    p.line((370, 250), (370, 310), w=5)
    p.poly([(358, 306), (382, 306), (370, 328)], "#222")
    out.append(p)
    p = Panel(SKY)
    p.box(-5, 440, W + 10, 90, "#d8c8a8")
    bunch(p, 150, 225, 34, 1)
    seller(p, 138, 415, 185)
    p.line((95, 428), (185, 428), fill="#a89878", w=5)
    woman(p, 320, 490, 185, "front")
    table(p, 190, 420, 0.9)
    out.append(p)
    p = Panel(SKY)
    p.box(-5, 440, W + 10, 90, "#d8c8a8")
    seller(p, 130, 490, 190)
    woman(p, 285, 330, 185, "up")
    balloon(p, 320, 60, 36, BALLOONS[0], (328, 138))
    p.line((166, 294), (245, 290), fill="#2f6f6a", w=17)
    p.line((258, 330), (245, 290), fill="#222", w=8)
    table(p, 300, 430, 0.9)
    out.append(p)
    p = Panel("#f2c89a")
    p.box(-5, 440, W + 10, 90, "#c8a888")
    seller(p, 130, 495, 170)
    woman(p, 268, 400, 170, "up")
    balloon(p, 300, 140, 32, BALLOONS[0], (308, 222))
    p.line((165, 318), (232, 222), fill="#2f6f6a", w=14)
    for x, c in ((350, 3), (392, 5), (30, 1)):
        balloon(p, x, 60 + 11 * c, 13, BALLOONS[c], (x, 180))
    out.append(p)
    return out


def sheep(
    p: Panel, x: float, y: float, s: float, black: bool, k: int = 1, sad: bool = False
) -> None:
    """A sheep that looks toward `k`; only black, white, and grays, so that Invert keeps the picture's colors."""
    wool, face = ("#000000", "#000000") if black else ("#ffffff", "#ffffff")
    rim = "#ffffff" if black else "#000000"
    for j in (-24, -10, 12, 26):
        p.line((x + j * s, y - 20 * s), (x + j * s, y), fill="#000000", w=int(6 * s))
    for i in range(9):
        a = i * math.tau / 9
        cx, cy = x + 30 * s * math.cos(a), y - 42 * s + 16 * s * math.sin(a)
        p.d.ellipse(
            [cx - 17 * s, cy - 17 * s, cx + 17 * s, cy + 17 * s],
            fill=wool,
            outline="#000000",
            width=3,
        )
    p.d.ellipse([x - 34 * s, y - 62 * s, x + 34 * s, y - 22 * s], fill=wool)
    hx = x + k * 46 * s
    p.d.ellipse(
        [hx - 15 * s, y - 74 * s, hx + 15 * s, y - 36 * s],
        fill=face,
        outline=rim if black else "#000000",
        width=2,
    )
    for j in (-1, 1):
        r = 3.2 * s
        ex = hx + 6 * j * s
        p.d.ellipse([ex - r, y - 62 * s - r, ex + r, y - 62 * s + r], fill=rim)
    p.d.arc(
        [hx - 6 * s, y - 52 * s, hx + 6 * s, y - 44 * s],
        180 if sad else 0,
        360 if sad else 180,
        fill=rim,
        width=2,
    )


def meadow() -> Panel:
    p = Panel("#ffffff")
    p.d.line([(0, 250), (W, 230)], fill="#000000", width=3)
    for i in range(14):
        x, y = (i * 97) % W, 270 + (i * 61) % 240
        p.d.line([(x, y), (x + 4, y - 10)], fill="#000000", width=2)
    return p


def button(p: Panel, words: str, pressed: bool) -> None:
    p.box(95, 20, 230, 56, "#8060d0" if pressed else "#d8d8e0")
    text(p, 210, 48, words, 30)
    if pressed:
        p.poly(
            [
                (290, 52),
                (290, 96),
                (301, 86),
                (309, 102),
                (317, 98),
                (309, 82),
                (324, 82),
            ],
            "#ffffff",
        )


def flock(p: Panel, spots: tuple, k: int = -1) -> None:
    for x, y, s in spots:
        sheep(p, x, y, s, False, k)


FAR = ((290, 330, 0.8), (375, 350, 0.8), (300, 410, 0.9), (370, 460, 0.95))


def black_sheep() -> list:
    out = []
    p = meadow()
    flock(p, FAR, 1)
    sheep(p, 90, 430, 1.3, True, 1, True)
    out.append(p)
    p = meadow()
    sheep(p, 90, 450, 1.3, True, 1, True)
    flock(p, FAR, 1)
    p.d.ellipse([20, 90, 210, 230], fill="#ffffff", outline="#000000", width=3)
    for x, y, r in ((95, 262, 12), (92, 300, 8)):
        p.d.ellipse(
            [x - r, y - r, x + r, y + r], fill="#ffffff", outline="#000000", width=3
        )
    sheep(p, 105, 205, 1.1, False, 1)
    out.append(p)
    p = meadow()
    flock(p, FAR, 1)
    sheep(p, 90, 430, 1.3, True, 1, True)
    p.im.paste(ImageOps.invert(p.im))
    button(p, "Invert", True)
    out.append(p)
    p = meadow()
    flock(p, ((250, 330, 0.7), (345, 300, 0.7), (380, 470, 0.9), (290, 420, 0.8)), 1)
    for x, y in ((250, 240), (350, 210), (300, 340)):
        text(p, x, y, "?", 34)
    sheep(p, 90, 330, 1.2, True, 1)
    p.im.paste(ImageOps.invert(p.im))
    out.append(p)
    p = meadow()
    p.d.rectangle([20, 130, 130, 260], fill="#ffffff", outline="#000000", width=4)
    p.d.polygon([(5, 130), (75, 70), (145, 130)], fill="#ffffff", outline="#000000")
    p.d.rectangle([55, 180, 95, 260], fill="#000000")
    sheep(p, 130, 350, 1.25, True, -1)
    for i, (x, y) in enumerate(((225, 390), (290, 425), (350, 455), (395, 490))):
        sheep(p, x, y, 0.75 + 0.05 * i, False, -1)
    p.im.paste(ImageOps.invert(p.im))
    out.append(p)
    p = meadow()
    for x, y, s, k in (
        (130, 370, 1, 1),
        (290, 370, 1, -1),
        (105, 440, 1.05, 1),
        (315, 440, 1.05, -1),
        (210, 340, 1, 1),
    ):
        sheep(p, x, y, s, False, k)
    sheep(p, 205, 470, 1.3, True, 1)
    out.append(p)
    return out


if __name__ == "__main__":
    for name, story in (("a", two_hands), ("b", balloons), ("c", black_sheep)):
        folder = Path(sys.argv[1]) / name
        folder.mkdir(parents=True, exist_ok=True)
        pictures = story()
        six.sheet(pictures[:4]).save(folder / "first.png")
        six.sheet(pictures).save(folder / "second.png")
