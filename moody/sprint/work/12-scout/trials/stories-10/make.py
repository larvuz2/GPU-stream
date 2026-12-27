# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the little man in the plan, 4 of `stories-9.md`, as six rough pictures: `python3 make.py <folder>`."""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "six", Path(__file__).parent.parent / "stories-6" / "make.py"
)
six = importlib.util.module_from_spec(spec)
spec.loader.exec_module(six)
Panel, W, text = six.Panel, six.W, six.text
PAPER, CHALK, LIT = "#1f4e86", "#f2f6ff", "#ffe27a"


def man(
    p: Panel,
    x: float,
    y: float,
    s: float,
    look: int = 1,
    arm: str = "down",
    mood: str = "flat",
) -> None:
    """The little man from the side, `s` tall, looking toward `look`, drawn in lines like the plan he stands in."""
    u, w = s / 10, max(2, int(s / 45))

    def at(a: float, b: float) -> tuple:
        return x + look * a * u, y - b * u

    p.line(at(0.4, 3.6), at(0.4, 0), at(1.1, 0), fill=CHALK, w=w)
    p.line(at(-0.4, 3.6), at(-0.4, 0), at(0.3, 0), fill=CHALK, w=w)
    p.line(
        at(-0.6, 6.9),
        at(0.6, 6.9),
        at(1, 3.6),
        at(-1, 3.6),
        at(-0.6, 6.9),
        fill=CHALK,
        w=w,
    )
    p.d.ellipse([x - u, y - 9 * u, x + u, y - 7 * u], outline=CHALK, width=w)
    p.line(at(0.95, 8.2), at(1.5, 7.9), at(0.95, 7.7), fill=CHALK, w=w)
    p.line(at(-1.2, 8.9), at(1.3, 8.9), fill=CHALK, w=w)
    p.line(at(-0.7, 8.9), at(-0.6, 9.9), at(0.6, 9.9), at(0.7, 8.9), fill=CHALK, w=w)
    r = 0.14 * u
    ex, ey = at(0.45, 8.3)
    p.d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=CHALK)
    mouth = {
        "flat": [(0.4, 7.5), (0.8, 7.5)],
        "sad": [(0.35, 7.35), (0.6, 7.55), (0.85, 7.4)],
        "smile": [(0.35, 7.65), (0.6, 7.4), (0.85, 7.6)],
    }[mood]
    p.line(*[at(*m) for m in mouth], fill=CHALK, w=w)
    tip = {"down": (0.3, 4.1), "tap": (3, 6.6), "wave": (1.8, 9.4)}[arm]
    p.line(at(0, 6.5), at(*tip), fill=CHALK, w=w + 1)


def plan(lit: bool = False) -> Panel:
    p = Panel(PAPER)
    for k in range(0, 530, 35):
        p.d.line([(0, k), (W, k)], fill="#2b5c96")
        p.d.line([(k, 0), (k, 530)], fill="#2b5c96")
    p.line((0, 450), (W, 450), fill=CHALK, w=3)
    p.line((30, 450), (30, 170), (150, 70), (270, 170), (270, 450), fill=CHALK, w=4)
    p.d.rectangle(
        [60, 215, 130, 285], outline=CHALK, width=3, fill=LIT if lit else None
    )
    p.d.rectangle([165, 260, 240, 450], outline=CHALK, width=4)
    return p


def size(p: Panel) -> None:
    """The line with two arrows that says how tall the door is."""
    p.line((292, 262), (292, 448), fill=CHALK, w=2)
    p.poly([(286, 274), (298, 274), (292, 260)], CHALK)
    p.poly([(286, 436), (298, 436), (292, 450)], CHALK)


def row(
    s: float, arm: str, mood: str, gap: float, turned: int | None = None, x0: float = 40
) -> Panel:
    p = Panel(PAPER)
    for k in range(0, 530, 35):
        p.d.line([(0, k), (W, k)], fill="#2b5c96")
        p.d.line([(k, 0), (k, 530)], fill="#2b5c96")
    p.line((0, 400), (W, 400), fill=CHALK, w=3)
    for i in range(6):
        man(p, x0 + gap * i, 400, s, -1 if i == turned else 1, arm, mood)
    return p


def pointer(p: Panel, x: float, y: float) -> None:
    p.poly(
        [
            (x, y),
            (x, y + 34),
            (x + 9, y + 26),
            (x + 16, y + 42),
            (x + 23, y + 38),
            (x + 16, y + 24),
            (x + 26, y + 23),
        ],
        "#ffffff",
    )


def story() -> list:
    p1 = plan()
    size(p1)
    man(p1, 345, 450, 170, 1, "down", "sad")
    p2 = row(150, "down", "smile", 68)
    for i in range(6):
        p2.box(300 + 18 * (i % 3), 60 + 18 * (i // 3), 13, 13, CHALK)
    pointer(p2, 352, 92)
    p3 = row(150, "tap", "sad", 68)
    p4 = Panel(PAPER)
    p4.line((0, 470), (W, 470), fill=CHALK, w=3)
    man(p4, 115, 470, 330, 1, "down", "flat")
    man(p4, 305, 470, 330, -1, "down", "flat")
    for y in range(20, 470, 34):
        p4.line((210, y), (210, y + 18), fill="#ff8a7a", w=4)
    p4.poly([(150, 60), (190, 35), (190, 85)], "#ff8a7a")
    p4.poly([(270, 60), (230, 35), (230, 85)], "#ff8a7a")
    p5 = Panel(PAPER)
    p5.line((0, 470), (W, 470), fill=CHALK, w=3)
    man(p5, 125, 470, 300, 1, "wave", "smile")
    man(p5, 295, 470, 300, -1, "wave", "smile")
    p5.d.text((160, 50), "ha ha", fill=CHALK, font=six.ImageFont.truetype(six.FONT, 34))
    p6 = plan(True)
    size(p6)
    for x, k in ((80, 1), (111, -1)):
        man(p6, x, 283, 58, k, "wave", "smile")
    p6.person(370, 525, 230, "#c0503a", "up", hair="#8a4a20")
    text(p6, 370, 235, "?", 60)
    return [p1, p2, p3, p4, p5, p6]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    pictures = story()
    six.sheet(pictures[:4]).save(folder / "first.png")
    six.sheet(pictures).save(folder / "second.png")
