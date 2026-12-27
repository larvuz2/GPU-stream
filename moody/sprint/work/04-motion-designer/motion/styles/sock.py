# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V132's one kind, `summit`: a climber, the washing that flies at him, and the garden behind the peak.

The paper is V87's (`Stage`, loaded from `dragon.py` beside this file). Every set before the turn is seen from the
near side of the mountain, where the only trace of the far side is a thread of smoke and washing that comes down the
wind. `draw` picks the set from the time in seconds; the `TURN` swings the card round to the garden.
"""

import importlib.util
import math
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_SPEC = importlib.util.spec_from_file_location("v87_paper", Path(__file__).with_name("dragon.py"))
_P = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_P)
Stage, ease, spring, mix, spline, tube, oval, place = (
    _P.Stage, _P.ease, _P.spring, _P.mix, _P.spline, _P.tube, _P.oval, _P.place,
)

W, H = 1080, 1920
SNOW = (238, 240, 246)
SNOW_SHADE = (176, 190, 226)
ICE = (128, 166, 212)
ICE_DARK = (82, 112, 170)
PARKA = (226, 146, 44)
PARKA_DARK = (172, 96, 40)
TROUSERS = (70, 62, 104)
BOOT = (58, 38, 48)
SKIN = (232, 166, 128)
NOSE = (222, 118, 108)
BEARD = (112, 72, 58)
RED = (208, 46, 62)
RED_DARK = (148, 26, 52)
CREAM = (246, 236, 214)
FUR = (222, 206, 180)
INK = (40, 28, 48)
ROPE = (228, 196, 128)
GRASS = (130, 176, 82)
GRASS_DARK = (86, 134, 74)
DRESS = (92, 108, 170)
APRON = (244, 226, 196)
WOOD = (146, 96, 66)

# Seconds: each piece of washing arrives, the flag is planted and taken, and the card turns.
SOCK, SECOND, SHIRT, PANTS, SHEET, TOP, TAKE, TURN = 0.45, 3.3, 5.6, 8.2, 11.0, 13.4, 15.5, 17.0
TEA = 20.1


def span(t: float, start: float, length: float) -> float:
    """0 before `start`, 1 after `start + length`, eased between."""
    return ease((t - start) / length)


def bump(t: float, start: float, length: float) -> float:
    """A rise and fall between `start` and `start + length`, else 0."""
    u = (t - start) / length
    return math.sin(u * math.pi) if 0 < u < 1 else 0.0


# ---- the washing -----------------------------------------------------------------------------------------------


def sock(stage: Stage, x: float, y: float, s: float, turn: float, t: float, color=RED) -> None:
    """A wet sock with a ribbed cuff, a darned heel, and a floppy foot."""
    flop = 10 * math.sin(t * 9)
    body = spline([(-42, -110), (42, -112), (40, -20), (52, 34), (112 + flop, 56 + flop), (104 + flop, 108 + flop), (40, 112), (-30, 78), (-46, 10)], steps=8)
    stage.sheet(place(body, (x, y), turn, s, s), color, 0.35, 10, 0.3)
    stage.sheet(place([(-46, -128), (46, -130), (44, -92), (-44, -90)], (x, y), turn, s, s), CREAM, 0.2, 5, 0.2)
    for k in range(5):
        stage.line(place([(-32 + 16 * k, -126), (-31 + 16 * k, -94)], (x, y), turn, s, s), (206, 182, 160), 5 * s)
    stage.sheet(place(oval(-20, 62, 30, 25), (x, y), turn, s, s), RED_DARK, 0.0, 1, 0.0)
    stage.sheet(place(oval(92 + flop, 82 + flop, 22, 28), (x, y), turn, s, s), RED_DARK, 0.0, 1, 0.0)


def shirt(stage: Stage, x: float, y: float, s: float, turn: float, t: float, hug: float = 0.0) -> None:
    """A striped shirt; `hug` from 0 to 1 brings its sleeves together round whatever it lands on."""
    ripple = 8 * math.sin(t * 8)
    for side in (-1, 1):
        end = (mix(side * 230, -side * 60, hug), mix(-30 + side * ripple * 3, 30 + side * 22, hug))
        mid = (mix(side * 160, side * 170, hug), mix(-70, -20, hug))
        arm = tube([(side * 70, -80), mid, end], [46, 36, 28])[0]
        stage.sheet(place(arm, (x, y), turn, s, s), (80, 156, 150), 0.3, 8, 0.25)
        stage.sheet(place(oval(end[0], end[1], 30, 27), (x, y), turn, s, s), CREAM, 0.2, 4)
    body = spline([(-92, -112), (-34, -128), (0, -98), (34, -128), (92, -112), (96 + ripple, 120), (0, 138 - ripple), (-96 - ripple, 122)], steps=6)
    stage.sheet(place(body, (x, y), turn, s, s), (80, 156, 150), 0.35, 10, 0.3)
    for k in range(4):
        stage.line(place([(-84, -56 + 48 * k), (0, -48 + 48 * k + ripple * 0.5), (84, -56 + 48 * k)], (x, y), turn, s, s), CREAM, 12 * s)
    for k in range(3):
        stage.flat(place(oval(0, -74 + 50 * k, 9, 9), (x, y), turn, s, s), INK)


def pants(stage: Stage, x: float, y: float, s: float, turn: float, t: float, full: float = 1.0) -> None:
    """Long underpants, legs ballooning with the wind."""
    pink = (232, 150, 150)
    for side, phase in ((-1, 0.0), (1, 1.6)):
        wave = 26 * math.sin(t * 8 + phase)
        leg = tube([(side * 46, -60), (side * 84 - 40 * full, 90 + wave * 0.4), (side * 100 - 150 * full, 230 + wave)], [62, 58 + 22 * full, 34])[0]
        stage.sheet(place(leg, (x, y), turn, s, s), pink, 0.35, 10, 0.3)
        stage.sheet(place(oval(side * 100 - 150 * full, 230 + wave, 40, 20, 30), (x, y), turn, s, s), CREAM, 0.2, 4)
    top = spline([(-108, -128), (108, -130), (104, -40), (0, 8), (-104, -38)], steps=8)
    stage.sheet(place(top, (x, y), turn, s, s), pink, 0.25, 8, 0.3)
    stage.line(place([(-102, -108), (102, -110)], (x, y), turn, s, s), CREAM, 24 * s)
    for k in (-1, 1):
        stage.flat(place(oval(k * 22, -76, 8, 8), (x, y), turn, s, s), INK)


def bedsheet(stage: Stage, x: float, y: float, w: float, h: float, t: float, color=(250, 244, 226), hood: float = 0.0) -> None:
    """A bed sheet with a blue hem and a rippling lower edge."""
    xs = np.linspace(-1, 1, 36)
    crown = hood * np.sqrt(np.clip(1 - (xs / 0.5) ** 2, 0, 1))
    top = np.stack([x + xs * w * 0.42, y - h / 2 + (xs**2) * h * 0.16 + 10 * np.sin(xs * 5 + t * 6) - crown], 1)
    low = np.stack([x + xs * w / 2, y + h / 2 + 34 * np.sin(xs * 8 - t * 7)], 1)[::-1]
    stage.sheet(np.vstack([top, low]), color, 0.45, 20, 0.35)
    stage.line(low + (0, -30), (112, 140, 204), 14)
    for k in (-0.55, 0.05, 0.6):
        fold = [(x + k * w * 0.3, y - h * 0.38), (x + k * w * 0.42 + 14 * math.sin(t * 5 + k * 7), y), (x + k * w * 0.46, y + h * 0.4)]
        stage.line(spline(fold, closed=False), (212, 204, 208), 16, 0.8)


# ---- the people ------------------------------------------------------------------------------------------------


def mitten(stage: Stage, p, s: float, side: int, color=RED_DARK) -> None:
    """A mitten with its thumb."""
    stage.sheet(oval(p[0], p[1], 34 * s, 40 * s, side * 20), color, 0.3, 6, 0.3)
    stage.sheet(oval(p[0] - side * 30 * s, p[1] + 6 * s, 13 * s, 22 * s, side * 50), color, 0.2, 4, 0.3)


def head(stage: Stage, x: float, y: float, s: float, t: float, look=(0.0, 0.0), brow: float = 0.0, mouth: float = 0.0,
         smile: float = 0.0, lid: float = 1.0) -> None:
    """The climber's head: fur-ringed hood, goggles, big nose, and a frosted beard."""

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + (x, y)

    if ((t + 1.1) % 2.7) < 0.12:
        lid = min(lid, 0.12)
    stage.sheet(at(oval(0, -10, 122, 130)), PARKA, 0.4, 12, 0.3)
    for k in range(30):
        a = k * 2 * math.pi / 30
        stage.sheet(at(oval(100 * math.cos(a), 104 * math.sin(a), 22, 20)), FUR, 0.12, 4, 0.3)
    stage.sheet(at(oval(0, 0, 92, 98)), SKIN, 0.0, 1, 0.1)
    dx, dy = look[0] * 14, look[1] * 14
    for side in (-1, 1):
        ex, ey = side * 36 + dx, -18 + dy
        if lid > 0.2:
            stage.flat(at(oval(ex, ey, 23, 20 * lid + 1)), (255, 253, 244))
            stage.flat(at(oval(ex + look[0] * 8, ey + look[1] * 7, 11, min(12, 20 * lid))), INK)
            stage.flat(at(oval(ex + look[0] * 8 - 4, ey + look[1] * 7 - 4, 4, 4)), (255, 255, 255))
        else:
            stage.line(at(oval(ex, ey - 4, 22, 13, 0, 25, 155)), INK, 7 * s)
        stage.line(at([(ex - 25, ey - 30 + side * brow * 10 - brow * 12), (ex + 25, ey - 30 - side * brow * 10 - brow * 12)]), BEARD, 13 * s)
    beard = spline([(-96, 12), (-108, 74), (-62, 138), (0, 168), (62, 138), (108, 74), (96, 12), (48, 46), (0, 34), (-48, 46)])
    stage.sheet(at(beard + (dx * 0.6, dy * 0.6)), BEARD, 0.3, 8, 0.2)
    for k, (fx, fy) in enumerate(((-70, 90), (-32, 132), (18, 146), (60, 108), (84, 62), (-88, 50), (30, 112))):
        stage.sheet(at(oval(fx + dx * 0.6, fy + dy * 0.6, 14, 9, k * 40)), (222, 232, 248), 0.0, 1, 0.3)
    if mouth > 0.05:
        stage.flat(at(oval(dx * 0.7, 78 + dy, 24, 6 + 28 * mouth)), (96, 34, 52))
    else:
        stage.line(at(spline([(-26 + dx, 78 - smile * 10 + dy), (dx, 78 + smile * 14 + dy), (26 + dx, 78 - smile * 10 + dy)], closed=False)), (70, 34, 42), 9 * s)
    for side in (-1, 1):
        moustache = spline([(0, 40), (side * 40, 36), (side * 76, 72), (side * 36, 62), (side * 6, 66)])
        stage.sheet(at(moustache + (dx, dy)), BEARD, 0.2, 4, 0.3)
    stage.sheet(at(oval(dx * 1.4, 22 + dy * 1.3, 24, 30)), NOSE, 0.3, 6, 0.3)
    stage.line(at([(-92, -76), (92, -76)]), INK, 16 * s)
    for side in (-1, 1):
        stage.sheet(at(oval(side * 40, -80, 34, 24)), INK, 0.3, 5)
        stage.sheet(at(oval(side * 40, -80, 25, 16)), (140, 200, 214), 0.0, 1, 0.4)
        stage.line(at([(side * 40 - 14, -80), (side * 40 - 4, -92)]), (255, 255, 255), 6 * s)


def climber(stage: Stage, x: float, y: float, s: float, t: float, hands, feet, lean: float = 0.0, **face) -> None:
    """The climber, `(x, y)` the middle of the chest; `hands` and `feet` are offsets from it, before scaling."""

    def at(pairs):
        return place(pairs, (x, y), lean, s, s)

    hands, feet = at(hands), at(feet)
    for i, side in enumerate((-1, 1)):
        hip = at([(side * 52, 130)])[0]
        knee = (hip + feet[i]) / 2 + (side * 44 * s, -12 * s)
        stage.sheet(tube([tuple(hip), tuple(knee), tuple(feet[i])], [50 * s, 40 * s, 30 * s])[0], TROUSERS, 0.35, 10, 0.2)
        stage.sheet(oval(feet[i][0] + side * 10 * s, feet[i][1] + 8 * s, 52 * s, 30 * s, side * 12), BOOT, 0.3, 7, 0.3)
        for k in range(3):
            px = feet[i][0] + side * 10 * s + (k - 1) * 30 * s
            stage.flat([(px - 9 * s, feet[i][1] + 30 * s), (px + 9 * s, feet[i][1] + 30 * s), (px, feet[i][1] + 52 * s)], (190, 196, 214))
    body = spline([(-96, -96), (0, -126), (96, -96), (104, 40), (86, 160), (0, 182), (-86, 160), (-104, 40)])
    stage.sheet(at(body), PARKA, 0.4, 14, 0.3)
    stage.line(at([(0, -100), (0, 168)]), PARKA_DARK, 10 * s)
    stage.line(at([(-94, 108), (0, 122), (94, 108)]), TROUSERS, 22 * s)
    head(stage, *at([(0, -186)])[0], s * 0.98, t, **face)
    stage.sheet(at(spline([(-104, -96), (0, -54), (104, -96), (100, -52), (0, -10), (-100, -52)])), (80, 90, 150), 0.3, 8, 0.3)
    flap = 16 * math.sin(t * 7)
    stage.sheet(at(tube([(-70, -50), (-150, -30 + flap), (-228, -4 - flap)], [26, 30, 16])[0]), (80, 90, 150), 0.25, 8, 0.3)
    for i, side in enumerate((-1, 1)):
        shoulder = at([(side * 86, -64)])[0]
        elbow = (shoulder + hands[i]) / 2 + (side * 52 * s, 24 * s)
        stage.sheet(tube([tuple(shoulder), tuple(elbow), tuple(hands[i])], [48 * s, 36 * s, 26 * s])[0], PARKA, 0.3, 8, 0.3)
        mitten(stage, hands[i], s, side)


def granny(stage: Stage, x: float, y: float, s: float, t: float, hand_l, hand_r, look=(-0.6, -0.2), smile: float = 1.0) -> None:
    """The old woman, `(x, y)` the middle of her chest; the hands are stage points."""

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + (x, y)

    for side in (-1, 1):
        stage.sheet(tube([tuple(at([(side * 34, 190)])[0]), tuple(at([(side * 40, 300)])[0])], [20 * s, 17 * s])[0], (150, 96, 100), 0.3, 6)
        stage.sheet(at(oval(side * 46, 312, 40, 20)), BOOT, 0.3, 6)
    dress = spline([(-62, -60), (0, -90), (62, -60), (90, 60), (128, 236), (0, 254), (-128, 236), (-90, 60)])
    stage.sheet(at(dress), DRESS, 0.4, 12, 0.3)
    stage.sheet(at(spline([(-44, 20), (44, 20), (82, 212), (0, 226), (-82, 212)], steps=6)), APRON, 0.25, 8, 0.3)
    for k in range(3):
        stage.flat(at(oval(-30 + 30 * k, 130 + 12 * (k % 2), 9, 9)), RED)
    hx, hy = 0.0, -146 + 4 * math.sin(t * 3)
    stage.sheet(at(oval(hx + 62, hy - 30, 40, 36)), (214, 214, 224), 0.3, 6, 0.3)
    stage.sheet(at(oval(hx, hy, 74, 78)), SKIN, 0.35, 10, 0.2)
    scarf = spline([(-86, -10), (-76, -70), (0, -100), (76, -70), (86, -10), (60, -44), (0, -56), (-60, -44)])
    stage.sheet(at(scarf + (hx, hy)), (206, 90, 110), 0.3, 8, 0.3)
    for side in (-1, 1):
        ex = hx + side * 30
        stage.flat(at(oval(ex + look[0] * 7, hy - 6 + look[1] * 5, 8, 2 if (t % 2.2) < 0.12 else 10)), INK)
        stage.line(at(oval(ex, hy - 6, 25, 23)), (96, 70, 80), 6 * s)
        stage.flat(at(oval(hx + side * 46, hy + 24, 16, 11)), (232, 110, 110), 0.6)
    stage.line(at([(hx - 6, hy - 8), (hx + 6, hy - 8)]), (96, 70, 80), 5 * s)
    stage.sheet(at(oval(hx + look[0] * 6, hy + 12, 14, 17)), NOSE, 0.2, 4)
    stage.line(at(spline([(hx - 24, hy + 40), (hx, hy + 40 + 14 * smile), (hx + 24, hy + 40)], closed=False)), (130, 50, 66), 7 * s)
    for side, hand in ((-1, hand_l), (1, hand_r)):
        shoulder = at([(side * 60, -48)])[0]
        hand = np.asarray(hand, np.float64)
        elbow = (shoulder + hand) / 2 + (side * 26 * s, 40 * s)
        stage.sheet(tube([tuple(shoulder), tuple(elbow), tuple(hand)], [30 * s, 22 * s, 15 * s])[0], DRESS, 0.3, 7, 0.3)
        stage.sheet(oval(hand[0], hand[1], 20 * s, 20 * s), SKIN, 0.3, 4)
        stage.sheet(oval(hand[0] - side * 15 * s, hand[1] - 9 * s, 7 * s, 12 * s, side * 40), SKIN, 0.15, 3)


# ---- the near side of the mountain -----------------------------------------------------------------------------


def sky(stage: Stage, t: float, warm: float = 0.0) -> None:
    """The near side's sky: indigo above, paler at the horizon, a low sun on the left."""
    stage.c[:] = mix((44, 52, 110), (60, 80, 140), warm)
    for k in range(7):
        y = 420 + 210 * k
        edge = [(x, y + 40 * math.sin(x * 0.006 + k * 2)) for x in range(-200, 1400, 100)]
        stage.sheet([*edge, (1400, 2200), (-200, 2200)], mix((62, 72, 132), (206, 164, 182), k / 6), 0.08, 10, 0.1)
    stage.glow(90, 520, 380, (255, 214, 150), 0.6)


def smoke(stage: Stage, x: float, y: float, t: float) -> None:
    """The thread of smoke behind the peak, bent by the wind toward the climber's side; one takes it for a cloud."""
    for k in range(16):
        u = ((k / 16) + t * 0.11) % 1
        px = x - 300 * u**1.6 + 18 * math.sin(u * 14 + t)
        py = y - 260 * u**0.7
        stage.flat(oval(px, py, 12 + 34 * u, 9 + 20 * u), (222, 214, 232), 0.55 * (1 - u) * min(1.0, u * 8))


def snow(stage: Stage, t: float, amount: int = 110) -> None:
    """Flakes driven from the peak, upper right, down to the lower left."""
    rng = np.random.default_rng(132)
    for x, y, v, r in zip(rng.uniform(0, 1500, amount), rng.uniform(0, 2100, amount), rng.uniform(420, 900, amount), rng.uniform(2.5, 7, amount)):
        px = (x - t * v) % 1500 - 200
        py = (y + t * v * 0.42) % 2100 - 90
        stage.line([(px + r * 4, py - r * 1.7), (px, py)], (246, 248, 255), r, 0.65)


def peak(stage: Stage, t: float, tip=(790.0, 560.0), hidden=None, flat: bool = False) -> None:
    """The mountain seen from the near side. `hidden` draws whatever stands behind the ridge; `flat` widens the top."""
    x, y = tip
    smoke(stage, x + 120, y + 130, t)
    for bx, by, bw, color in ((-40, y + 520, 420, (118, 122, 176)), (1110, y + 640, 380, (132, 130, 180))):
        stage.sheet([(bx - bw, 2200), (bx - bw * 0.5, by + 260), (bx, by), (bx + bw * 0.4, by + 230), (bx + bw, 2200)], color, 0.2, 12, 0.3)
    if hidden is not None:
        hidden(stage)
    face = [(-260, y + 1100), (80, y + 700), (250, y + 560), (430, y + 300), (560, y + 250), (x - 40, y + 14), (x, y),
            (x + 36, y + 22), (x + 110, y + 240), (x + 190, y + 330), (x + 240, y + 700), (x + 420, y + 1200), (x + 500, 2300), (-260, 2300)]
    if flat:
        face = [(-260, y + 1100), (-40, y + 420), (170, y + 6), (400, y - 6), (640, y + 4), (830, y), (900, y + 130), (960, y + 420), (1140, y + 1200), (1200, 2300), (-260, 2300)]
        stage.sheet(face, ICE, 0.45, 24, 0.4)
        stage.sheet([(640, y + 4), (830, y), (900, y + 130), (960, y + 420), (1140, y + 1200), (1200, 2300), (760, 2300), (720, y + 600)], ICE_DARK, 0.0, 1, 0.1)
        stage.sheet([(170, y + 6), (400, y - 6), (640, y + 4), (830, y), (890, y + 112), (800, y + 70), (740, y + 150), (640, y + 74), (520, y + 130),
                     (420, y + 66), (300, y + 160), (220, y + 70), (120, y + 126)], SNOW, 0.25, 9, 0.3)
        rng = np.random.default_rng(9)
        for px, py, w in zip(rng.uniform(40, 1000, 16), rng.uniform(y + 280, 2000, 16), rng.uniform(40, 120, 16)):
            stage.sheet([(px - w, py), (px - w * 0.2, py - w * 0.45), (px + w, py - w * 0.1), (px + w * 0.3, py + w * 0.18)], SNOW, 0.3, 10, 0.3)
        return
    stage.sheet(face, ICE, 0.45, 24, 0.4)
    shade = [(x, y), (x + 36, y + 22), (x + 110, y + 240), (x + 190, y + 330), (x + 240, y + 700), (x + 420, y + 1200), (x + 500, 2300),
             (x + 60, 2300), (x + 20, y + 900), (x - 70, y + 520), (x + 20, y + 300)]
    stage.sheet(shade, ICE_DARK, 0.0, 1, 0.1)
    stage.sheet([(x - 190, y + 150), (x - 40, y + 14), (x, y), (x + 36, y + 22), (x + 100, y + 210), (x + 40, y + 160), (x + 6, y + 240),
                 (x - 44, y + 138), (x - 100, y + 210), (x - 116, y + 120)], SNOW, 0.25, 9, 0.3)
    rng = np.random.default_rng(7)
    for px, py, s in zip(rng.uniform(-60, 1000, 24), rng.uniform(y + 420, 2000, 24), rng.uniform(40, 130, 24)):
        if py < y + 800 - px * 0.6:
            continue
        stage.sheet([(px - s, py), (px - s * 0.2, py - s * 0.45), (px + s, py - s * 0.1), (px + s * 0.3, py + s * 0.18)], SNOW, 0.3, 10, 0.3)
        stage.line([(px - s * 0.7, py + 16), (px + s * 0.2, py + 40)], ICE_DARK, 7, 0.7)


def rope(stage: Stage, anchor, to, t: float) -> None:
    """The rope from an ice piton above to the climber's waist."""
    mid = ((anchor[0] + to[0]) / 2 + 16 * math.sin(t * 3), (anchor[1] + to[1]) / 2)
    stage.line(spline([anchor, mid, to], closed=False), (150, 110, 70), 15)
    stage.line(spline([anchor, mid, to], closed=False), ROPE, 9)
    stage.flat(oval(anchor[0], anchor[1], 20, 20), INK)
    stage.line(oval(anchor[0], anchor[1], 30, 30), (200, 204, 220), 9)


HANGING = ((-150, -330), (150, -250)), ((-112, 318), (124, 262))
"""The climber's hands and feet while clinging, from the chest."""


def clinging(stage: Stage, t: float) -> None:
    """Close on the wall: the sock in his face, the look down for its owner, and the second sock from above."""
    sky(stage, t)
    peak(stage, t, (880.0, 330.0))
    x, y = 520.0, 1180 + 6 * math.sin(t * 2.4)
    rope(stage, (640, 560), (x + 20, y + 130), t)
    hit = span(t, SOCK, 0.08)
    peel = span(t, 1.45, 0.4)
    down = span(t, 2.15, 0.4) * (1 - span(t, SECOND + 0.25, 0.25))
    up = span(t, SECOND + 0.3, 0.25)
    look = (mix(0.5, 0.0, hit) - 0.7 * down, -0.2 * (1 - hit) + 1.0 * down - 1.0 * up)
    hands, feet = [list(p) for p in HANGING[0]], HANGING[1]
    # The free mitten peels the sock off and holds it out.
    reach = span(t, 1.15, 0.3)
    hands[1] = [mix(mix(150, 40, reach), 250, peel), mix(mix(-250, -150, reach), -90, peel)]
    jolt = bump(t, SOCK, 0.3) + bump(t, SECOND, 0.3)
    climber(stage, x, y, 1.45, t, hands, feet, lean=-6 * jolt + 5 * down, look=look, brow=1.2 * down + jolt - 0.4 * up,
            mouth=0.7 * bump(t, SOCK + 0.1, 0.9) + 0.4 * up, lid=1.0 - 0.9 * hit * (1 - span(t, 1.5, 0.15)))
    face = (x + 6, y - 270)
    if t < SOCK:
        u = t / SOCK
        sock(stage, mix(1020.0, face[0], u), mix(520.0, face[1], u), 1.7, mix(110.0, 14.0, u), t)
    elif peel < 0.01:
        sock(stage, face[0], face[1] + 24 * span(t, SOCK, 0.8), 1.7 + 0.25 * bump(t, SOCK, 0.22), 14 + 6 * math.sin(t * 3), t)
    else:
        hand = (x + hands[1][0] * 1.45, y + hands[1][1] * 1.45)
        sock(stage, mix(face[0], hand[0] + 6, peel), mix(face[1] + 24, hand[1] + 130, peel), mix(1.7, 1.2, peel), mix(14, 4, peel) + 8 * math.sin(t * 5), t)
    if t > SECOND - 0.55:
        u = min(1.0, (t - SECOND + 0.55) / 0.55)
        top = (x + 70, y - 560)
        if t < SECOND:
            sock(stage, mix(900.0, top[0], u), mix(200.0, top[1], u * u), 1.5, mix(200.0, 30.0, u), t)
        else:
            sock(stage, top[0], top[1] + 14 * bump(t, SECOND, 0.3), 1.5, 30 + 5 * math.sin(t * 4), t)
    snow(stage, t)


def shirted(stage: Stage, t: float) -> None:
    """Higher up: a shirt flies down the wind, wraps its sleeves round his neck, and he climbs on with it."""
    sky(stage, t)
    peak(stage, t, (770.0, 500.0))
    climb = span(t, SHIRT + 0.9, 1.4)
    step = math.sin(t * 8) * climb * (1 - span(t, PANTS - 0.3, 0.3))
    x, y = 420 + 70 * climb, 1270 - 90 * climb
    hands = ((-150, -330 + 60 * step), (150, -250 - 60 * step))
    feet = ((-112, 318 - 44 * step), (124, 262 + 44 * step))
    rope(stage, (660, 640), (x + 20, y + 120), t)
    land = SHIRT + 0.15
    got = span(t, land, 0.1)
    climber(stage, x, y, 1.25, t, hands, feet, lean=-10 * bump(t, land, 0.4), look=(0.9 * (1 - got), -0.6 * (1 - got) + 0.7 * got),
            brow=0.8, mouth=0.8 * bump(t, land - 0.2, 0.8), smile=-0.4)
    fly = min(1.0, max(0.0, (t - SHIRT + 0.45) / 0.6))
    shirt(stage, mix(1280.0, x, fly), mix(380.0, y - 70, fly), 1.28, mix(70.0, 0.0, fly) + 4 * math.sin(t * 5), t, span(t, land - 0.05, 0.3))
    snow(stage, t)


def sailing(stage: Stage, t: float) -> None:
    """The underpants fill with wind: he holds the waistband and flies out from the wall like a sail."""
    sky(stage, t)
    peak(stage, t, (790.0, 520.0))
    out = spring((t - PANTS - 0.35) / 0.9)
    x, y = mix(620.0, 420.0, out), mix(1180.0, 1130.0, out) + 26 * math.sin(t * 4)
    lean = mix(0.0, 38.0, out) + 4 * math.sin(t * 5)
    rope(stage, (760, 700), (x + 40, y + 110), t)
    hands = ((-60, -420), (170, -390))
    feet = ((20, 330 + 30 * math.sin(t * 9)), (210, 280 - 30 * math.sin(t * 9)))
    fly = min(1.0, max(0.0, (t - PANTS) / 0.4))
    grip = place([(55, -405)], (x, y), lean, 1.05, 1.05)[0]
    pants(stage, mix(1300.0, grip[0], fly), mix(300.0, grip[1] - 90, fly), 1.5, mix(80.0, 14.0, fly) + 5 * math.sin(t * 6), t)
    climber(stage, x, y, 1.05, t, hands, feet, lean=lean, look=(0.3, -0.9), brow=-0.3, mouth=0.5 * out, smile=1.0)
    snow(stage, t)


def sheeted(stage: Stage, t: float) -> None:
    """A bed sheet swallows him; a sheet-shaped climber plods up the last stretch, and throws it off on the top."""
    sky(stage, t)
    peak(stage, t, (660.0, 640.0))
    land = span(t, SHEET, 0.4)
    walk = span(t, SHEET + 0.8, TOP - SHEET - 1.1)
    x = mix(360.0, 600.0, walk)
    y = mix(1350.0, 900.0, walk) - 26 * abs(math.sin(t * 7))
    step = math.sin(t * 7)
    climber(stage, x, y, 0.95, t, ((-130, -260), (130, -240)), ((-90, 300 - 40 * step), (100, 300 + 40 * step)), look=(0.6, -0.5), brow=0.6, smile=-0.3)
    if land < 1:
        bedsheet(stage, mix(1500.0, x, land), mix(200.0, y - 90, land), 620, 560, t)
    else:
        bedsheet(stage, x, y - 90, 520 + 20 * step, 640, t, hood=110)
        # Two peepholes worked through the cloth.
        for side in (-1, 1):
            stage.flat(oval(x + 34 + side * 50, y - 240, 25, 28), INK)
            stage.flat(oval(x + 34 + side * 50 + 8, y - 248, 9, 9), (255, 255, 255))
    snow(stage, t)


def flag(stage: Stage, x: float, y: float, s: float, t: float, wind: float = 1.0) -> None:
    """His own flag, no country's: violet with an ochre spiral, hung from its left edge at `(x, y)`."""
    xs = np.linspace(0, 1, 14)
    wave = np.sin(xs * 7 - t * 9) * 16 * xs * wind
    top = np.stack([x - xs * 250 * s, y + wave * s], 1)
    low = np.stack([x - xs * 250 * s, y + (170 + wave) * s], 1)[::-1]
    stage.sheet(np.vstack([top, low]), (116, 70, 150), 0.35, 10, 0.3)
    a = np.linspace(0, 4.4 * math.pi, 90)
    r = 5 + a * 4.2
    cx, cy = x - 122 * s, y + 86 * s
    stage.line(np.stack([cx + r * np.cos(a) * s, cy + r * np.sin(a) * s + np.sin((x - cx - r * np.cos(a)) / (250 * s) * 7 - t * 9) * 8 * wind], 1), (246, 182, 60), 14 * s)


def her_arm(stage: Stage, x: float, y: float) -> None:
    """Her sleeve and cuff, coming up from the far side to a hand at `(x, y)`."""
    stage.sheet(tube([(1220, y + 330), (x + 190, y + 150), (x + 30, y + 10)], [70, 46, 32])[0], DRESS, 0.3, 8, 0.3)
    stage.sheet(tube([(x + 66, y + 34), (x + 28, y + 10)], [42, 40])[0], APRON, 0.25, 6, 0.3)


def her_hand(stage: Stage, x: float, y: float) -> None:
    """Her fingers wrapped round the pole at `(x, y)`, the thumb over them."""
    stage.sheet(oval(x + 16, y + 4, 34, 40), SKIN, 0.3, 7, 0.3)
    for k in range(4):
        fy = y - 30 + 20 * k
        stage.sheet(tube([(x + 22, fy), (x - 8, fy - 2), (x - 28, fy + 6)], [11, 10, 9])[0], SKIN, 0.3, 4, 0.3)
    stage.sheet(tube([(x + 26, y - 30), (x + 6, y - 52), (x - 10, y - 48)], [13, 11, 9])[0], SKIN, 0.3, 4, 0.3)


def topped(stage: Stage, t: float) -> None:
    """The summit: he rams the flag in and lets go, and her hand takes it down behind the ridge with a tidy tug."""
    sky(stage, t, 0.6)
    top = 1134.0
    plant = span(t, TOP + 0.2, 0.3)
    let = span(t, TOP + 0.9, 0.35)
    reach = span(t, TAKE - 0.6, 0.55)
    lift = 55 * span(t, TAKE + 0.15, 0.25)
    sink = span(t, TAKE + 0.55, 0.65)
    px = 750.0 + 210 * sink
    py = top - 480 - 90 * (1 - plant) - lift + 700 * sink**1.5
    grab = (mix(1010.0, px, reach), mix(1420.0, top - 190 - lift + 700 * sink**1.5, reach))

    def pole(st: Stage) -> None:
        st.line([(px, py - 10), (px, py + 500)], WOOD, 18)
        st.flat(oval(px, py - 20, 20, 20), RED)
        flag(st, px - 6, py + 8, 1.05, t, 1.0)

    def behind(st: Stage) -> None:
        if lift > 1:
            pole(st)
        if reach > 0:
            her_arm(st, *grab)
            if lift > 1:
                her_hand(st, *grab)

    peak(stage, t, (540.0, top), behind, flat=True)
    if lift <= 1:
        pole(stage)
        stage.sheet(oval(px, top + 6, 46, 16), SNOW, 0.2, 5, 0.3)
        if reach > 0:
            her_hand(stage, *grab)
    stun = span(t, TAKE + 0.5, 0.2)
    proud = let * (1 - stun)
    grip = ((px - 330) / 1.05, (py + 250 - 800) / 1.05)
    right = [mix(grip[0], 180, let), mix(grip[1], -230, let)]
    right = (mix(right[0], 230, stun), mix(right[1], -40, stun))
    left = (mix(-190, -130, proud), mix(20, 80, proud))
    climber(stage, 330.0, 800.0, 1.05, t, (left, right), ((-70, 310), (130, 318)), lean=-6 * proud + 8 * stun,
            look=(mix(0.4, 1.0, max(stun, reach)), mix(-0.3 * proud, 0.7, stun)), brow=mix(-0.2, 1.4, stun), mouth=0.75 * stun, smile=proud,
            lid=1.0 - 0.9 * proud * (1 - reach))
    snow(stage, t, 70)


# ---- the far side ----------------------------------------------------------------------------------------------


def cow(stage: Stage, x: float, y: float, t: float) -> None:
    """A cow far down the meadow, chewing and swinging her tail."""
    for dx in (-62, -30, 36, 66):
        stage.line([(x + dx, y + 20), (x + dx + 3, y + 84)], (238, 232, 220), 17)
        stage.line([(x + dx + 3, y + 76), (x + dx + 3, y + 90)], INK, 17)
    swing = 26 * math.sin(t * 3)
    stage.line(spline([(x + 92, y - 24), (x + 120, y + 8), (x + 110 + swing, y + 56)], closed=False), (238, 232, 220), 8)
    stage.flat(oval(x + 110 + swing, y + 62, 11, 16), INK)
    stage.sheet(oval(x, y, 100, 54), (244, 238, 226), 0.35, 9)
    for dx, dy, rx in ((-30, -20, 30), (44, 8, 34), (6, 26, 16)):
        stage.sheet(oval(x + dx, y + dy, rx, rx * 0.65, 20), (112, 72, 66), 0.0, 1, 0.0)
    hy = y - 30 + 5 * math.sin(t * 6)
    for side in (-1, 1):
        stage.sheet(oval(x - 112 + side * 44, hy - 24, 24, 12, side * 25), (244, 238, 226), 0.2, 4)
        stage.line([(x - 112 + side * 22, hy - 36), (x - 112 + side * 30, hy - 58)], (230, 196, 130), 9)
    stage.sheet(oval(x - 112, hy, 40, 50), (244, 238, 226), 0.3, 7)
    stage.sheet(oval(x - 114, hy + 30 + 3 * math.sin(t * 9), 34, 22), (232, 150, 150), 0.25, 5)
    for side in (-1, 1):
        stage.flat(oval(x - 112 + side * 17, hy - 10, 6, 8), INK)
        stage.flat(oval(x - 112 + side * 13, hy + 30, 4, 5), (140, 70, 80))


def garden(stage: Stage, t: float) -> None:
    """The far side: meadow, house, cow, chair, and the washing line, with everything he met pegged on it."""
    stage.c[:] = (150, 206, 214)
    for k in range(5):
        stage.glow(160 + k * 230, 240 + 90 * (k % 2), 170, (255, 240, 214), 0.55)
    stage.glow(960, 330, 330, (255, 214, 130), 0.8)
    for base, color, amp in ((760, (150, 176, 190), 90), (900, (158, 188, 110), 60), (1060, GRASS, 40)):
        if base == 1060:
            # The same summit, seen from the garden side, with his rope still on it and his prints coming down.
            stage.sheet([(-200, 1250), (-60, 800), (110, 600), (170, 560), (230, 590), (330, 790), (520, 1250)], ICE, 0.35, 18, 0.35)
            stage.sheet([(170, 560), (230, 590), (330, 790), (520, 1250), (300, 1250), (220, 800)], ICE_DARK, 0.0, 1, 0.1)
            stage.sheet([(62, 660), (110, 600), (170, 560), (230, 590), (282, 690), (228, 668), (196, 730), (150, 660), (104, 712)], SNOW, 0.25, 8, 0.3)
            stage.line(spline([(176, 566), (240, 740), (206, 900), (300, 1060)], closed=False), ROPE, 9)
            stage.flat(oval(176, 566, 15, 15), INK)
            for k in range(7):
                stage.flat(oval(196 + 22 * k + 16 * (k % 2), 700 + 62 * k, 15, 9, 30), SNOW_SHADE)
        edge = [(x, base + amp * math.sin(x * 0.0055 + base)) for x in range(-200, 1400, 80)]
        stage.sheet([*edge, (1400, 2200), (-200, 2200)], color, 0.25, 14, 0.3)
    # The house, whose chimney made the thread of smoke.
    hx, hy = 850.0, 900.0
    stage.sheet([(hx + 60, hy - 180), (hx + 108, hy - 180), (hx + 108, hy - 70), (hx + 60, hy - 90)], (150, 84, 78), 0.3, 7)
    for k in range(12):
        u = ((k / 12) + t * 0.13) % 1
        stage.flat(oval(hx + 84 - 190 * u**1.5 + 14 * math.sin(u * 12 + t), hy - 196 - 200 * u**0.8, 14 + 30 * u, 11 + 22 * u), (244, 240, 240), 0.8 * (1 - u))
    stage.sheet([(hx - 130, hy - 60), (hx + 130, hy - 60), (hx + 130, hy + 110), (hx - 130, hy + 110)], CREAM, 0.35, 12)
    stage.sheet([(hx - 160, hy - 52), (hx, hy - 160), (hx + 160, hy - 52)], (198, 86, 76), 0.35, 12, 0.3)
    stage.sheet([(hx - 30, hy + 20), (hx + 26, hy + 20), (hx + 26, hy + 110), (hx - 30, hy + 110)], WOOD, 0.2, 5)
    for wx in (-85, 80):
        stage.sheet([(hx + wx - 26, hy - 26), (hx + wx + 26, hy - 26), (hx + wx + 26, hy + 30), (hx + wx - 26, hy + 30)], (250, 206, 110), 0.2, 4)
        stage.line([(hx + wx, hy - 26), (hx + wx, hy + 30)], WOOD, 6)
    cow(stage, 560, 930, t)
    rng = np.random.default_rng(31)
    for x, y, c in zip(rng.uniform(0, 1080, 90), rng.uniform(1180, 1880, 90), rng.integers(0, 3, 90)):
        sway = 4 * math.sin(t * 2.4 + x)
        stage.line([(x, y + 24), (x + sway, y)], GRASS_DARK, 5)
        stage.flat(oval(x + sway, y, 9, 9), ((250, 244, 226), (246, 196, 70), (232, 130, 150))[c])
    # The washing line, strung between two posts.
    for px in (50, 1030):
        stage.line([(px, 1000), (px + 4, 1560)], WOOD, 26)

    def rope_y(x: float) -> float:
        return 1030 + 60 * math.sin(math.pi * (x - 50) / 980)

    stage.line([(x, rope_y(x)) for x in range(50, 1031, 35)], (110, 80, 60), 8)
    flap = math.sin(t * 4)
    bedsheet(stage, 140, rope_y(140) + 120, 190, 230, t * 0.6)
    shirt(stage, 300, rope_y(300) + 90, 0.56, 7 + 6 * flap, t)
    sock(stage, 410, rope_y(410) + 72, 0.55, 8 + 8 * flap, t)
    pants(stage, 522, rope_y(522) + 80, 0.52, 8 + 5 * flap, t, 0.4)
    pants(stage, 850, rope_y(850) + 80, 0.52, 6 - 5 * flap, t + 1, 0.4)
    flag(stage, 768, rope_y(690) + 4, 0.66, t, 0.8)
    pegged = span(t, TURN + 0.6, 0.35)
    for px in (80, 200, 250, 350, 410, 490, 556, 610, 760, 816, 884):
        lift = 34 * (1 - pegged) if px == 760 else 0
        stage.sheet([(px - 8, rope_y(px) - 26 - lift), (px + 8, rope_y(px) - 26 - lift), (px + 6, rope_y(px) + 24 - lift), (px - 6, rope_y(px) + 24 - lift)],
                    (230, 180, 100), 0.25, 4)
    # She puts in the last peg, sees him, comes down to the table, and hands him a cup before she pours.
    seen = span(t, TURN + 1.2, 0.35)
    walk = span(t, TURN + 1.8, 1.0)
    give = span(t, TEA + 0.1, 0.45)
    pour = span(t, TEA + 0.75, 0.4)
    gx = mix(948.0, 800.0, walk)
    gy = mix(1275.0, 1545.0, walk) - 24 * abs(math.sin(walk * 3 * math.pi))
    gs = mix(0.98, 1.12, walk)
    table = (560.0, 1690.0)
    stage.line([(table[0], table[1]), (table[0], 1850)], WOOD, 22)
    stage.sheet(oval(table[0], table[1], 130, 30), WOOD, 0.35, 10, 0.3)
    carry = span(t, TURN + 2.8, 0.3)
    peg_hand = (762.0, rope_y(760) - 16)
    hip_left = (gx - 100 * gs, gy + 90)
    left = (mix(peg_hand[0], hip_left[0], seen), mix(peg_hand[1], hip_left[1], seen))
    pot_at = (mix(table[0] + 50, 640.0, carry), mix(table[1] - 56, 1530.0, carry))
    cup_table = (table[0] - 60, table[1] - 52)
    cup_hers = (622.0, 1570.0)
    cup_his = (452.0, 1600.0)
    cup = (mix(cup_table[0], cup_hers[0], carry), mix(cup_table[1], cup_hers[1], carry))
    cup = (mix(cup[0], cup_his[0], give), mix(cup[1], cup_his[1], give))
    left = (mix(left[0], cup[0] + 46, carry * (1 - pour)), mix(left[1], cup[1] + 4, carry * (1 - pour)))
    left = (mix(left[0], pot_at[0] + 60, pour), mix(left[1], pot_at[1] + 6, pour))
    hip_right = (gx + 100 * gs, gy + 90)
    granny(stage, gx, gy, gs, t, left, hip_right, look=(mix(-1.0, -0.6, seen), mix(-0.8, 0.1, seen)), smile=mix(0.4, 1.6, seen))
    # Him: down from the summit, then to his place by the table.
    come = span(t, TURN, 1.3)
    cx, cy = mix(150.0, 250.0, come), mix(1180.0, 1590.0, come) - 30 * abs(math.sin(come * 3 * math.pi))
    s = mix(0.55, 0.95, come)
    reach = span(t, TEA - 0.2, 0.4)
    mitt = (mix(cx + 130 * s, cup_his[0] - 34, reach), mix(cy - 10, cup_his[1] + 10, reach))
    smile = span(t, TEA + 0.6, 0.4)
    step = 30 * math.sin(come * 3 * math.pi)
    climber(stage, cx, cy, s, t, [(-150, 40), ((mitt[0] - cx) / s, (mitt[1] - cy) / s)], ((-80, 300 - step), (90, 300 + step)),
            lean=3 * math.sin(t * 1.5), look=(0.8, mix(-0.4, 0.2, walk)), brow=mix(1.0, -0.2, smile), mouth=0.5 * (1 - span(t, TURN + 1.6, 0.5)),
            smile=smile, lid=1.0 - 0.85 * span(t, 23.4, 0.3))
    stage.sheet(place(oval(0, 0, 56, 46), pot_at, -28 * pour), (226, 92, 90), 0.35, 9, 0.35)
    stage.sheet(tube([(pot_at[0] - 40, pot_at[1]), (pot_at[0] - 78, pot_at[1] - 10), (pot_at[0] - 92, pot_at[1] + 8)], [14, 9, 6])[0], (226, 92, 90), 0.2, 4)
    stage.flat(oval(pot_at[0], pot_at[1] - 48, 14, 12), CREAM)
    if TEA + 1.15 < t < TEA + 2.6:
        stage.line(spline([(pot_at[0] - 92, pot_at[1] + 12), (cup[0] + 8, pot_at[1] + 30), (cup[0], cup[1] - 26)], closed=False), (168, 96, 50), 9)
    stage.sheet([(cup[0] - 36, cup[1] - 30), (cup[0] + 36, cup[1] - 30), (cup[0] + 24, cup[1] + 30), (cup[0] - 24, cup[1] + 30)], CREAM, 0.35, 7)
    stage.line(oval(cup[0] + 40, cup[1] - 4, 16, 17, 0, -90, 90), CREAM, 8)
    stage.line([(cup[0] - 32, cup[1] - 14), (cup[0] + 32, cup[1] - 14)], (112, 140, 204), 8)
    for k in range(3):
        u = (t * 0.7 + k / 3) % 1
        stage.flat(oval(cup[0] + 14 * math.sin(u * 8 + k), cup[1] - 50 - 110 * u, 9 + 12 * u, 14 + 10 * u), (255, 250, 244), 0.6 * (1 - u) * span(t, TEA + 1.6, 0.5))
    # One more sock slips away and sets off for the mountain.
    gone = min(1.0, max(0.0, (t - 23.0) / 2.4))
    if gone > 0:
        sock(stage, 420 - 300 * gone, rope_y(410) + 72 - 560 * gone + 55 * math.sin(gone * 9), 0.7, 14 + 320 * gone, t)


SETS = ((0.0, clinging), (SHIRT - 0.45, shirted), (PANTS - 0.05, sailing), (SHEET - 0.1, sheeted), (TOP, topped), (TURN, garden))


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""

    def shot(at_time: float) -> np.ndarray:
        start, scene = [s for s in SETS if at_time >= s[0] - 1e-9][-1]
        # A slow push in keeps every set moving.
        zoom = 1.0 + 0.011 * min(6.0, at_time - start)
        zoom *= 1.04 if scene is garden else 1.0
        stage = Stage(W / 2, H / 2 + (110 if scene is garden else 0), zoom)
        scene(stage, at_time)
        return stage.c

    frame = shot(t)
    # The card swings round: the near side narrows to its edge, and the far side opens from it.
    u = (t - (TURN - 0.22)) / 0.44
    if 0 < u < 1:
        width = max(12, int(W * abs(math.cos(u * math.pi))))
        card = cv2.resize(frame, (width, H), interpolation=cv2.INTER_AREA) * (0.55 + 0.45 * width / W)
        frame = np.empty_like(frame)
        frame[:] = (34, 24, 52)
        x0 = (W - width) // 2
        frame[:, x0 : x0 + width] = card
    return np.clip(frame, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def summit(ctx: Ctx, el: Element) -> None:
    """V132's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"summit": summit}
