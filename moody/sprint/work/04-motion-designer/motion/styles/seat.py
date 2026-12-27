# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V127's one kind, `house`: a puppet theater where one borrowed cushion raises every seat, in shadow play.

The audience sits in profile facing the little stage on the left, so that who blocks whom is a line: a dotted
sightline runs from an eye to the puppet and stops at whatever is in the way. Every spectator stands on a `seat`
whose height is a function of time, and the camera follows the tallest. The girl sits in front of them all, on the
floor after her cushion is taken, and ends up under the stage with the only view. The shapes are `dragon.py`'s
paper sheets without their shadows; the lettering is `cleo.py`'s.
"""

import math
import sys
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from cleo import tag  # noqa: E402
from dragon import Stage, ease, mix, oval, spline, spring, tube  # noqa: E402
from rope import CREAM, DARK, FAR, RED, screen, shape, span  # noqa: E402

FLOOR = 1390.0
PUPPET = (215.0, 1100.0)
CEILING = -470.0


def limb(stage: Stage, pts, radii, color=DARK) -> None:
    """A tapering arm, leg, or neck."""
    shape(stage, tube(pts, radii)[0], color)


def key(t: float, stops) -> float:
    """A value eased between `(second, value)` stops."""
    value = stops[0][1]
    for (_, a), (s, b) in zip(stops, stops[1:]):
        value += (b - a) * ease((t - s + 0.7) / 0.7)
    return value


def hand(stage: Stage, x: float, y: float, side: float = -1.0) -> None:
    """A mitten hand with a thumb, pointing to `side`."""
    shape(stage, oval(x, y, 17, 14))
    limb(stage, [(x, y - 6), (x + side * 8, y - 24)], (7, 5))


def eye(stage: Stage, x: float, y: float, t: float, seed: float, wide: float = 0.0, look=(-1.0, 0.0)) -> None:
    """A cut eye that blinks, its pupil toward `look`."""
    if (t * 0.9 + seed) % 3.3 > 3.18:
        stage.line([(x - 11, y), (x + 11, y)], CREAM, 4)
        return
    stage.flat(oval(x, y, 12 + 3 * wide, 13 + 6 * wide), CREAM)
    stage.flat(oval(x + look[0] * 5, y + look[1] * 6, 5.5, 6), DARK)


def seat(stage: Stage, x: float, rise: float, t: float, sway: float, cushions: int = 0) -> None:
    """What a spectator sits on: a chair, cushions, and, as `rise` grows, a tower of chairs that leans."""
    levels = int(math.ceil(max(0.0, rise) / 190.0))
    for k in range(levels + 1):
        top = FLOOR - 110 - min(rise, k * 190.0)
        base = top + 110
        a, b = x + sway * ((FLOOR - top) / 1500) ** 2, x + sway * ((FLOOR - base) / 1500) ** 2
        for dx in (-55, 55):
            stage.line([(b + dx, base), (a + dx * 0.85, top)], DARK, 15)
        stage.line([(a - 66, top), (a + 66, top)], DARK, 22)
        stage.line([(a + 56, top), (a + 70, top - 110)], DARK, 13)
        stage.line([(a - 48, top + 62), (b + 48, base - 30)], DARK, 7)
    top = FLOOR - 110 - rise
    a = x + sway * ((rise + 110) / 1500) ** 2
    for k in range(cushions):
        shape(stage, oval(a - 6, top - 22 - 30 * k, 66 - 4 * k, 21), RED if k == 0 else FAR)


def person(stage: Stage, t: float, x: float, hip: float, who: str, lean: float = 0.0, wide: float = 0.0, arm=None, drop: float = 0.0) -> tuple[float, float]:
    """A seated spectator in profile, facing the stage, with one large thing each; returns where the eye is."""
    breathe = 3 * math.sin(t * 2.1 + x)
    big = who == "big"
    neck = (x - 18 + lean * 70, hip - (170 if big else 140) + breathe + abs(lean) * 20)
    head = (neck[0] - 16 + lean * 30, neck[1] - 52)
    for dx in (14, -8):
        limb(stage, [(x + dx, hip - 16), (x - 88 + dx, hip - 8), (x - 98 + dx, hip + 92)], (27, 20, 14))
        limb(stage, [(x - 94 + dx, hip + 94), (x - 130 + dx, hip + 100)], (13, 9))
    limb(stage, [(x + 8, hip - 14), (x + 12 + lean * 30, hip - 90), neck], (58 if big else 44, 56 if big else 40, 20))
    limb(stage, [neck, head], (19, 17))
    r = 58 if big else 50
    shape(stage, oval(head[0], head[1], r, r + 4))
    nose = head[0] - r
    if who == "man":
        shape(stage, oval(nose - 4, head[1] + 4, 24, 19, turn=-15))
        # A bowler, so that the small man is never taken for a dog.
        shape(stage, oval(head[0] + 6, head[1] - 68, 40, 36))
        limb(stage, [(head[0] - 52, head[1] - 46), (head[0] + 64, head[1] - 52)], (10, 10))
        twitch = 3 * math.sin(t * 5)
        for side in (-1, 1):
            curl = [(nose + 14, head[1] + 24), (nose + 14 + side * 22, head[1] + 33), (nose + 14 + side * 38, head[1] + 18 + twitch)]
            stage.line(spline(curl, closed=False), CREAM, 7)
    else:
        shape(stage, spline([(nose + 12, head[1] - 10), (nose - 20, head[1] + 14), (nose + 10, head[1] + 22)]))
    if big:
        for k in range(9):
            a = -2.7 + k * 0.45
            shape(stage, oval(head[0] + 12 + 60 * math.cos(a), head[1] - 6 + 62 * math.sin(a), 30, 30))
    elif who == "hat":
        brim = head[1] - 40 - drop
        shape(stage, spline([(head[0] - 150, brim + 6), (head[0] - 60, brim - 14), (head[0] + 90, brim - 16), (head[0] + 165, brim - 2), (head[0] + 60, brim + 20), (head[0] - 70, brim + 22)]))
        shape(stage, spline([(head[0] - 72, brim), (head[0] - 92, brim - 150), (head[0] - 40, brim - 225), (head[0] + 50, brim - 232), (head[0] + 98, brim - 155), (head[0] + 76, brim)]))
        stage.line([(head[0] - 76, brim - 40), (head[0] + 80, brim - 46)], RED, 16)
        wave = 14 * math.sin(t * 3.1)
        for k in range(3):
            tip = (head[0] + 150 + 30 * k + wave, brim - 300 + 62 * k)
            limb(stage, [(head[0] + 40, brim - 200), (head[0] + 90 + 14 * k, brim - 280 + 40 * k), tip], (10, 22, 3))
    elif who == "bun":
        shape(stage, oval(head[0] + 40, head[1] - 44, 38, 38))
        limb(stage, [(head[0] + 40, head[1] - 70), (head[0] + 90, head[1] - 130 + 8 * math.sin(t * 2.7)), (head[0] + 130, head[1] - 112)], (7, 14, 2))
    elif who == "tall":
        stage.line([(head[0] - 62, head[1] - 38), (head[0] + 62, head[1] - 42)], DARK, 17)
        shape(stage, [(head[0] - 38, head[1] - 44), (head[0] - 44, head[1] - 150), (head[0] + 40, head[1] - 156), (head[0] + 40, head[1] - 46)])
    ex, ey = head[0] - r * 0.48, head[1] - 8
    if who == "hat":
        ey += 6
    eye(stage, ex, ey, t, x, wide)
    shoulder = (neck[0] + 14, neck[1] + 34)
    goal = arm if arm else (x - 62, hip - 24)
    mid = ((shoulder[0] + goal[0]) / 2 + 22, (shoulder[1] + goal[1]) / 2 + 34)
    limb(stage, [shoulder, mid, goal], (21, 14, 10))
    hand(stage, *goal)
    return (ex, ey)


def girl(stage: Stage, t: float, x: float, y: float, sit: float, lie: float, look) -> None:
    """The girl: seated at `(x, y)` on cushion or floor, or lying on her front with her chin in her hands."""
    if lie > 0.5:
        kick = 30 * math.sin(t * 3.0)
        for k, dx in ((1, 0), (-1, 34)):
            limb(stage, [(x + 80, y - 22), (x + 170 + dx, y - 22), (x + 190 + dx + k * kick * 0.4, y - 100 - k * kick * 0.3)], (26, 18, 11))
        limb(stage, [(x - 40, y - 62), (x + 30, y - 32), (x + 100, y - 24)], (32, 38, 28))
        head = (x - 80, y - 126 + 3 * math.sin(t * 2))
        limb(stage, [(x - 36, y - 56), (x - 96, y - 10), (x - 86, y - 76)], (18, 13, 10))
    else:
        base = y
        for dx in (10, -8):
            limb(stage, [(x + dx, base - 20), (x - 62 + dx, base - 34 - 20 * sit), (x - 100 + dx, base - 4)], (23, 17, 11))
        limb(stage, [(x + 4, base - 18), (x - 2, base - 92)], (36, 20))
        head = (x - 12, base - 136 + 2 * math.sin(t * 2.4))
        limb(stage, [(x - 6, base - 84), (x - 28, base - 36), (x - 66, base - 42)], (14, 10, 8))
        hand(stage, x - 70, base - 40)
    shape(stage, oval(head[0], head[1], 52, 52))
    shape(stage, spline([(head[0] - 40, head[1] - 4), (head[0] - 66, head[1] + 14), (head[0] - 40, head[1] + 22)]))
    braid = 6 * math.sin(t * 2.2)
    limb(stage, [(head[0] + 34, head[1] - 20), (head[0] + 76, head[1] - 4 + braid), (head[0] + 82, head[1] + 44 + braid)], (18, 13, 4))
    shape(stage, spline([(head[0] + 12, head[1] - 48), (head[0] - 6, head[1] - 88), (head[0] + 26, head[1] - 68), (head[0] + 62, head[1] - 84), (head[0] + 38, head[1] - 42)]), CREAM)
    eye(stage, head[0] - 24, head[1] - 4, t, 1.7, 0.35, look)
    if lie > 0.5:
        stage.line(spline([(head[0] - 34, head[1] + 24), (head[0] - 22, head[1] + 32), (head[0] - 8, head[1] + 28)], closed=False), CREAM, 5)


def theater(stage: Stage, t: float, bow: float) -> None:
    """The little stage on its legs, curtains drawn back, with the puppet; `bow` is the puppet's bow to the floor."""
    for x in (70, 340):
        stage.line([(x, 1220), (x + (-18 if x < 200 else 18), FLOOR)], DARK, 24)
    shape(stage, [(26, 880), (386, 880), (386, 1232), (26, 1232)])
    stage.flat([(66, 930), (352, 930), (352, 1180), (66, 1180)], (255, 228, 150))
    shape(stage, spline([(20, 885), (100, 838), (206, 800), (312, 838), (392, 885)]))
    shape(stage, oval(206, 790 - 4 * math.sin(t * 2), 20, 20), RED)
    for side, x in ((1, 66), (-1, 352)):
        shape(stage, spline([(x, 930), (x + side * 76, 930), (x + side * 34, 1030), (x + side * 16, 1100), (x + side * 40, 1180), (x, 1180)]), RED)
    px, py = PUPPET[0], PUPPET[1] - 14 * abs(math.sin(t * 4.2)) * (1 - bow)
    fold = 1.25 * bow
    neck = (px + 70 * math.sin(fold), py + 6 - 70 * math.cos(fold))
    head = (neck[0] + 30 * math.sin(fold), neck[1] - 30 * math.cos(fold) + 8 * bow)
    limb(stage, [(px, 1182), (px + 4 * bow, (1182 + neck[1]) / 2 - 26 * bow), neck], (46, 30, 16))
    wave = math.sin(t * 6) * (1 - bow)
    for s in (-1, 1):
        limb(stage, [(neck[0], neck[1] + 16), (neck[0] + s * 52, neck[1] + 34 + 20 * bow), (neck[0] + s * 74, neck[1] + 6 - s * 26 * wave + 60 * bow)], (12, 9, 8))
    shape(stage, oval(head[0], head[1], 34, 34))
    for s in (-1, 1):
        tip = (head[0] + s * 56 + 30 * bow, head[1] - 38 + 62 * bow + 6 * math.sin(t * 5 + s))
        limb(stage, [(head[0] + s * 14, head[1] - 22), (head[0] + s * 40 + 20 * bow, head[1] - 56 + 20 * bow), tip], (14, 8, 3))
        shape(stage, oval(tip[0], tip[1] + 6, 9, 9), RED)
    stage.flat(oval(head[0] + 12, head[1] - 6 + 8 * bow, 7, 8), CREAM)
    stage.line([(head[0] + 6, head[1] + 14), (head[0] + 26, head[1] + 8 + 6 * bow)], CREAM, 5)


def sightline(stage: Stage, t: float, a, b, show: float, blocked: float | None = None) -> None:
    """A dotted line from an eye `a` toward `b`; with `blocked` it stops at that x, on a cross."""
    if show <= 0:
        return
    end = b
    if blocked is not None:
        u = (a[0] - blocked) / (a[0] - b[0])
        end = (blocked, mix(a[1], b[1], u))
    length = math.dist(a, end)
    for d in np.arange(30 + (t * 90) % 34, length * min(1.0, show), 34):
        p = mix(tuple(a), tuple(end), d / length)
        stage.flat(oval(p[0], p[1], 8, 8), CREAM)
    if blocked is not None and show >= 1:
        for s in (-1, 1):
            stage.line([(end[0] - 24, end[1] - 24 * s), (end[0] + 24, end[1] + 24 * s)], RED, 14)


def lamps(stage: Stage, t: float) -> None:
    """The house lamps under the ceiling beam."""
    shape(stage, [(-600, CEILING - 1600), (2600, CEILING - 1600), (2600, CEILING), (-600, CEILING)])
    for i, x in enumerate((180, 660, 1120, 1600)):
        swing = 16 * math.sin(t * 1.7 + i * 2)
        low = (x + swing, CEILING + 170 + 40 * (i % 2))
        stage.line([(x, CEILING), low], DARK, 7)
        stage.flat(oval(low[0], low[1] + 36, 70, 70), (255, 226, 140), 0.35)
        stage.flat(oval(low[0], low[1] + 36, 34, 38), (255, 244, 200))
        shape(stage, [(low[0] - 46, low[1] + 14), (low[0] - 20, low[1] - 10), (low[0] + 20, low[1] - 10), (low[0] + 46, low[1] + 14)])


HOUSE = (("hat", 470), ("man", 850), ("big", 1070), ("bun", 1280), ("tall", 1480), ("bun", 1680))
"""Who sits where, front row first."""


BACK = (("tall", 1190), ("bun", 1390), ("man", 1600), ("big", 1800), ("hat", 2040), ("bun", 2250))
"""The row behind, which makes a dozen people of the house."""


def back_row(stage: Stage, t: float, every: float) -> None:
    """Six more on towers of their own, washed toward the screen so that they stand farther off.

    They fade in as everybody rises: before that they are only clutter behind the front row.
    """
    if t < every:
        return
    for i, (who, x) in enumerate(BACK):
        r = key(t, [(0, 0.0), (every + 0.2 + 0.13 * i, 500.0), (every + 1.5 + 0.13 * i, 690.0 + 60 * (i % 3))])
        sway = 70 * math.sin(t * 1.7 + i * 2.1) * min(1.0, r / 700)
        seat(stage, x, r, t, sway)
        person(stage, t, x + sway * ((r + 110) / 1500) ** 2, FLOOR - 128 - r, who)
    stage.c += (screen() - stage.c) * mix(1.0, 0.5, span(t, every, 0.8))


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    pull = at["borrowed"] - 0.1
    two = at["two"] - 0.1
    chairs = at["chairs"] - 0.15
    every = at["everybody"] - 0.3
    look = at["see"] - 0.6
    down = at["when"] - 1.5

    rises = {
        1: [(0, 0.0), (pull + 0.8, 80.0), (chairs, 330.0), (every + 0.5, 560.0), (every + 1.6, 860.0)],
        2: [(0, 0.0), (two + 0.6, 190.0), (chairs + 0.3, 470.0), (every + 0.7, 720.0), (every + 1.8, 940.0)],
        0: [(0, 0.0), (every + 0.2, 430.0), (every + 1.4, 770.0)],
        3: [(0, 0.0), (chairs + 0.55, 250.0), (every + 0.6, 640.0), (every + 1.9, 890.0)],
        4: [(0, 0.0), (every, 380.0), (every + 1.2, 1010.0), (every + 2.2, 980.0)],
        5: [(0, 0.0), (every + 0.3, 560.0), (every + 1.7, 830.0)],
    }
    rise = {i: key(t, stops) for i, stops in rises.items()}

    stage = Stage()
    cams = (
        (0.0, 640, 1040, 1.0), (two + 0.3, 690, 990, 0.95), (chairs + 0.5, 730, 810, 0.78), (every + 1.3, 760, 640, 0.62),
        (every + 2.2, 800, 540, 0.60), (look + 0.4, 900, 260, 0.95), (down + 1.3, 340, 1010, 1.22),
    )
    stage.eye = np.array((key(t, [(c[0], c[1]) for c in cams]) + 6 * math.sin(t * 0.8), key(t, [(c[0], c[2]) for c in cams])))
    stage.zoom = key(t, [(c[0], c[3]) for c in cams]) * (1 + 0.008 * math.sin(t * 0.6))
    # Then a slow step back, so that the last picture holds the whole house and the one who can see.
    back = span(t, at["who2"] + 0.3, 3.2)
    stage.eye = stage.eye + (np.array((740.0, 540.0)) - stage.eye) * back
    stage.zoom = mix(stage.zoom, 0.60, back)
    stage.c = screen().copy()

    back_row(stage, t, every)
    lamps(stage, t)
    stage.sheet([(-800, FLOOR), (2800, FLOOR), (2800, 3600), (-800, 3600)], FAR, shadow=0, drop=2, edge=0, alpha=0.5)
    stage.line([(-800, FLOOR), (2800, FLOOR)], DARK, 12)

    lying = t > down - 0.2
    bow = span(t, at["more"] + 0.1, 0.5)
    theater(stage, t, bow)

    eyes = {}
    reaching = None
    grow = span(t, every, 2.4)
    for i in (5, 4, 3, 2, 1, 0):
        who, x = HOUSE[i]
        r = rise[i]
        sway = (60 + 14 * i) * math.sin(t * 2.0 + i * 1.3) * min(1.0, r / 700)
        cushions = 0
        if i == 1 and t > pull + 0.55:
            cushions = 1
        if i == 2 and t > two + 0.55:
            cushions = 2
        if i > 2 and grow > 0:
            cushions = 1
        seat(stage, x, r, t, sway, cushions)
        hip = FLOOR - 128 - r - 30 * cushions
        sx = x + sway * ((r + 110) / 1500) ** 2
        lean, wide, arm = 0.0, 0.0, None
        if i == 1:
            if t < pull:
                lean = 0.55 * math.sin(t * 4.3) * min(1.0, 0.4 + t)
                wide = 0.4
            reach = span(t, pull - 0.45, 0.35) - span(t, pull + 0.25, 0.35)
            if reach > 0:
                arm = mix((sx - 62.0, hip - 24), (930.0, 1520.0), reach)
                reaching = ((sx - 4, hip - 104), arm)
                lean = 0.3 * reach
        if i == 2:
            if two - 0.9 < t < two + 0.2:
                lean = 0.6 * math.sin((t - two) * 6)
                wide = 0.8
        if t > look + 0.6 and i > 0:
            lean = 0.25 * math.sin(t * 2.4 + i)
            wide = 0.6
        # The hat comes down in front of the puppet while the first words are said.
        fallen = min(1.0, t / 0.75)
        drop = 620 * (1 - fallen * fallen) + 26 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.75) / 0.3))) if who == "hat" else 0.0
        eyes[i] = person(stage, t, sx, hip, who, lean, wide, arm, drop)

    for k in (0, 1):
        # Two more cushions come to the big man from whoever had them.
        u = (t - two - 0.05 - 0.12 * k) / 0.45
        if 0 < u < 1:
            x, y = mix((1500.0, FLOOR - 40), (HOUSE[2][1] - 6, FLOOR - 132 - 30 * k), u)
            shape(stage, oval(x, y - 190 * math.sin(math.pi * u), 66, 23), RED)

    # The girl is in front of them all, a little further forward each time.
    gx = key(t, [(0, 965.0), (two + 1.0, 850.0), (chairs + 0.9, 690.0), (every + 1.2, 560.0), (down, 455.0)])
    taken = span(t, pull + 0.25, 0.35)
    floor = 1570.0
    ground = floor + 55
    shape(stage, [(-800, ground), (2800, ground), (2800, 3600), (-800, 3600)])
    pad = None
    if t < pull + 0.25:
        pad = (965.0, floor - 26)
    elif t < pull + 0.75:
        u = span(t, pull + 0.25, 0.5)
        pad = (mix(965.0, 850.0, u), mix(floor - 26, FLOOR - 132 - rise[1], u) - 130 * math.sin(math.pi * u))
    seat_y = mix(floor - 46, floor, taken) - 40 * math.sin(math.pi * min(1.0, max(0.0, (t - pull - 0.25) / 0.45)))
    if pad:
        shape(stage, oval(pad[0], pad[1], 74, 28), RED)
    gaze = (-1.0, 0.0)
    if pull + 0.3 < t < pull + 1.9:
        gaze = (0.0, 1.0)
    elif t > pull + 1.9:
        gaze = (-1.0, -0.1)
    if lying:
        gaze = (-0.9, -0.7)
    girl(stage, t, gx, seat_y - 14, 1 - taken, 1.0 if lying else 0.0, gaze)
    if reaching:
        # The arm again, over the girl: what it takes is hers.
        (sx0, sy0), goal = reaching
        bend = ((sx0 + goal[0]) / 2 + 40, (sy0 + goal[1]) / 2)
        shape(stage, oval(sx0, sy0, 26, 26), CREAM)
        limb(stage, [(sx0, sy0), bend, goal], (26, 18, 14), CREAM)
        limb(stage, [(sx0, sy0), bend, goal], (22, 14, 10))
        shape(stage, oval(sx0, sy0, 21, 21))
        shape(stage, oval(goal[0], goal[1], 24, 21), CREAM)
        hand(stage, *goal)

    target = (PUPPET[0] + 20, PUPPET[1] - 60)
    if 1.1 < t < pull - 0.3:
        sightline(stage, t, (eyes[1][0] - 22, eyes[1][1]), target, (t - 1.1) / 0.4, blocked=eyes[0][0] + 175)
    if pull + 1.15 < t < two - 0.9:
        sightline(stage, t, (eyes[1][0] - 22, eyes[1][1]), target, (t - pull - 1.15) / 0.5)
    if two - 0.75 < t < two + 0.35:
        sightline(stage, t, (eyes[2][0] - 24, eyes[2][1]), target, (t - two + 0.75) / 0.35, blocked=eyes[1][0] + 75)
    if two + 1.0 < t < chairs:
        sightline(stage, t, (eyes[2][0] - 24, eyes[2][1]), target, (t - two - 1.0) / 0.35)
    if look + 0.7 < t < down:
        for i in (2, 3, 4):
            sightline(stage, t, (eyes[i][0] - 24, eyes[i][1]), (eyes[i - 1][0], eyes[i - 1][1]), (t - look - 0.7 - 0.2 * (i - 2)) / 0.35, blocked=eyes[i - 1][0] + 95)
    if at["nobody"] - 0.2 < t < at["who2"]:
        sightline(stage, t, (gx - 110, floor - 140), target, (t - at["nobody"] + 0.2) / 0.6)

    if t >= at["open"] - 0.1:
        u = spring((t - at["open"] + 0.1) / 0.5)
        ex, ey = stage.eye
        z = stage.zoom
        tag(stage, ex + (735 - 540) / z, ey + (1492 - 960) / z, "moody.tools", 60 / z * min(1.08, max(0.1, u)), min(1.0, u * 2), DARK, CREAM)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def house(ctx: Ctx, el: Element) -> None:
    """V127's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"house": house}
