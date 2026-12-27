# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V101's one kind, `fists`: the lengths of the months walked over the knuckles of two fists, in cut paper.

Two fists side by side, backs up, are a chain of hills: seen from their owner's side, the knuckles make the skyline and
the backs of the hands run down to the sleeves. A small walker with a sack of days starts on a little finger and crosses
one month at a time, every hill a month of 31 days and every valley a shorter one. February's valley is cut deeper and
the walker is drawn behind the hands, so there only the hat shows. Between the two first-finger knuckles the skyline
hardly dips, which is why July and August are both long. Each month's label stays on the hand once the walker has
reached it, so the finished picture is the whole rule: seven on hills, five in valleys, one knuckle left over. The
paper shapes and their shadows are `dragon.py`'s `Stage`; the lettering is `cleo.py`'s.
"""

import math
import sys
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from cleo import box, tag, write  # noqa: E402
from dragon import H, W, Stage, ease, mix, oval, spline, spring, tube  # noqa: E402

CREAM, INK, RED, GOLD = (248, 236, 208), (42, 30, 46), (216, 68, 52), (244, 186, 62)
SKIN, SKIN_DARK, SKIN_LIGHT = (190, 120, 84), (146, 84, 62), (214, 148, 106)
SLEEVE, SLEEVE_DARK, TEAL = (46, 116, 120), (34, 88, 96), (70, 150, 146)

HILL, VALLEY, DEEP = 930.0, 992.0, 1012.0
# The skyline of both fists, left to right: the outer edge, knuckles, and valleys.
RIDGE = (
    (62, 1050), (125, HILL), (178.5, DEEP), (232, HILL), (285.5, VALLEY), (339, HILL), (392.5, VALLEY), (446, HILL),
    (508, 946), (570, HILL), (623.5, VALLEY), (677, HILL), (730.5, VALLEY), (784, HILL), (837.5, VALLEY), (891, 966), (948, 1050),
)
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
DAYS = ("31", "28/29", "31", "30", "31", "30", "31", "31", "30", "31", "30", "31")
AT = (125, 178.5, 232, 285.5, 339, 392.5, 446, 570, 623.5, 677, 730.5, 784)


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


def ridge(x: float) -> float:
    """The height of the skyline at `x`: a round dome on every knuckle and a shallow notch between two."""
    for (x0, y0), (x1, y1) in zip(RIDGE, RIDGE[1:]):
        if x0 <= x <= x1:
            high, low = min(y0, y1), max(y0, y1)
            u = (x - x0) / (x1 - x0)
            near = 1 - u if y0 < y1 else u
            return low - (low - high) * math.sin(max(0.0, near) * math.pi / 2) ** 0.7
    return 1050.0


def skyline(x0: float, x1: float) -> list[tuple[float, float]]:
    """The skyline between two places, as points."""
    return [(float(x), ridge(float(x))) for x in np.linspace(x0, x1, 260)]


def sky(stage: Stage, t: float) -> None:
    """Evening in bands of paper, a sun, drifting clouds, and far hills that echo the knuckles."""
    for y, color in ((-700, (44, 46, 96)), (380, (72, 62, 116)), (640, (134, 84, 126)), (840, (214, 122, 114)), (1040, (244, 168, 116))):
        stage.sheet([(-900, y), (W + 900, y + 26), (W + 900, H + 700), (-900, H + 700)], color, shadow=0.12, drop=8)
    for k in range(26):
        x, y = (k * 397) % 1150 - 30, (k * 131) % 560
        stage.flat(oval(x, y, 4, 4, n=8), CREAM, 0.35 + 0.35 * math.sin(t * 2 + k))
    stage.sheet(oval(880, 660, 62, 62), GOLD, shadow=0.1, drop=4)
    for x, y, s, speed in ((170, 700, 1.0, 14), (640, 570, 0.7, 9), (-260, 850, 0.8, 18)):
        x += t * speed
        stage.sheet(spline([(x - 110 * s, y + 20 * s), (x - 60 * s, y - 20 * s), (x, y - 34 * s), (x + 60 * s, y - 14 * s), (x + 115 * s, y + 20 * s)]), (236, 196, 180), drop=8)
    far = [(x, 1085 - 75 * abs(math.sin(x / 105 + 0.7)) - 20 * math.sin(x / 260)) for x in range(-900, W + 901, 30)]
    stage.sheet([*far, (W + 900, H + 700), (-900, H + 700)], (104, 74, 110), drop=12)
    near = [(x, 1210 - 60 * abs(math.sin(x / 150 + 2.0))) for x in range(-900, W + 901, 30)]
    stage.sheet([*near, (W + 900, H + 700), (-900, H + 700)], (72, 58, 94), drop=12)


def fist(stage: Stage, right: bool) -> None:
    """One closed fist seen from behind it: four round knuckles in one line, the back of the hand, and the folded thumb.

    The fingers are rolled in and out of sight, so nothing but a shallow notch parts one knuckle from the next; a long
    cleft there reads as separate fingers. The thumb lies along the inner side with its nail up.
    """
    # The right fist is the left one mirrored about the middle of the pair, with its own skyline.
    def m(points):
        return [(1012 - x, y) for x, y in points] if right else points

    edge = skyline(502, 948) if right else skyline(62, 510)
    inner = [(516, 1076), (522, 1150), (500, 1220), (450, 1275), (432, 1330)]
    outer = [(176, 1330), (158, 1272), (84, 1212), (52, 1130), (56, 1076)]
    outline = [*edge, *m(outer)[::-1], *m(inner)[::-1]] if right else [*edge, *inner, *outer]
    stage.sheet(m([(172, 1320), (436, 1320), (450, 1500), (420, 2500), (-140, 2500), (120, 1500)]), SLEEVE, drop=22)
    stage.sheet(outline, SKIN, drop=20)
    valleys = (623.5, 730.5, 837.5) if right else (178.5, 285.5, 392.5)
    knuckles = (570, 677, 784, 891) if right else AT[:7:2]
    wrist = 708 if right else 304
    for x in valleys:
        stage.line([(x, ridge(x) + 2), (x + (wrist - x) * 0.02, ridge(x) + 20)], SKIN_DARK, 6, 0.8)
    for x in knuckles:
        top = ridge(x)
        stage.flat(oval(x, top + 30, 35, 24), SKIN_LIGHT, 0.85)
        stage.line(oval(x, top + 34, 40, 30, a0=25, a1=155), SKIN_DARK, 6, 0.7)
        stage.line(oval(x, top + 22, 16, 9, a0=30, a1=150), SKIN_DARK, 3, 0.5)
        cord, _, _ = tube([(x + (wrist - x) * 0.14, top + 96), (wrist + (x - wrist) * 0.45, 1190), (wrist + (x - wrist) * 0.25, 1270)], (8, 10, 4))
        stage.flat(cord, SKIN_LIGHT, 0.3)
    thumb, _, _ = tube(m([(430, 1300), (480, 1240), (506, 1170), (503, 1108)]), (40, 34, 29, 22))
    stage.sheet(thumb, SKIN_LIGHT if right else SKIN, drop=8)
    stage.line([*thumb, thumb[0]], SKIN_DARK, 4, 0.6)
    nail = m([(503, 1118)])[0]
    stage.flat(oval(nail[0], nail[1], 13, 21), (236, 190, 168))
    stage.line(oval(nail[0], nail[1], 13, 21), SKIN_DARK, 3, 0.55)
    stage.line(m([(490, 1196), (522, 1204)]), SKIN_DARK, 4, 0.5)
    stage.line(m([(200, 1262), (400, 1262)]), SKIN_DARK, 4, 0.3)
    stage.sheet(m([(168, 1290), (440, 1290), (452, 1366), (160, 1370)]), TEAL, drop=10)
    for k in range(9):
        x = m([(190 + 29 * k, 0)])[0][0]
        stage.line([(x, 1302), (x + 2, 1356)], SLEEVE_DARK, 8)


def walker(stage: Stage, x: float, y: float, t: float, step: float, face: float, glad: bool, look=(1.0, 0.0), s=1.0) -> None:
    """The walker, feet at `(x, y)`: a sack of days, a wide red hat, and a face. `step` swings the legs."""

    def at(pairs):
        p = np.asarray(pairs, np.float64)
        return p * (face * s, s) + (x, y)

    swing = 13 * math.sin(step)
    for side, shade in ((-1, (52, 40, 62)), (1, INK)):
        stage.line(at([(side * 9, -48), (side * 11 + side * swing, -6)]), shade, 11 * s)
        stage.sheet(at(oval(side * 11 + side * swing + 7, -5, 14, 8)), shade, drop=2)
    bob = -4 * abs(math.sin(step)) + 1.5 * math.sin(t * 3)
    sack = spline(at([(-70, -108 + bob), (-48, -136 + bob), (-24, -126 + bob), (-10, -76 + bob), (-26, -44 + bob), (-66, -46 + bob), (-84, -76 + bob)]))
    stage.sheet(sack, GOLD, drop=7)
    stage.line(at([(-50, -132 + bob), (-30, -124 + bob)]), (150, 100, 50), 7 * s)
    write(stage, x - 47 * face * s, y + (bob - 82) * s, "365", 25 * s, INK)
    stage.sheet(at([(-18, -100 + bob), (18, -100 + bob), (28, -40 + bob), (-28, -40 + bob)]), RED, drop=6)
    stage.line(at([(-10, -96 + bob), (-30, -112 + bob)]), INK, 5 * s)
    hand = at([(28, -70 + bob)])[0]
    stage.line(at([(10, -88 + bob), (28, -70 + bob)]), CREAM, 9 * s)
    stage.flat(oval(hand[0], hand[1], 8 * s, 8 * s, n=12), SKIN_LIGHT)
    stage.sheet(at(oval(4, -122 + bob, 30, 28)), (232, 170, 128), drop=4)
    blink = 0.15 if (t % 2.7) > 2.58 else 1.0
    for ex in (4, 23):
        stage.flat(at(oval(ex, -124 + bob, 7.5, 9 * blink, n=16)), (255, 252, 244))
        stage.flat(at(oval(ex + 2.5 * look[0], -123 + bob + 3 * look[1], 4.5, 5.5 * blink, n=12)), INK)
    stage.flat(at(oval(-4, -111 + bob, 7, 4, n=12)), RED, 0.5)
    if glad:
        stage.line(at(oval(15, -111 + bob, 9, 7, a0=20, a1=160)), INK, 4 * s)
    else:
        stage.flat(at(oval(15, -106 + bob, 4.5, 5.5, n=12)), INK)
    stage.sheet(spline(at([(-26, -142 + bob), (-18, -170 + bob), (6, -180 + bob), (28, -168 + bob), (34, -142 + bob)])), RED, drop=5)
    stage.sheet(at(oval(5, -142 + bob, 52, 10)), RED, drop=4)
    stage.line(at([(-20, -150 + bob), (30, -150 + bob)]), GOLD, 7 * s)


# Where the walker goes: (cue, month reached). Each hop ends on its word.
ROUTE = (("feb", 1), ("march", 2), ("april2", 3), ("may", 4), ("june", 5), ("july", 6), ("august", 7),
         ("down", 8), ("up", 9), ("down2", 10), ("up2", 11), ("so_land", 3), ("birthday", 4))


def sunken(stage: Stage, x: float, y: float, t: float, alpha: float) -> None:
    """All that February leaves of the walker: the hat in the valley and two eyes under its brim."""
    stage.sheet(oval(x + 4, y - 122, 30, 26), (232, 170, 128), alpha=alpha, drop=4)
    blink = 0.15 if (t % 0.9) > 0.8 else 1.0
    for ex in (-6, 15):
        stage.flat(oval(x + ex, y - 123, 7.5, 9 * blink, n=16), (255, 252, 244), alpha)
        stage.flat(oval(x + ex + 1, y - 126, 4.5, 5 * blink, n=12), INK, alpha)
    stage.sheet(spline([(x - 28, y - 142), (x - 20, y - 172), (x + 4, y - 184), (x + 28, y - 170), (x + 36, y - 142)]), RED, alpha=alpha, drop=5)
    stage.sheet(oval(x + 4, y - 142, 54, 11, turn=-6), RED, alpha=alpha, drop=6)
    stage.line([(x - 21, y - 151), (x + 30, y - 154)], GOLD, 7, alpha)


def journey(t: float, at: dict) -> tuple[float, float, float, float, float]:
    """The walker's place at `t`: x, feet, leg phase, facing, and how far sunk into February."""
    here, x, y, step, face = 0, AT[0], ridge(AT[0]) + 4, 0.0, 1.0
    for cue, month in ROUTE:
        long = {"so_land": 0.75, "august": 0.9, "feb": 0.45}.get(cue, 0.34)
        start = at[cue] - long + 0.12
        if t < start:
            break
        u = min(1.0, (t - start) / long)
        x0, x1 = AT[here], AT[month]
        x = mix(x0, x1, u)
        # July to August is walked, not jumped: there is nothing to jump over.
        lift = 0 if cue == "august" else {"so_land": 40, "birthday": 90}.get(cue, 70)
        y = mix(ridge(x0), ridge(x1), u) - lift * math.sin(math.pi * u) if cue != "august" else ridge(x)
        y += 4
        step = u * math.pi * (6 if cue == "august" else 1)
        face = 1.0 if x1 >= x0 or u >= 1 else -1.0
        here = month
    if t < 1.2:
        u = min(1.0, t / 1.2)
        x = mix(102, AT[0], u)
        y = ridge(x) + 4 - 30 * abs(math.sin(u * math.pi * 3))
        step = u * math.pi * 3
    sunk = span(t, at["sinks"] - 0.1, 0.4) * (1 - span(t, at["march"] - 0.3, 0.2))
    return x, y + 92 * sunk, step if 0 < step % (math.pi * 6) else 0.0, face, sunk


def labels(stage: Stage, t: float, at: dict) -> None:
    """Each month's name and days, set on the hand under its knuckle or valley once the walker is there."""
    cues = ("jan", "feb", "march", "april2", "may", "june", "july", "august", "down", "up", "down2", "up2")
    for i, cue in enumerate(cues):
        if t < at[cue]:
            continue
        hill = DAYS[i] == "31"
        u = spring((t - at[cue]) / 0.5)
        x, y = AT[i], (1040 if hill else (1178 if i != 1 else 1200))
        pop = min(1.12, u)
        pop *= 1 + 0.18 * span(t, at["tell"] + 0.4, 0.5)
        if i == 3:
            pop *= 1 + 0.45 * span(t, at["so_land"], 0.3) * (1 - span(t, at["birthday"] - 0.5, 0.3))
        half, tall = 40 * pop, 42 * pop
        color = CREAM if hill else (168, 214, 224)
        if not hill:
            stage.line([(x, ridge(x) + 110 * (i == 1) + 6), (x, y - tall)], color, 4, 0.8)
        box(stage, x - half, y - tall, x + half, y + tall, color, drop=8)
        write(stage, x, y - 19 * pop, MONTHS[i], 25 * pop, INK)
        write(stage, x, y + 14 * pop, DAYS[i], (25 if i == 1 else 42) * pop, RED if hill else INK)


def camera(t: float, at: dict) -> tuple[float, float, float]:
    """The zoom and the point in the middle of the screen: close on the walker, out to the two hands, and in again."""
    keys = ((0.0, 2.7, 150, 850), (1.15, 2.6, 160, 855), (2.5, 1.02, 458, 950), (at["hill"] - 0.3, 1.06, 462, 950), (at["hill"] + 0.2, 1.5, 325, 940),
            (at["jan"] - 0.3, 1.55, 320, 940),
            (at["jan"] + 0.3, 1.9, 250, 960), (at["march"] - 0.3, 2.15, 215, 990), (at["march"] + 0.4, 1.5, 340, 970),
            (at["from"], 1.5, 370, 970), (at["from"] + 0.7, 1.75, 508, 950), (at["then"] - 0.2, 1.75, 520, 950),
            (at["then"] + 0.4, 1.45, 670, 980), (at["so"], 1.45, 680, 980), (at["so_land"] + 0.1, 1.9, 300, 915),
            (at["birthday"] - 0.6, 1.95, 300, 915), (at["birthday"] + 0.2, 1.65, 360, 930), (at["tell"] - 0.1, 1.65, 370, 930),
            (at["tell"] + 1.0, 1.08, 505, 960))
    zoom, x, y = keys[0][1:]
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if t >= t0:
            u = span(t, t0, max(0.01, t1 - t0))
            zoom, x, y = (mix(p, q, u) for p, q in zip(a, b))
    return zoom, x, y


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    stage = Stage()
    zoom, ex, ey = camera(t, at)
    if t < at["jan"] - 1.0:
        # Zoom and aim ease apart on the way out, which would carry the walker's sack over the left edge.
        ex = min(ex, AT[0] - 42 - 84 * min(1.5, max(1.0, 1.6 / zoom)) + 505 / zoom)
    stage.zoom, stage.eye = zoom, np.array((ex, ey))
    sky(stage, t)
    x, y, step, face, sunk = journey(t, at)
    look = (1.0, 0.0)
    if t < at["two"]:
        look = (0.0, 0.0) if t < at["ask"] else (0.0, 1.0)
    glad = not (sunk > 0.2 or at["from"] <= t < at["august"])
    party = span(t, at["birthday"] + 0.1, 0.4)
    # The fists start apart and knock together on "side", which the eye under each drawing moves.
    gap = 42 * (1 - span(t, at["side"] - 0.12, 0.24))
    hop = 55 * max(0.0, math.sin(math.pi * (t - at["start"]) / 0.45)) if 0 <= t - at["start"] < 0.45 else 0.0
    if t > at["open"]:
        hop = 34 * abs(math.sin((t - at["open"]) * 5.5))
    stage.eye = np.array((ex + gap, ey))
    # Larger while the camera holds both fists, so the walker does not shrink to a speck.
    size = mix(min(1.5, max(1.0, 1.6 / zoom)), 1.0, span(t, at["jan"] - 0.4, 0.6))
    walker(stage, x, y - hop, t, step, face, glad, look, size)
    fist(stage, False)
    stage.eye = np.array((ex - gap, ey))
    fist(stage, True)
    stage.eye = np.array((ex, ey))
    labels(stage, t, at)
    if sunk > 0.6:
        sunken(stage, x, y, t, span(sunk, 0.6, 0.4))
    if at["start"] - 0.1 <= t < at["jan"]:
        a = span(t, at["start"] - 0.1, 0.3)
        bob = 10 * math.sin(t * 7)
        tag(stage, 125, 1090 + bob, "start", 34, a, INK, CREAM)
        stage.sheet([(108, 1064 + bob), (125, 1040 + bob), (142, 1064 + bob)], INK, alpha=a, drop=3)
    for when, x0, y0, text, color in (("hill", 339, 790, "31", CREAM), ("valley", 285.5, 1150, "fewer", (168, 214, 224))):
        if at[when] - 0.1 <= t < at["jan"] - 0.2:
            u = spring((t - at[when] + 0.1) / 0.5)
            if when == "hill":
                stage.line([(x0, y0 + 40), (x0, ridge(x0) - 6)], INK, 9)
                stage.sheet([(x0 - 20, ridge(x0) - 30), (x0 + 20, ridge(x0) - 30), (x0, ridge(x0) - 4)], INK, drop=3)
            else:
                stage.line([(x0, y0 - 40), (x0, ridge(x0) + 8)], INK, 9)
                stage.sheet([(x0 - 20, ridge(x0) + 34), (x0 + 20, ridge(x0) + 34), (x0, ridge(x0) + 6)], INK, drop=3)
            tag(stage, x0, y0, text, (70 if when == "hill" else 52) * min(1.1, max(0.25, u)), min(1.0, u * 2), color, RED if when == "hill" else INK)
    if party > 0:
        cx, cy = AT[6], ridge(AT[6]) - 2 - 260 * (1 - spring((t - at["birthday"] - 0.1) / 0.6))
        box(stage, cx - 27, cy - 34, cx + 27, cy, (238, 134, 128), drop=6)
        stage.sheet(oval(cx, cy - 34, 30, 10), CREAM, drop=3)
        box(stage, cx - 4, cy - 66, cx + 4, cy - 38, TEAL, drop=2)
        f = 1 + 0.2 * math.sin(t * 17)
        stage.sheet(spline([(cx, cy - 66), (cx + 9, cy - 76), (cx, cy - 70 - 24 * f), (cx - 9, cy - 76)]), GOLD, shadow=0, drop=1)
    if t >= at["open"] - 0.1:
        u = spring((t - at["open"] + 0.1) / 0.5)
        tag(stage, 505, 650, "moody.tools", 66 * min(1.08, u), min(1.0, u * 2), INK, CREAM)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def fists(ctx: Ctx, el: Element) -> None:
    """V101's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    at["so_land"] = at["so"] + 0.75
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"fists": fists}
