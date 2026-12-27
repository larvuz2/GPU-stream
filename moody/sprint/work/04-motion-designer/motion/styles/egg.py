# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V145's one kind, `eggs`: two eggs on a plate seen from above, and the two little theaters inside them.

Each theater grows out of its own egg on the plate (`opening`) and opens like two doors, so it is plain which egg is
which. Whatever is inside a shell is clipped to it (`inside_shell`).

Cut paper drawn with `letter.py`'s `Sheet` and `face`. Every turn on screen comes from `turned`, which integrates a
list of speed changes, so a shell stops the moment a finger lands and starts again only as fast as what is still
moving inside it. Cues are read from `motion/V145/cues.json`, which `layout.py` writes from the voice.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_spec = importlib.util.spec_from_file_location("cutpaper", Path(__file__).with_name("letter.py"))
paper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paper)
Sheet, face, span, mix = paper.Sheet, paper.face, paper.span, paper.mix
INK, WHITE, SKIN = paper.INK, paper.WHITE, paper.SKIN

CLOTH, CHECK, PLATE, RIM = (62, 112, 132), (72, 126, 146), (246, 242, 230), (52, 92, 168)
SHELL, YOLK, GLAIR, CURTAIN = (236, 196, 148), (250, 190, 40), (252, 238, 190), (190, 52, 62)
CREAM, ROSE, MINT, PLUM = (248, 232, 196), (232, 112, 130), (130, 186, 140), (128, 82, 150)
HAIR, BRASS, HELD = (104, 62, 44), (244, 188, 52), -30.0
SHELL_VIEW = (540.0, 1070.0, 1.0)


@lru_cache(maxsize=1)
def cues() -> tuple[list[float], list[dict]]:
    """The start of each spoken line, and every word."""
    d = json.loads((Path(__file__).parents[1] / "V145" / "cues.json").read_text())
    return d["lines"], d["words"]


def word(name: str, nth: int = 0) -> float:
    """When the `nth` saying of `name` starts."""
    return [w["s"] for w in cues()[1] if w["w"].strip(".,;:!?").lower() == name][nth]


def turned(t: float, changes: list[tuple[float, float, float]], start: float = 0.0) -> float:
    """The angle in degrees at `t`; each change is (time, degrees a second, seconds it takes to die away or 0)."""
    angle = start
    for i, (at, speed, dies) in enumerate(changes):
        end = min(t, changes[i + 1][0] if i + 1 < len(changes) else t)
        u = max(0.0, end - at)
        angle += speed * (dies * (1 - math.exp(-u / dies)) if dies else u)
    return angle


def turn(x: float, y: float, dx: float, dy: float, a: float) -> tuple[float, float]:
    """The point `dx`, `dy` from `x`, `y` turned by `a` degrees."""
    r = math.radians(a)
    return (x + dx * math.cos(r) - dy * math.sin(r), y + dx * math.sin(r) + dy * math.cos(r))


def table(view, t: float) -> Sheet:
    """A blue checked cloth with a paper theater's curtains at the sides."""
    s = Sheet(view, CLOTH)
    for i in range(-3, 10):
        s.rect(i * 180, -400, i * 180 + 90, 2400, CHECK, 0)
        s.rect(-400, i * 240, 1500, i * 240 + 100, CHECK, 0)
    return s


def curtains(s: Sheet, t: float) -> None:
    """Scalloped red curtains."""
    for edge in (10, 1070):
        for j in range(12):
            s.oval(edge + math.sin(t * 2 + j) * 5, 80 + j * 165, 62, 108, CURTAIN, 10, 3)


def finger(s: Sheet, at, down: float, from_side: int = 1) -> None:
    """A pointing hand from below; `down` 1 has its tip on `at`, 0 has it out of the way."""
    if down <= 0:
        return
    tip = np.array(at, float) + np.array((from_side * 260, 620)) * (1 - down)
    base = tip + (from_side * 84, 230)
    wrist = tip + (from_side * 200, 640)
    s.oval(tip[0] - from_side * 8, tip[1] + 26, 46, 30, (150, 98, 66), 0)
    s.stroke([base, wrist], INK, 196)
    s.stroke([base, wrist], SKIN, 180)
    s.stroke([base + (from_side * 80, 250), wrist + (from_side * 254, 865)], MINT, 228)
    s.stroke([tip, base], INK, 92)
    s.stroke([tip, base], SKIN, 76)
    for j in range(3):
        s.oval(*(base + (from_side * (30 + 46 * j), -26 + 34 * j)), 40, 52, SKIN, 0, 4, from_side * 30)
    s.oval(*(base + (-from_side * 46, 66)), 36, 74, SKIN, 0, 4, from_side * 42)
    s.oval(tip[0], tip[1] - 6, 22, 16, (250, 214, 196), 0, 3)


def egg(s: Sheet, x, y, a: float, k: float = 1.0, fast: float = 0.0) -> None:
    """A speckled egg on its side, turned by `a`; `fast` above 0 draws the streaks of its spin."""
    for j in range(3):
        if fast > 0:
            arc = [turn(x, y, math.cos(q) * (196 + 26 * j) * k, math.sin(q) * (196 + 26 * j) * k, a + 140 * j) for q in np.linspace(0, 1.1 * fast, 12)]
            s.stroke(arc, WHITE, 9 * k)
    pts = []
    for q in np.linspace(0, 2 * math.pi, 48, endpoint=False):
        pts.append(turn(x, y, math.cos(q) * 176 * k, math.sin(q) * 122 * k * (1 - 0.13 * math.cos(q)), a))
    s.poly(pts, SHELL, 26, 5)
    s.oval(x - 46 * k, y - 46 * k, 40 * k, 24 * k, (252, 226, 190), 0, 0, -30)
    for dx, dy, r in ((-110, 6, 13), (-60, 58, 9), (30, -70, 11), (96, 24, 16), (60, 62, 8), (-20, 10, 7)):
        s.oval(*turn(x, y, dx * k, dy * k, a), r * k, r * 0.8 * k, (168, 112, 80), 0, 0, a)


def plate(s: Sheet) -> None:
    """A white plate with a raised blue rim."""
    s.oval(540, 1060, 506, 470, PLATE, 30, 5)
    s.oval(540, 1060, 474, 438, RIM, 0)
    s.oval(540, 1060, 446, 410, PLATE, 0, 3)


def on_plate(t: float, left: float, right: float, downs, zoom: float, cx: float, fast=(0.0, 0.0)) -> Sheet:
    """Two eggs, the hard-boiled one upper left and the raw one lower right, and up to two fingers."""
    s = table((cx, 1060 + (zoom - 1) * 140, zoom), t)
    plate(s)
    a, b = (380, 880), (690, 1240)
    egg(s, *a, left, 0.98, fast[0])
    egg(s, *b, right, 0.98, fast[1])
    finger(s, a, downs[0], -1)
    finger(s, b, downs[1], 1)
    return s


def raw_on_plate(t: float) -> float:
    """The raw egg's angle in the first shot: spun, stopped, and then turning again by itself."""
    stop, lift, again = word("stop"), word("lift"), word("one")
    return turned(t, [(0, 560, 0), (stop, 0, 0), (lift + 0.75, 70, 0), (again, 150, 5)], 24)


def first(t: float) -> Sheet:
    """Both spin, two fingers stop them, the fingers leave, and one egg goes on."""
    stop, lift, again, why = word("stop"), word("lift"), word("one"), word("why")
    right = raw_on_plate(t)
    # The hard-boiled egg is timed to stop at `HELD`, and lies so for the rest of the film.
    left = turned(t, [(0, 520, 0), (stop, 0, 0)], HELD - 520 * stop)
    down = span(t, stop - 0.22, 0.22) - span(t, lift + 0.15, 0.3)
    spin = 1.0 if t < stop else 0.0
    s = on_plate(t, left, right, (down, down), 1.0 + 0.3 * span(t, lift, 0.9), 540 + 72 * span(t, lift, 0.9),
                 (spin, spin if t < stop else 0.55 * span(t, again, 0.5)))
    u = span(t, why, 0.25)
    if u > 0:
        s.text("?", 540, 1060 + math.sin(t * 6) * 12, 200 * u + 1, INK, -8)
    return s


def shell_room(t: float, a: float) -> Sheet:
    """One egg opened like a theater: the shell's ring, marked so that its turning shows."""
    s = table(SHELL_VIEW, t)
    s.oval(540, 1110, 478, 560, SHELL, 34, 6)
    s.oval(540, 1110, 424, 502, GLAIR, 0, 5)
    for j in range(10):
        q = math.radians(a + 36 * j)
        s.oval(540 + 451 * math.cos(q), 1110 + 531 * math.sin(q), 17, 17, (150, 92, 66), 0)
    return s


def inside_shell(room: Sheet, contents: Sheet) -> None:
    """Put `contents` into `room` only where the shell's inside is, and ink the shell's inner edge over it."""
    mask = np.zeros(room.img.shape[:2], np.uint8)
    cv2.ellipse(mask, (540, 1000), (424, 502), 0, 0, 360, 255, -1, cv2.LINE_AA)
    m = mask[..., None] / 255
    room.img[:] = (room.img * (1 - m) + contents.img * m).astype(np.uint8)
    cv2.ellipse(room.img, (540, 1000), (424, 502), 0, 0, 360, INK, 7, cv2.LINE_AA)


class Frame:
    """A person's own directions: `p(dx, dy)` is that far right of and below their middle, leaning with them."""

    def __init__(self, x: float, y: float, a: float):
        self.x, self.y, self.a = x, y, a

    def __call__(self, dx: float, dy: float) -> tuple[float, float]:
        return turn(self.x, self.y, dx, dy, self.a)


def person(s: Sheet, p: Frame, who: str, mood: str, t: float) -> None:
    """One of the packed house, from the chest up: a head, a coat or dress, and what makes them who they are."""
    coat = {"hat": RIM, "bun": ROSE, "horn": CURTAIN, "drum": MINT, "tutu": PLUM, "cap": (60, 130, 160), "beard": (112, 148, 92)}[who]
    s.poly([p(-78, 58), p(78, 58), p(128, 210), p(-128, 210)], coat, 12, 5)
    if who == "bun":
        s.oval(*p(0, -98), 46, 42, HAIR, 6, 4)
        s.oval(*p(0, -24), 98, 92, HAIR, 6, 4)
    if who == "tutu":
        for side in (-1, 1):
            s.stroke([p(side * 70, 90), p(side * 150, -30), p(side * 60, -122)], INK, 34)
            s.stroke([p(side * 70, 90), p(side * 150, -30), p(side * 60, -122)], SKIN, 22)
        s.poly([p(x, 150 + (x // 30 % 2) * 26) for x in range(-150, 151, 30)] + [p(70, 108), p(-70, 108)], (244, 176, 196), 8, 4)
    s.oval(*p(0, 0), 82, 82, SKIN, 10, 5)
    face(s, *p(0, 0), 82, mood, t)
    if who == "hat":
        s.poly([p(-58, -68), p(-50, -170), p(50, -170), p(58, -68)], INK, 8)
        s.stroke([p(-90, -68), p(90, -68)], INK, 24)
        s.stroke([p(-54, -92), p(54, -92)], CURTAIN, 18)
        for side in (-1, 1):
            s.stroke([p(0, 24), p(side * 30, 20), p(side * 52, 4)], HAIR, 15)
    elif who == "bun":
        s.oval(*p(52, -70), 24, 24, CURTAIN, 4, 3)
    elif who == "horn":
        s.stroke([p(-50, 48), p(58, 126)], INK, 34)
        s.stroke([p(-50, 48), p(58, 126)], BRASS, 22)
        s.oval(*p(78, 144), 52, 38, BRASS, 6, 5, p.a + 44)
        s.oval(*p(-10, 82), 24, 24, SKIN, 0, 4)
        s.poly([p(-76, -46), p(-40, -96), p(40, -96), p(76, -46)], CURTAIN, 6, 4)
    elif who == "drum":
        s.poly([p(-86, 116), p(86, 116), p(80, 204), p(-80, 204)], CURTAIN, 10, 5)
        s.oval(*p(0, 116), 86, 24, WHITE, 0, 4, p.a)
        for side in (-1, 1):
            s.stroke([p(side * 100, 60), p(side * 26, 112)], INK, 16)
            s.oval(*p(side * 100, 60), 22, 22, SKIN, 0, 4)
        for x in (-54, -18, 18, 54):
            s.oval(*p(x, -66), 30, 26, (214, 120, 52), 0, 3)
    elif who == "tutu":
        s.oval(*p(0, -74), 56, 30, HAIR, 0, 4, p.a)
        for x in (-30, 0, 30):
            s.oval(*p(x, -96), 14, 14, BRASS, 0, 3)
    elif who == "cap":
        s.poly([p(-80, -40), p(-56, -98), p(20, -104), p(70, -54)], BRASS, 6, 5)
        s.stroke([p(30, -62), p(112, -52)], INK, 22)
    elif who == "beard":
        s.poly([p(-70, 28), p(-34, 34), p(0, 26), p(34, 34), p(70, 28), p(48, 108), p(0, 134), p(-48, 108)], WHITE, 6, 4)
        s.stroke([p(-24, 46), p(0, 54), p(24, 46)], INK, 8)
        for side in (-1, 1):
            s.oval(*p(side * 80, -20), 24, 36, WHITE, 0, 3, p.a)


# Who sits where in the block, back rows first, so that each is wedged behind the next.
HOUSE = (("cap", -190, -250), ("hat", 60, -270), ("bun", 260, -120), ("beard", -250, -10), ("tutu", 10, -40), ("horn", 225, 165), ("drum", -130, 215), ("cap", 60, 350))


def hard(t: float) -> Sheet:
    """Inside the hard-boiled egg everybody is wedged into one block that turns only with the shell."""
    stop = word("stop", 1)
    a = turned(t, [(0, 24, 0), (stop, 0, 0)], -24 * stop)
    s = shell_room(t, a)
    block = Sheet(SHELL_VIEW, GLAIR)
    block.oval(540, 1110, 424, 502, (214, 150, 104), 0, 0)
    for name, dx, dy in HOUSE:
        x, y = turn(540, 1110, dx, dy, a)
        person(block, Frame(x, y, a), name, "happy" if t < stop else "shock", t)
    inside_shell(s, block)
    finger(s, (900, 1420), span(t, stop - 0.22, 0.22), 1)
    return s


def doorman(s: Sheet, p: Frame, straining: bool, t: float) -> None:
    """The doorman, both hands flat against the wall on his left, a boot braced behind him."""
    navy = (38, 50, 88)
    for hip, knee, foot in ((10, (20, 190), (-30, 270)), (40, (100, 170), (130, 265))):
        s.stroke([p(hip, 90), p(*knee), p(*foot)], INK, 52)
        s.stroke([p(*foot), p(foot[0] - 44, foot[1] + 8)], INK, 44)
    s.poly([p(-52, -40), p(46, -52), p(86, 118), p(-18, 130)], navy, 14, 5)
    for i in range(3):
        s.oval(*p(10 + 6 * i, -8 + 42 * i), 11, 11, BRASS, 0, 3)
    for dy, hand in ((-20, -76), (34, 40)):
        s.stroke([p(-10, dy), p(-80, dy + 40), p(-140, hand)], INK, 46)
        s.stroke([p(-10, dy), p(-80, dy + 40), p(-140, hand)], navy, 34)
        s.oval(*p(-160, hand), 24, 40, WHITE, 6, 5, p.a)
    s.oval(*p(-4, -112), 66, 66, SKIN, 8, 5)
    face(s, *p(-4, -112), 66, "angry" if straining else "flat", t, -1)
    s.poly([p(-68, -156), p(-58, -212), p(56, -212), p(64, -156)], navy, 8, 5)
    s.stroke([p(-96, -154), p(30, -154)], INK, 20)
    s.stroke([p(-56, -176), p(58, -176)], BRASS, 14)
    for side in (-1, 1):
        s.stroke([p(-20, -76), p(-20 + side * 30, -80), p(-20 + side * 48, -92)], HAIR, 12)


def lady(s: Sheet, p: Frame, mood: str, t: float) -> None:
    """The round yellow lady: a tall hairdo with a flower, pearls, a dotted skirt, and both arms out for the waltz."""
    swing = math.sin(t * 5)
    for side in (-1, 1):
        s.stroke([p(side * 40, 250), p(side * 46 + side * 30 * max(0.0, side * swing), 316)], INK, 24)
        s.oval(*p(side * 56 + side * 30 * max(0.0, side * swing), 320), 32, 18, CURTAIN, 4, 4, p.a)
    s.poly([p(-112, 110), p(112, 110)] + [p(x, 252 + (x // 44 % 2) * 30) for x in range(220, -221, -44)], YOLK, 14, 5)
    for dx, dy in ((-130, 214), (-52, 168), (36, 224), (112, 160), (160, 228), (-10, 140)):
        s.oval(*p(dx, dy), 16, 16, CURTAIN, 0, 0)
    for side in (-1, 1):
        hand = (side * 222, 40 - side * 70 * swing)
        s.stroke([p(side * 90, 100), p(side * 172, 116), p(*hand)], INK, 36)
        s.stroke([p(side * 90, 100), p(side * 172, 116), p(*hand)], SKIN, 24)
        s.oval(*p(*hand), 28, 28, SKIN, 0, 4)
    s.oval(*p(0, -128), 92, 78, HAIR, 8, 5, p.a)
    s.oval(*p(38, -198), 54, 46, HAIR, 0, 5, p.a)
    s.oval(*p(0, 0), 132, 132, YOLK, 10, 5)
    s.poly([p(-126, -40), p(-100, -108), p(-30, -138), p(70, -130), p(124, -60), p(60, -86), p(10, -104), p(-40, -82)], HAIR, 0, 4)
    for side in (-1, 1):
        s.oval(*p(72, -126), 34, 16, CURTAIN, 4, 4, p.a + side * 40)
        s.oval(*p(side * 84, 36), 26, 16, ROSE, 0)
        s.oval(*p(side * 126, 40), 13, 13, WHITE, 0, 3)
    s.oval(*p(72, -126), 13, 13, BRASS, 0, 3)
    face(s, *p(0, 0), 132, mood, t)
    for side in (-1, 1):
        for j in range(3):
            s.stroke([p(side * 48 + 14 * (j - 1), -32), p(side * 48 + 22 * (j - 1), -52)], INK, 6)
    s.stroke([p(-34, 58), p(0, 72), p(34, 58)], CURTAIN, 14)
    for j in range(7):
        s.oval(*p(-72 + 24 * j, 118 + 16 * math.sin(math.pi * j / 6)), 13, 13, WHITE, 0, 3)


def raw(t: float) -> Sheet:
    """Inside the raw egg the yolk waltzes on when the shell is stopped, and then drags the shell round again."""
    stop, push = word("stopped"), word("pushes")
    lift = push - 0.25
    shell = turned(t, [(0, 10, 0), (stop, 0, 0), (lift, 30, 6)], -10 * stop)
    inside = turned(t, [(0, 100, 0), (stop, 96, 14)], 200)
    s = shell_room(t, shell)
    room = Sheet(SHELL_VIEW, GLAIR)
    for j in range(6):
        rr = 190 + 34 * j
        arc = [(540 + rr * math.cos(math.radians(inside + 67 * j + q)), 1110 + rr * 1.12 * math.sin(math.radians(inside + 67 * j + q))) for q in range(0, 64, 8)]
        room.stroke(arc, (236, 196, 90), 13)
    doorman(room, Frame(*turn(540, 1110, -225, 95, shell), shell), t >= stop, t)
    x = 668 + 62 * math.cos(math.radians(inside))
    y = 1040 + 100 * math.sin(math.radians(inside))
    lady(room, Frame(x, y, math.sin(math.radians(inside * 2)) * 12), "bliss" if t > word("going") else "happy", t)
    inside_shell(s, room)
    finger(s, (900, 1420), span(t, stop - 0.22, 0.22) - span(t, lift, 0.25), 1)
    return s


def opening(t: float, start: float, egg_at: tuple[float, float], a: float, inside: Sheet) -> Sheet:
    """The egg at `egg_at` on the plate swells to the size of the theater over 0.4 s, then opens like two doors."""
    grow, doors = span(t, start, 0.4), span(t, start + 0.4, 0.5)
    view = (612.0, 1102.0, 1.3)
    if grow < 1:
        s = on_plate(t, HELD, raw_on_plate(t), (0.0, 0.0), 1.3, 612)
    else:
        s = inside
    cx, cy, z = view
    here = (540 + (egg_at[0] - cx) * z, 960 + (egg_at[1] - cy) * z)
    x, y = mix(here, (540, 1000), grow)
    rx, ry = mix((176 * 0.98 * z, 122 * 0.98 * z), (560, 478), grow)
    # The nearer of the two upright positions, so the egg never swings more than a quarter turn.
    up = 90 + 180 * round((a - 90) / 180)
    ang = math.radians(a + (up - a) * grow)
    screen = Sheet((540, 960, 1.0))
    screen.img = s.img
    for side in (-1, 1):
        if grow < 1:
            qs = np.linspace(0, 2 * math.pi, 60) if side < 0 else []
        else:
            qs = np.linspace(0, math.pi, 30) if side < 0 else np.linspace(math.pi, 2 * math.pi, 30)
        if not len(qs):
            continue
        pts = np.array([(x + rx * math.cos(q) * math.cos(ang) - ry * math.sin(q) * math.sin(ang),
                         y + rx * math.cos(q) * math.sin(ang) + ry * math.sin(q) * math.cos(ang)) for q in qs])
        if grow >= 1:
            # Each half folds back toward its own outer edge.
            hinge = pts[:, 0].min() if pts[:, 0].mean() < 540 else pts[:, 0].max()
            pts[:, 0] = hinge + (pts[:, 0] - hinge) * (1 - 0.94 * doors)
            if doors > 0.98:
                continue
        screen.poly(pts, SHELL, 20, 6)
        k = 1 - 0.94 * doors
        edge = 62 if pts[:, 0].mean() < 540 else 1018
        for dx, dy, r in ((-0.5, -0.3, 22), (-0.2, 0.45, 15), (0.25, -0.55, 18), (0.55, 0.2, 26), (0.3, 0.5, 13)):
            if grow < 1:
                screen.oval(x + dx * rx, y + dy * ry, r * rx / 560 * 1.4, r * ry / 478, (168, 112, 80), 0)
            elif (540 + dx * 440 < 540) == (edge < 540):
                screen.oval(edge + (540 + dx * 440 - edge) * k, 1000 + dy * 520, r * k, r * 0.8, (168, 112, 80), 0)
    return screen


def twice(t: float) -> Sheet:
    """Back on the plate: the raw egg is stopped twice more, and each new turn is smaller."""
    start = cues()[0][10]
    a1, b1 = start + 0.2, start + 0.6
    a2, b2 = start + 1.9, start + 2.3
    right = turned(t, [(0, 80, 0), (a1, 0, 0), (b1, 120, 1.0), (a2, 0, 0), (b2, 60, 0.5)])
    down = span(t, a1 - 0.2, 0.2) - span(t, b1, 0.2) + span(t, a2 - 0.2, 0.2) - span(t, b2, 0.2)
    streak = 0.0 if down > 0.5 else 0.5 * math.exp(-(t - b1)) if t < a2 else 0.3 * math.exp(-(t - b2) / 0.4)
    return on_plate(t, HELD, right, (0.0, down), 1.22, 600, (0.0, max(0.0, min(0.5, streak))))


def toast(s: Sheet, x, y, t: float, k: float, phase: float) -> None:
    """A slice of toast on pointe."""
    lean = math.sin(t * 5 + phase) * 14
    hop = abs(math.sin(t * 5 + phase)) * 40

    def p(dx, dy):
        return turn(x, y - hop, dx * k, dy * k, lean)

    for side in (-1, 1):
        s.stroke([p(side * 40, 90), p(side * (30 + 40 * max(0.0, side * math.sin(t * 5 + phase))), 190)], INK, 20 * k)
        s.stroke([p(side * 96, 0), p(side * 172, -90 - side * 30 * math.sin(t * 5 + phase))], INK, 20 * k)
    s.poly([p(-100, 96), p(-100, -60), p(-126, -100), p(-84, -138), p(0, -122), p(84, -138), p(126, -100), p(100, -60), p(100, 96)], (188, 116, 56), 16, 5)
    s.poly([p(-78, 74), p(-78, -68), p(-92, -96), p(-66, -112), p(0, -98), p(66, -112), p(92, -96), p(78, -68), p(78, 74)], (246, 208, 132), 0, 0)
    face(s, *p(0, -14), 80 * k, "bliss", t)
    s.poly([p(-108, 70), p(108, 70), p(150, 122), p(-150, 122)], ROSE, 6, 3)


def ballet(t: float) -> Sheet:
    """The breakfast dances: two slices of toast, and the raw egg turning between them on a stage."""
    start = cues()[0][11]
    s = table((540, 1110, 1.0 + 0.012 * (t - start)), t)
    s.oval(540, 1400, 520, 190, (176, 118, 74), 26, 5)
    s.oval(540, 1380, 480, 160, (206, 150, 98), 0, 3)
    egg(s, 540, 1400, turned(t, [(0, 110, 0)]), 0.8, 0.5)
    for side, phase in ((-1, 0.0), (1, 1.7)):
        u = span(t, word("toast") - 0.3, 0.5) if side > 0 else 1.0
        toast(s, 540 + side * (250 + 520 * (1 - u)), 1070, t, 1.0, phase)
    curtains(s, t)
    return s


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    lines = cues()[0]
    open_hard, open_raw = lines[4] - 0.3, lines[6] - 0.3
    if t < open_hard:
        picture = first(t)
    elif t < open_hard + 0.9:
        picture = opening(t, open_hard, (380, 880), HELD, hard(t))
    elif t < open_raw:
        picture = hard(t)
    elif t < open_raw + 0.9:
        picture = opening(t, open_raw, (690, 1240), raw_on_plate(t), raw(t))
    else:
        picture = (raw if t < lines[10] - 0.1 else twice if t < lines[11] - 0.1 else ballet)(t)
    return np.clip(picture.img * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def eggs(ctx: Ctx, el: Element) -> None:
    """V145's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"eggs": eggs}
