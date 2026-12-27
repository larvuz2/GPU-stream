# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V116's one kind, `tailrope`: a tightrope walker whose rope is tied to a hill that is an elephant, in shadow play.

The elephant at rest is one black outline with two trees on its back, and reads as a hill: the outline does not change
when the eye opens, only cream cuts appear inside it. Then it stands, the post at the other end of the rope comes out
of the ground, and the walker rides in the loop that hangs from the tail while the land goes by. The shapes are
`dragon.py`'s paper sheets without their shadows; the lettering is `cleo.py`'s.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from cleo import tag  # noqa: E402
from dragon import H, W, Stage, ease, grain, mix, oval, spline, spring  # noqa: E402

DARK, CREAM, RED = (28, 18, 42), (255, 236, 190), (214, 66, 52)
FAR = (150, 70, 80)
GROUND = 1500.0
BODY = [(500, 1500), (490, 1350), (505, 1190), (562, 1045), (655, 955), (745, 938), (822, 978), (856, 1046), (892, 1008), (945, 1012), (992, 1080),
        (1006, 1185), (1016, 1300), (1042, 1400), (1080, 1438), (1072, 1482), (1022, 1488), (976, 1440), (948, 1360), (934, 1282), (892, 1350), (840, 1430), (822, 1500)]


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


@lru_cache(maxsize=1)
def screen() -> np.ndarray:
    """The lit screen: honey at the lamp, plum at the edges, with the paper's grain."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.sqrt(((x - 330) / 1150) ** 2 + ((y - 1000) / 1250) ** 2), 0, 1)
    out = np.zeros((H, W, 3), np.float32)
    for k, (a, b, c) in enumerate(((255, 228, 90), (214, 120, 46), (142, 62, 86))):
        out[..., k] = np.interp(d, (0, 0.5, 1.0), (a, b, c))
    return out * grain()


def shape(stage: Stage, pts, color=DARK, alpha: float = 1.0) -> None:
    """A cut silhouette, flat against the screen."""
    stage.sheet(pts, color, shadow=0, drop=2, edge=0, alpha=alpha, texture=0.6)


def land(stage: Stage, t: float, gone: float) -> None:
    """Far hills and the ground, sliding left as the elephant walks."""
    for base, amp, step, speed, color in ((1360, 90, 430, 0.35, FAR), (1500, 0, 90, 1.0, DARK)):
        if color == FAR:
            pts = [(-500, 2400)] + [(x, base - amp * math.sin((x + gone * speed) / 190) - 40 * math.sin((x + gone * speed) / 77)) for x in range(-500, 1801, 50)] + [(1800, 2400)]
            shape(stage, pts, FAR, 0.75)
            continue
        shape(stage, [(-500, base - 8), (1800, base - 8), (1800, 2600), (-500, 2600)])
        for i in range(26):
            x = (i * step - gone * speed) % 2300 - 500
            lean = 6 * math.sin(t * 2.3 + i)
            for dx in (-12, 0, 13):
                stage.line([(x + dx, base), (x + dx * 2 + lean, base - 34 - (i % 3) * 8)], DARK, 6)


def tree(stage: Stage, x: float, y: float, s: float, t: float) -> None:
    """A small round tree."""
    sway = 4 * math.sin(t * 2.1 + x)
    stage.line([(x, y + 8), (x + sway * 0.3, y - 62 * s)], DARK, 13 * s)
    for dx, dy, r in ((-22, -76, 32), (20, -80, 30), (0, -108, 34)):
        shape(stage, oval(x + dx * s + sway, y + dy * s, r * s, r * s))


def hill(stage: Stage, t: float, dip: float, up: float, awake: float, walked: float, s: float = 1.0, base=(660.0, 1500.0), flip: float = 1.0, trees: bool = True):
    """The elephant, at rest or standing; returns a function that places a point of its body on the stage."""
    lift = 140 * up
    bob = 10 * abs(math.sin(walked / 55)) * up

    def at(p):
        x, y = p
        dx, dy = x - 660, y - 1500
        a = -0.055 * dip
        dx, dy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        dy *= 1 - 0.07 * dip
        return (base[0] + s * flip * dx, base[1] + s * (dy - lift - bob))

    if up > 0.02:
        for k, x in enumerate((548, 634, 728, 806)):
            phase = walked / 55 + (0, math.pi, math.pi * 0.5, math.pi * 1.5)[k]
            swing = 34 * math.sin(phase) * up
            foot = max(0.0, math.cos(phase)) * 30 * up
            top = at((x, 1440))
            bottom = (base[0] + s * flip * (x - 660 + swing), base[1] - s * foot)
            shape(stage, [(top[0] - 40 * s, top[1]), (top[0] + 40 * s, top[1]), (bottom[0] + 36 * s, bottom[1] + 4), (bottom[0] - 36 * s, bottom[1] + 4)])
    shape(stage, spline([at(p) for p in BODY], steps=8))
    tail = [at((545, 1222)), at((474, 1189))]
    stage.line(tail, DARK, 30 * s)
    if trees:
        for x, y, k in ((655, 962, 1.0), (752, 945, 0.72)):
            px, py = at((x, y))
            tree(stage, px, py, k * s, t)
    if awake > 0:
        o = min(1.0, awake)
        ex, ey = at((934, 1112))
        shape(stage, oval(ex, ey, 30 * s, 24 * s * o), CREAM)
        blink = 0.1 if (t % 3.1) > 2.98 else 1.0
        stage.flat(oval(ex - 7 * s * flip, ey + 3, 13 * s, 15 * s * o * blink), DARK)
        stage.line(spline([at(p) for p in ((858, 1062), (812, 1110), (806, 1200), (846, 1262), (888, 1246))], closed=False), CREAM, 9 * s, o)
        stage.line(spline([at(p) for p in ((936, 1254), (968, 1318), (1012, 1326))], closed=False), CREAM, 17 * s, o)
    return at


def walker(stage: Stage, t: float, x: float, y: float, lean: float, bow: float, sit: float, awe: float) -> None:
    """The walker, feet (or seat) at `(x, y)`: `lean` tips the body, `bow` folds it, `sit` seats it."""
    hip = (x + lean * 40, y - mix(150.0, 8.0, sit))
    a = lean * 0.5 + bow * 1.15
    neck = (hip[0] + 120 * math.sin(a), hip[1] - 120 * math.cos(a))
    head = (neck[0] + 58 * math.sin(a * 1.15), neck[1] - 58 * math.cos(a * 1.15))
    for side in (-1, 1):
        stand = [hip, (x + side * 20 + lean * 16, y - 78), (x + side * 26, y)]
        hang = [hip, (hip[0] + 62 + side * 14, hip[1] + 6), (hip[0] + 70 + side * 20 + 16 * math.sin(t * 2.6 + side), hip[1] + 92)]
        knee = mix(stand[1], hang[1], sit)
        foot = mix(stand[2], hang[2], sit)
        stage.line([hip, knee, foot], DARK, 23)
        stage.line([foot, (foot[0] + 26, foot[1] + 2)], DARK, 19)
    stage.line([hip, neck], DARK, 50)
    shape(stage, oval(hip[0], hip[1], 33, 28))
    wave = [(neck[0] - 26 * k, neck[1] + 4 + 9 * k + 17 * math.sin(t * 8 - k * 1.1) * k / 3) for k in range(5)]
    stage.line(spline(wave, closed=False), RED, 24)
    shape(stage, oval(head[0], head[1], 42, 45))
    shape(stage, [(head[0] + 30, head[1] - 10), (head[0] + 74, head[1] + 10), (head[0] + 28, head[1] + 20)])
    shape(stage, oval(head[0] - 26, head[1] - 40, 23, 23))
    stage.flat(oval(head[0] + 17, head[1] - 8, 8 + 6 * awe, 9 + 8 * awe), CREAM)
    stage.flat(oval(head[0] + 19, head[1] - 7, 4, 5), DARK)
    if awe > 0.3:
        stage.flat(oval(head[0] + 24, head[1] + 24, 8, 11 * awe), CREAM)
    tilt = lean * 0.9 + 0.035 * math.sin(t * 5) * (1 - sit)
    hand = (mix(neck[0] + 34, hip[0] + 40, sit), mix(neck[1] + 66, hip[1] - 30, sit))
    stage.line([neck, (neck[0] - 26, neck[1] + 70), hand], DARK, 18)
    half = mix(190.0, 140.0, sit)
    ends = [(hand[0] + k * half * math.cos(tilt), hand[1] + k * half * math.sin(tilt) + 16) for k in (-1, -0.5, 0, 0.5, 1)]
    ends = [(px, py - 16 + 16 * ((k - 2) / 2) ** 2) for k, (px, py) in enumerate(ends)]
    stage.line(spline(ends, closed=False), DARK, 10)
    shape(stage, oval(hand[0], hand[1], 14, 14))


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    stage = Stage()
    wake = at["hills"] + 1.5
    stand = at["oh"] + 0.8
    up = span(t, stand, 1.1)
    walked = 170 * max(0.0, t - stand - 0.8)
    home = span(t, at["wobbles"] - 0.3, 1.6)
    zoom = mix(1.12, 1.02, span(t, wake - 0.3, 0.8))
    zoom = mix(zoom, 0.86, home)
    stage.zoom = zoom
    stage.eye = np.array((mix(mix(545.0, 580.0, span(t, wake - 0.3, 0.8)), 700.0, home), mix(965.0, 940.0, home)))
    stage.c = screen().copy()
    land(stage, t, walked)
    bow = math.sin(math.pi * min(1.0, max(0.0, (t - at["bows"] + 1.5) / 1.3)))
    dip = math.sin(math.pi * min(1.0, max(0.0, (t - at["bows"] + 0.1) / 1.3)))
    dip += 0.5 * math.sin(math.pi * min(1.0, max(0.0, (t - at["hills"] - 0.1) / 1.0)))
    awake = span(t, wake, 0.25)
    place = hill(stage, t, dip, up, awake, walked)
    tail = place((478, 1190))
    awe = span(t, wake + 0.3, 0.2) * (1 - span(t, stand + 1.6, 0.6))

    loose = span(t, stand + 0.25, 0.45)
    post_top = (70.0, 1205.0)
    wobble = 36 + 40 * max(0.0, 1 - abs(t - at["hills"] - 0.3) / 0.8)
    sway = math.sin(t * 3.4) + 0.4 * math.sin(t * 8.1)
    seat_x = 250.0 + 20 * math.sin(t * 2.0)
    # The post stays in the ground, and is left behind.
    stage.line([(post_top[0] - walked, 1500), (post_top[0] - walked, post_top[1])], DARK, 30)
    def rope_y(x: float) -> float:
        u = (x - post_top[0]) / (tail[0] - post_top[0])
        return mix(post_top[1], tail[1], u) + 52 * math.sin(math.pi * u) + wobble * sway * math.sin(2 * math.pi * u + t * 2) * math.sin(math.pi * u)

    x = mix(215.0, 300.0, span(t, at["hills"] - 0.6, 1.4))
    feet = rope_y(x) - 6
    fall = span(t, stand + 0.3, 0.55)
    swing = 34 * math.sin(t * 2.3) * fall
    seat = (mix(x, seat_x, fall) + swing, mix(feet, 1345.0, fall) - 90 * math.sin(math.pi * fall))
    if loose <= 0:
        stage.line([(k, rope_y(k)) for k in np.linspace(post_top[0], tail[0], 40)], DARK, 11)
    else:
        for end, hang in ((-56, 0.62), (56, 0.8)):
            low = mix((x + end, rope_y(x)), (seat[0] + end, seat[1] + 12), loose)
            mid = ((tail[0] + low[0]) / 2 + end * 0.2, mix(tail[1], low[1], mix(0.5, hang, loose)))
            stage.line(spline([tail, mid, low], closed=False), DARK, 10)
        stage.line([(seat[0] - 60, seat[1] + 12), (seat[0] + 60, seat[1] + 12)], DARK, 13, loose)
    stage.line([tail, (tail[0] - 14, tail[1] + 46)], DARK, 9)
    shape(stage, oval(tail[0] - 18, tail[1] + 62, 15, 24, turn=18))
    lean = 0.17 * sway * (1 - 0.75 * awe) * (1 - fall) - 0.06 * fall
    walker(stage, t, seat[0], seat[1], lean, bow * (1 - fall), span(t, stand + 0.5, 0.5), awe)

    if home > 0:
        cx = mix(1750.0, 1225.0, span(t, at["wobbles"], 2.2))
        trot = max(0.0, at["wobbles"] + 2.2 - t) * 300
        hill(stage, t + 1.3, 0.0, 0.75, 1.0, trot, s=0.48, base=(cx, 1500.0), flip=-1.0, trees=False)
    if t >= at["open"] - 0.1:
        u = spring((t - at["open"] + 0.1) / 0.5)
        ex, ey = stage.eye
        tag(stage, ex - 60 / zoom, ey + (1530 - 960) / zoom, "moody.tools", 60 / zoom * min(1.08, max(0.1, u)), min(1.0, u * 2), DARK, CREAM)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def tailrope(ctx: Ctx, el: Element) -> None:
    """V116's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"tailrope": tailrope}
