# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V145's one kind, `eggs`: two eggs on a plate seen from above, and the two little theaters inside them.

Cut paper drawn with `letter.py`'s `Sheet` and `face`. Every turn on screen comes from `turned`, which integrates a
list of speed changes, so a shell stops the moment a finger lands and starts again only as fast as what is still
moving inside it. Cues are read from `motion/V145/cues.json`, which `layout.py` writes from the voice.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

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
    s.oval(tip[0] - from_side * 8, tip[1] + 26, 46, 30, (44, 80, 96), 0)
    s.stroke([base, wrist], INK, 196)
    s.stroke([base, wrist], SKIN, 180)
    s.stroke([base + (from_side * 80, 250), wrist + (from_side * 80, 250)], MINT, 228)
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


def first(t: float) -> Sheet:
    """Both spin, two fingers stop them, the fingers leave, and one egg goes on."""
    stop, lift, again, why = word("stop"), word("lift"), word("one"), word("why")
    go = lift + 0.45
    right = turned(t, [(0, 560, 0), (stop, 0, 0), (go + 0.3, 70, 0), (again, 150, 5)], 24)
    left = turned(t, [(0, 520, 0), (stop, 0, 0)], -30)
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
    s = table((540, 1110, 1.0), t)
    s.oval(540, 1110, 478, 560, SHELL, 34, 6)
    s.oval(540, 1110, 424, 502, GLAIR, 0, 5)
    for j in range(10):
        q = math.radians(a + 36 * j)
        s.oval(540 + 451 * math.cos(q), 1110 + 531 * math.sin(q), 17, 17, (150, 92, 66), 0)
    return s


def dancer(s: Sheet, x, y, r: float, color, mood: str, t: float, lean: float = 0.0) -> None:
    """A round little person: a body, a face, and two arms."""
    for side in (-1, 1):
        s.stroke([turn(x, y, side * r * 0.8, r * 0.7, lean), turn(x, y, side * r * 1.45, r * 0.1, lean)], INK, r * 0.2)
    s.poly([turn(x, y, -r * 0.6, r * 0.6, lean), turn(x, y, r * 0.6, r * 0.6, lean), turn(x, y, r * 1.05, r * 1.75, lean), turn(x, y, -r * 1.05, r * 1.75, lean)], color, 8, 3)
    s.oval(x, y, r, r, SKIN, 6, 3)
    face(s, x, y, r, mood, t)


def hard(t: float) -> Sheet:
    """Inside the hard-boiled egg everybody is packed into one block that turns only with the shell."""
    stop = word("stop", 1)
    a = turned(t, [(0, 34, 0), (stop, 0, 0)])
    s = shell_room(t, a)
    s.oval(540, 1110, 396, 470, (250, 246, 232), 0, 3)
    for row in range(-3, 4):
        for col in range(-2, 3):
            dx, dy = col * 142 + (row % 2) * 40 - 20, row * 128 - 34
            if (dx / 370) ** 2 + (dy / 430) ** 2 < 1:
                x, y = turn(540, 1110, dx, dy, a)
                yolk = dx * dx + dy * dy < 190 * 190
                dancer(s, x, y, 50, YOLK if yolk else (MINT, ROSE, RIM)[(row + col) % 3], "flat" if t < stop else "shock", t, a)
    finger(s, (880, 1400), span(t, stop - 0.22, 0.22), 1)
    return s


def raw(t: float) -> Sheet:
    """Inside the raw egg the yolk waltzes on when the shell is stopped, and then drags the shell round again."""
    stop, push = word("stopped"), word("pushes")
    lift = push - 0.25
    shell = turned(t, [(0, 60, 0), (stop, 0, 0), (lift, 36, 6)])
    inside = turned(t, [(0, 100, 0), (stop, 96, 14)], 200)
    s = shell_room(t, shell)
    for j in range(6):
        rr = 190 + 34 * j
        arc = [(540 + rr * math.cos(math.radians(inside + 67 * j + q)), 1110 + rr * 1.12 * math.sin(math.radians(inside + 67 * j + q))) for q in range(0, 64, 8)]
        s.stroke(arc, (236, 196, 90), 13)
    x = 540 + 150 * math.cos(math.radians(inside))
    y = 1070 + 170 * math.sin(math.radians(inside))
    lean = math.sin(math.radians(inside * 2)) * 13
    s.poly([turn(x, y, -90, 60, lean), turn(x, y, 90, 60, lean), turn(x, y, 196, 270, lean), turn(x, y, 0, 310, lean), turn(x, y, -196, 270, lean)], YOLK, 14, 4)
    for side in (-1, 1):
        s.stroke([turn(x, y, side * 80, 90, lean), turn(x, y, side * 190, 10 - side * 40 * math.sin(t * 5), lean)], INK, 24)
    s.oval(x, y, 122, 122, YOLK, 10, 5)
    face(s, x, y, 122, "bliss" if t > word("going") else "happy", t)
    for side in (-1, 1):
        s.oval(x + side * 74, y + 34, 24, 15, ROSE, 0)
    finger(s, (880, 1400), span(t, stop - 0.22, 0.22) - span(t, lift, 0.25), 1)
    return s


def twice(t: float) -> Sheet:
    """Back on the plate: the raw egg is stopped twice more, and each new turn is smaller."""
    start = cues()[0][10]
    a1, b1 = start + 0.25, start + 0.75
    a2, b2 = word("weaker") + 0.1, word("weaker") + 0.55
    right = turned(t, [(0, 80, 0), (a1, 0, 0), (b1, 95, 1.2), (a2, 0, 0), (b2, 48, 0.9)])
    down = span(t, a1 - 0.2, 0.2) - span(t, b1, 0.2) + span(t, a2 - 0.2, 0.2) - span(t, b2, 0.2)
    return on_plate(t, -30, right, (0.0, down), 1.22, 600, (0.0, 0.0 if down > 0.5 else 0.45))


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
    shot = first if t < lines[4] - 0.1 else hard if t < lines[6] - 0.1 else raw if t < lines[10] - 0.1 else twice if t < lines[11] - 0.1 else ballet
    return np.clip(shot(t).img * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def eggs(ctx: Ctx, el: Element) -> None:
    """V145's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"eggs": eggs}
