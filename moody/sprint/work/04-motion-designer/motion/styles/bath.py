# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V167's one kind, `bath`: a tub that is too hot and too cold, a child's two hands, and three hours of just right.

The paper is V87's (`Stage`, loaded from `dragon.py` beside this file). The film is a run of shots chosen by the spoken
line, cued from `motion/V167/cues.json`, which `art.py` writes from the voice. The tub is painted in two halves, its
water and back rim first and its front wall last, so that whoever stands in it is seen to be in it. Red and blue belong
to skin alone: the water is one color in every shot.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

_SPEC = importlib.util.spec_from_file_location("v87_paper", Path(__file__).with_name("dragon.py"))
_P = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_P)
Stage, ease, spring, mix, spline, tube, oval = _P.Stage, _P.ease, _P.spring, _P.mix, _P.spline, _P.tube, _P.oval

INK = (46, 30, 44)
WHITE = (250, 246, 236)
WALL, FLOORING = (210, 150, 112), (150, 98, 74)
WOOD, WOOD_DARK, HOOP = (176, 112, 68), (130, 80, 54), (92, 84, 104)
WATER, WATER_LIGHT = (128, 190, 180), (190, 226, 212)
SKIN, COLD, HOT = (238, 182, 146), (112, 150, 226), (226, 76, 62)
COAT, TROUSERS, BEARD = (74, 104, 108), (78, 66, 94), (168, 92, 56)
DRESS, APRON, HAIR = (150, 70, 116), (244, 228, 196), (100, 62, 54)
FROCK, BRAID = (232, 180, 60), (60, 40, 44)
NIGHT, SNOW = (40, 50, 92), (236, 240, 248)
STRIPE_HIM, STRIPE_HER = (50, 98, 120), (150, 70, 116)
FROZEN, BAKED = (176, 188, 232), (238, 132, 112)


@lru_cache(maxsize=1)
def words() -> list[dict]:
    """The spoken words and their times."""
    return json.loads((Path(__file__).parents[1] / "V167" / "cues.json").read_text())["words"]


@lru_cache(maxsize=1)
def cues() -> list[float]:
    """The start of each spoken line."""
    return json.loads((Path(__file__).parents[1] / "V167" / "cues.json").read_text())["lines"]


def span(t: float, start: float, length: float) -> float:
    """0 before `start`, 1 after `start + length`, eased between."""
    return ease((t - start) / length)


def box(x0, y0, x1, y1) -> list:
    """A rectangle's corners."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def hand(st: Stage, x: float, y: float, s: float, turn: float, color, mirror: int = 1) -> None:
    """An open hand with four fingers and a thumb, the wrist at `(x, y)`, pointing `turn` degrees from straight up."""
    a = math.radians(turn)
    c, n = math.cos(a), math.sin(a)

    def at(u, v):
        return (x + (u * mirror * c - v * n) * s, y + (u * mirror * n + v * c) * s)

    parts = [([at(-24, -40), at(-48, -66), at(-58, -92)], [17, 15, 13])]
    for u, length in ((-20, 126), (2, 138), (23, 128), (41, 106)):
        parts.append(([at(u * 0.7, -56), at(u, -90), at(u * 1.12, -length)], [13, 12, 11]))
    for pts, radii in parts:
        st.sheet(tube(pts, [r * s + 4 for r in radii])[0], INK, 0.0, 1, 0.0)
        st.sheet(oval(pts[-1][0], pts[-1][1], radii[-1] * s + 4, radii[-1] * s + 4), INK, 0.0, 1, 0.0)
    palm = spline([at(-32, 0), at(-38, -48), at(-24, -76), at(30, -76), at(48, -46), at(32, 0)])
    st.sheet(spline([at(-37, 4), at(-44, -48), at(-28, -82), at(34, -82), at(55, -46), at(37, 4)]), INK, 0.2, 6, 0.0)
    for pts, radii in parts:
        st.flat(tube(pts, [r * s for r in radii])[0], color)
        st.flat(oval(pts[-1][0], pts[-1][1], radii[-1] * s, radii[-1] * s), color)
    st.flat(palm, color)


def arm(st: Stage, a, b, sleeve, skin=SKIN, s: float = 1.0, sag: float = 34.0) -> None:
    """A sleeve from shoulder to wrist, bare below the elbow, and a hand carrying on the forearm's line."""
    elbow = ((a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.08, (a[1] + b[1]) / 2 + sag * s)
    st.sheet(tube([a, elbow, b], [27 * s, 21 * s, 14 * s])[0], skin, 0.3, 7, 0.2)
    st.sheet(tube([a, ((a[0] + elbow[0]) / 2, (a[1] + elbow[1]) / 2), elbow], [32 * s, 27 * s, 23 * s])[0], sleeve, 0.2, 5, 0.2)
    turn = math.degrees(math.atan2(b[1] - elbow[1], b[0] - elbow[0])) + 90
    hand(st, b[0], b[1], 0.46 * s, turn, skin, 1 if b[0] > a[0] else -1)


def face(st: Stage, x: float, y: float, s: float, t: float, mood: str, look: float = 0.0) -> None:
    """Eyes, brows, and a mouth, blinking now and then."""
    blink = (t + x * 0.011) % 2.7 < 0.11
    for side in (-1, 1):
        ex, ey = x + (side * 34 + look * 12) * s, y - 8 * s
        if mood == "bliss" or blink:
            st.line([(ex - 15 * s, ey), (ex, ey - 9 * s), (ex + 15 * s, ey)], INK, 8 * s)
        else:
            big = 19 if mood in ("shock", "shout") else 15
            st.flat(oval(ex, ey, big * s, (big + 2) * s), WHITE)
            st.flat(oval(ex + look * 6 * s, ey + 1 * s, 8 * s, 9 * s), INK)
            st.flat(oval(ex + look * 6 * s - 3 * s, ey - 3 * s, 3 * s, 3 * s), WHITE)
        lift = {"angry": (14, -10), "shout": (12, -12), "shock": (-14, -12), "cold": (-12, 8)}.get(mood, (-4, -2))
        st.line([(ex - side * 18 * s, ey - 30 * s + lift[0] * s), (ex + side * 20 * s, ey - 30 * s + lift[1] * s)], INK, 9 * s)
    mx, my = x + look * 14 * s, y + 40 * s
    if mood in ("shout", "shock"):
        st.flat(oval(mx, my + 4 * s, 20 * s, (27 if mood == "shout" else 20) * s), (110, 36, 50))
        st.flat(oval(mx, my + 17 * s, 13 * s, 8 * s), (220, 110, 110))
    elif mood == "cold":
        st.line([(mx - 27 * s + 9 * s * k, my + (7 * s if k % 2 else -3 * s) * (1 + 0.3 * math.sin(t * 40))) for k in range(7)], INK, 6 * s)
    elif mood == "angry":
        st.line([(mx - 24 * s, my + 9 * s), (mx, my - 6 * s), (mx + 24 * s, my + 9 * s)], INK, 8 * s)
    else:
        deep = 18 if mood in ("happy", "bliss") else 6
        st.line(spline([(mx - 27 * s, my - 4 * s), (mx, my + deep * s), (mx + 27 * s, my - 4 * s)], closed=False), INK, 8 * s)


def head(st: Stage, who: str, x: float, y: float, s: float, t: float, mood: str, look: float = 0.0, tint=SKIN) -> None:
    """His, her, or the girl's head: jaw, ears, hair, and the face."""
    bob = math.sin(t * 2.4 + x * 0.01) * 3 * s
    y += bob
    if who == "her":
        st.sheet(oval(x - 30 * s, y - 108 * s, 50 * s, 44 * s), HAIR, 0.3, 7)
        st.sheet(oval(x, y - 16 * s, 98 * s, 100 * s), HAIR, 0.3, 8)
    if who == "girl":
        for side in (-1, 1):
            swing = 8 * math.sin(t * 3 + side)
            st.sheet(tube([(x + side * 66 * s, y - 20 * s), (x + side * (112 * s) + swing, y + 30 * s), (x + side * 100 * s + swing, y + 108 * s)], [28 * s, 22 * s, 9 * s])[0], BRAID, 0.3, 7)
            st.sheet(oval(x + side * 100 * s + swing, y + 92 * s, 17 * s, 11 * s), HOT, 0.1, 3)
    for side in (-1, 1):
        st.sheet(oval(x + side * 82 * s, y + 4 * s, 17 * s, 24 * s), tint, 0.2, 4)
    jaw = spline([(x - 80 * s, y - 26 * s), (x - 74 * s, y + 46 * s), (x - 34 * s, y + 86 * s), (x + 34 * s, y + 86 * s),
                  (x + 74 * s, y + 46 * s), (x + 80 * s, y - 26 * s), (x + 46 * s, y - 78 * s), (x - 46 * s, y - 78 * s)])
    st.sheet(jaw, tint, 0.3, 8, 0.15)
    for side in (-1, 1):
        st.flat(oval(x + side * 54 * s, y + 22 * s, 18 * s, 12 * s), HOT, 0.3)
    face(st, x, y, s, t, mood, look)
    st.sheet(oval(x + look * 18 * s, y + 14 * s, 13 * s, 17 * s), tuple(int(v * 0.94) for v in tint), 0.2, 4, 0.2)
    if who == "him":
        beard = spline([(x - 78 * s, y + 28 * s), (x - 66 * s, y + 84 * s), (x, y + 118 * s), (x + 66 * s, y + 84 * s),
                        (x + 78 * s, y + 28 * s), (x + 40 * s, y + 74 * s), (x, y + 70 * s), (x - 40 * s, y + 74 * s)])
        st.sheet(beard, BEARD, 0.25, 6)
        for side in (-1, 1):
            st.sheet(tube([(x + look * 14 * s, y + 30 * s), (x + side * 28 * s, y + 28 * s), (x + side * 56 * s, y + 46 * s)], [9 * s, 11 * s, 3 * s])[0], BEARD, 0.15, 3)
        st.sheet(spline([(x - 84 * s, y - 24 * s), (x - 70 * s, y - 82 * s), (x - 10 * s, y - 104 * s), (x + 58 * s, y - 90 * s),
                         (x + 86 * s, y - 24 * s), (x + 48 * s, y - 60 * s), (x - 8 * s, y - 54 * s), (x - 50 * s, y - 66 * s)]), BEARD, 0.2, 5)
    else:
        hair = HAIR if who == "her" else BRAID
        st.sheet(spline([(x - 84 * s, y - 6 * s), (x - 74 * s, y - 76 * s), (x, y - 100 * s), (x + 74 * s, y - 76 * s),
                         (x + 84 * s, y - 6 * s), (x + 48 * s, y - 56 * s), (x + 2 * s, y - 48 * s), (x - 44 * s, y - 62 * s)]), hair, 0.2, 5)
        st.line(spline([(x + 6 * s, y - 92 * s), (x + 36 * s, y - 126 * s), (x + 62 * s, y - 112 * s)], closed=False), hair, 6 * s)


def torso(st: Stage, who: str, x: float, y: float, s: float, suit: bool = False, tint=SKIN) -> None:
    """Neck and body down from the chin at `(x, y)`; `suit` is the striped bathing suit."""
    st.sheet(box(x - 24 * s, y - 24 * s, x + 24 * s, y + 40 * s), tint, 0.2, 5, 0.0)
    wide = {"him": 112, "her": 96, "girl": 70}[who] * s
    body = spline([(x - 40 * s, y + 18 * s), (x + 40 * s, y + 18 * s), (x + wide, y + 64 * s), (x + wide * 0.86, y + 180 * s),
                   (x + wide * 1.06, y + 310 * s), (x - wide * 1.06, y + 310 * s), (x - wide * 0.86, y + 180 * s), (x - wide, y + 64 * s)])
    if suit:
        color = STRIPE_HIM if who == "him" else STRIPE_HER
        st.sheet(body, WHITE, 0.3, 9)
        for k in range(5):
            h = y + (70 + 50 * k) * s
            half = wide * (0.88 + 0.03 * k)
            st.flat([(x - half, h), (x, h + 7 * s), (x + half, h), (x + half, h + 24 * s), (x, h + 31 * s), (x - half, h + 24 * s)], color)
        return
    color = {"him": COAT, "her": DRESS, "girl": FROCK}[who]
    st.sheet(body, color, 0.3, 9)
    if who == "him":
        st.line([(x, y + 36 * s), (x + 6 * s, y + 300 * s)], INK, 6 * s)
        for k in range(3):
            st.flat(oval(x + 26 * s, y + (90 + 66 * k) * s, 9 * s, 9 * s), APRON)
    elif who == "her":
        st.sheet(spline([(x - 52 * s, y + 96 * s), (x + 52 * s, y + 96 * s), (x + 76 * s, y + 302 * s), (x - 76 * s, y + 302 * s)], steps=4), APRON, 0.2, 5)
    else:
        for side in (-1, 1):
            st.sheet(oval(x + side * 22 * s, y + 34 * s, 28 * s, 15 * s, side * 24), WHITE, 0.2, 4)


def person(st: Stage, who: str, x: float, chin: float, t: float, mood: str, left, right, s: float = 1.0, look: float = 0.0,
           floor: float = 0.0, suit: bool = False, tint=SKIN, skins=(SKIN, SKIN)) -> None:
    """One of the three: legs to `floor` when it is given, body, head, and the two arms to the hands' places."""
    if floor:
        for side in (-1, 1):
            foot = (x + side * 52 * s, floor)
            st.sheet(tube([(x + side * 40 * s, chin + 290 * s), (x + side * 56 * s, (chin + 290 * s + floor) / 2), foot], [38 * s, 30 * s, 22 * s])[0],
                     TROUSERS if who == "him" and not suit else SKIN, 0.3, 8)
            st.sheet(oval(foot[0] + side * 18 * s, floor + 6 * s, 44 * s, 22 * s), SKIN if suit else INK, 0.3, 6)
    torso(st, who, x, chin, s, suit, tint)
    head(st, who, x, chin - 84 * s, s, t, mood, look, tint)
    color = SKIN if suit else {"him": COAT, "her": DRESS, "girl": FROCK}[who]
    wide = {"him": 92, "her": 80, "girl": 58}[who] * s
    for side, to, skin in zip((-1, 1), (left, right), skins):
        if to is not None:
            arm(st, (x + side * wide, chin + 78 * s), to, color, skin, s)


def room(st: Stage, t: float, frost: float = 0.0) -> None:
    """Wall, floor, a shelf, and a window that frosts over."""
    st.sheet(box(-200, -200, 1280, 2100), WALL, 0.0, 1, 0.0)
    for x in range(-60, 1200, 150):
        st.line([(x, -100), (x, 1400)], (196, 136, 102), 7)
    st.sheet(box(-200, 1420, 1280, 2100), FLOORING, 0.4, 16)
    for y in (1520, 1660, 1830):
        st.line([(-200, y), (1280, y)], (122, 78, 62), 8)
    st.sheet(box(392, 590, 688, 850), WOOD_DARK, 0.35, 12)
    st.sheet(box(412, 610, 668, 830), NIGHT, 0.0, 1)
    for i in range(16):
        st.flat(oval(420 + (i * 97) % 240, 615 + (i * 53 + t * 60) % 208, 5, 5), SNOW)
    if frost > 0:
        for cx, cy in ((412, 610), (668, 610), (412, 830), (668, 830)):
            dx, dy = (96 if cx < 540 else -96) * frost, (80 if cy < 700 else -80) * frost
            st.flat(spline([(cx, cy), (cx + dx, cy), (cx + dx * 0.45, cy + dy * 0.25), (cx + dx * 0.3, cy + dy * 0.6), (cx, cy + dy)], steps=5), SNOW, 0.85)
    st.line([(540, 610), (540, 830)], WOOD_DARK, 12)


def tub_back(st: Stage, x: float, y: float, w: float, t: float, wobble: float = 1.0) -> None:
    """The back rim and the water; `y` is the water's middle and `w` half the width."""
    st.sheet(oval(x, y, w + 30, w * 0.24 + 24), WOOD_DARK, 0.4, 14)
    st.sheet(oval(x, y, w, w * 0.24), WATER, 0.0, 1, 0.0)
    for k in range(4):
        u = (t * 0.5 + k * 0.25) % 1.0
        r = w * (0.25 + 0.7 * u)
        st.line(oval(x + (k - 1.5) * 24, y, r * 0.8, r * 0.17, 0, 200, 340), WATER_LIGHT, 6, (1 - u) * wobble)


def tub_front(st: Stage, x: float, y: float, w: float, depth: float = 300.0) -> None:
    """The front wall with its staves and hoops, drawn over whoever stands in the tub."""
    ry = w * 0.24
    lip = oval(x, y, w + 30, ry + 24, 0, 0, 180)
    st.sheet(np.vstack([lip, [(x - w * 0.82, y + depth), (x, y + depth + 40), (x + w * 0.82, y + depth)]]), WOOD, 0.45, 18)
    for k in range(-3, 4):
        px = x + k * w * 0.27
        dip = (ry + 24) * math.sqrt(max(0.0, 1 - (k * 0.27) ** 2))
        st.line([(px, y + dip + 14), (x + k * w * 0.23, y + depth + 8)], WOOD_DARK, 7)
    for frac in (0.3, 0.76):
        half = (w + 30) * (1 - 0.18 * frac)
        st.line(spline([(x - half, y + depth * frac + 20), (x, y + depth * frac + ry * 0.9), (x + half, y + depth * frac + 20)], closed=False), HOOP, 24)
    st.line(lip, (214, 156, 100), 18)


def steam(st: Stage, x: float, y: float, w: float, t: float, amount: float) -> None:
    """Threads of steam, fewer and fainter as `amount` falls."""
    for k in range(int(round(7 * amount))):
        u = (t * 0.45 + k * 0.37) % 1.0
        px = x - w * 0.7 + (k * 0.43 % 1.0) * w * 1.4
        pts = [(px + 22 * math.sin(t * 2 + k + i), y - u * 180 - i * 44) for i in range(4)]
        st.line(spline(pts, closed=False), WHITE, 16, 0.55 * math.sin(u * math.pi))


def snowman_dust(st: Stage, x: float, chin: float, s: float) -> None:
    """The snow still lying on him."""
    for dx, dy, rx in ((-40, -186, 62), (40, -190, 54), (-90, 58, 56), (92, 60, 52), (0, 24, 40)):
        st.sheet(oval(x + dx * s, chin + dy * s, rx * s, 24 * s), SNOW, 0.2, 5)


def arrive_shot(st: Stage, t: float) -> None:
    """The door flies open on the snow; he stands stiff in it, and she backs out of the oven."""
    room(st, t)
    door = 0.08 + 0.92 * span(t, 0.1, 0.22)
    st.sheet(box(40, 640, 390, 1430), WOOD_DARK, 0.4, 14)
    st.sheet(box(62, 664, 368, 1430), NIGHT, 0.0, 1)
    for i in range(46):
        x, y = 70 + (i * 71 + t * 240) % 290, 670 + (i * 131 + t * 180) % 750
        st.flat(oval(x, y, 6, 6), SNOW)
    st.sheet([(62, 664), (62 + 300 * (1 - 0.82 * door), 664 - 30 * door), (62 + 300 * (1 - 0.82 * door), 1450), (62, 1430)], WOOD, 0.4, 14)
    shiver = math.sin(t * 45) * 4
    hx = 265 + shiver + 30 * span(t, 0.15, 0.5)
    gust = (t - 0.18) / 0.9
    person(st, "him", hx, 930, t, "cold", (hx - 118, 1180), (hx + 118, 1180), 0.9, 0.6, 1420, tint=(176, 188, 232), skins=(COLD, COLD))
    snowman_dust(st, hx, 930, 0.9)
    if 0 < gust < 1:
        for i in range(70):
            x = 80 + 900 * gust * (0.55 + (i * 37 % 100) / 180)
            y = 680 + (i * 89) % 700 + 90 * gust * math.sin(i)
            st.flat(oval(x, y, 11 - 6 * gust, 8 - 4 * gust), SNOW, 1.0 - gust * gust)
    st.sheet(box(700, 900, 1060, 1430), HOOP, 0.4, 14)
    st.sheet(box(730, 960, 1030, 1220), (80, 36, 40), 0.0, 1)
    st.glow(880, 1110, 170, (255, 150, 60), 0.7 + 0.1 * math.sin(t * 9))
    out = span(t, 0.2, 0.8)
    x = mix(880, 790, out)
    person(st, "her", x, mix(1110, 930, out), t, "shock", (x - 110, mix(1180, 1050, out)), (x + 100, mix(1180, 870, out)), 0.9, -0.5, 1420,
           tint=(238, 132, 112), skins=(HOT, HOT))
    tub_back(st, 540, 1400, 180, t)
    tub_front(st, 540, 1400, 180, 170)


def dip_shot(st: Stage, t: float) -> None:
    """Both put a hand in at once, and shout."""
    L = cues()
    room(st, t)
    down = span(t, L[1] + 0.1, 0.6)
    yell = t >= L[2] - 0.05
    second = [w["s"] for w in words() if w["w"].strip('.,;:!?"').lower() == "too"][1]
    hers = t >= second - 0.05
    out = spring((t - L[2] - 0.75) / 0.5)
    jolt = spring((t - L[2]) / 0.4) if yell else 0.0
    tub_back(st, 540, 1230, 380, t, 1.0)
    y = mix(1000, 1235, down) - 270 * out
    person(st, "him", 230 - 30 * jolt, 850, t, "shout" if yell else "flat", (110, 1150), (mix(330, 440, down), y), 1.05, 0.9,
           tint=FROZEN, skins=(COLD, COLD))
    person(st, "her", 850 + 30 * jolt, 860, t, "shout" if hers else "flat", (mix(760, 640, down), y), (970, 1155), 1.05, -0.9,
           tint=BAKED, skins=(HOT, HOT))
    wet = span(t, L[1] + 0.55, 0.15) * (1 - min(1.0, max(0.0, out * 3)))
    if wet > 0:
        for x in (452, 628):
            cx = x + (34 if x < 540 else -34)
            st.flat(oval(cx, y + 30, 112, 50), WATER, 0.82 * wet)
            for r in (78, 116):
                st.line(oval(x, y + 14, r + 10 * math.sin(t * 9), (r + 10 * math.sin(t * 9)) * 0.28), WATER_LIGHT, 6, wet)
    tub_front(st, 540, 1230, 380)
    if yell:
        for k in range(9):
            a = math.radians(200 + k * 17.5)
            r = 70 + 90 * min(1.0, (t - L[2]) / 0.35)
            st.line([(540 + r * math.cos(a), 1130 + r * math.sin(a)), (540 + (r + 40) * math.cos(a), 1130 + (r + 40) * math.sin(a))], WHITE, 11)


def shovel_shot(st: Stage, t: float) -> None:
    """He shovels snow in, she pours the kettle, faster and faster, and then both stare at the same water."""
    L = cues()
    room(st, t)
    done = t >= L[5] - 0.05
    tub_back(st, 540, 1230, 380, t, 0.3 if done else 1.0)
    swing = 0.0 if done else math.sin((t - L[3]) * 9)
    grip = (mix(330, 390, (swing + 1) / 2), mix(1070, 930, (swing + 1) / 2))
    person(st, "him", 210, 830, t, "shock" if done else "angry", (grip[0] - 130, grip[1] + 90), grip, 1.05, 0.9, tint=FROZEN, skins=(COLD, COLD))
    tip = (grip[0] + 130, grip[1] - 30 - 60 * swing)
    st.line([(grip[0] - 150, grip[1] + 100), tip], WOOD_DARK, 22)
    st.sheet([(tip[0] - 20, tip[1] - 50), (tip[0] + 80, tip[1] - 20), (tip[0] + 60, tip[1] + 40), (tip[0] - 30, tip[1] + 20)], HOOP, 0.3, 7)
    st.sheet(oval(tip[0] + 28, tip[1] - 24, 46, 26, 20), SNOW, 0.2, 5)
    if not done:
        for k in range(9):
            u = ((t - L[3]) * 1.6 + k / 9) % 1.0
            st.sheet(oval(tip[0] + 40 + 140 * u, tip[1] - 40 - 130 * u + 420 * u * u, 20 - 8 * u, 18 - 7 * u), SNOW, 0.2, 4)
    pour = span(t, L[4] - 0.15, 0.3) * (0.0 if done else 1.0)
    person(st, "her", 880, 840, t, "shock" if done else "angry", (760, mix(1090, 960, pour)), (mix(930, 830, pour), mix(1110, 1040, pour)), 1.05, -0.9,
           tint=BAKED, skins=(HOT, HOT))
    kx, ky = 710, mix(1070, 930, pour)
    spout = -pour * 0.5
    body = [(kx - 70, ky - 40), (kx + 70, ky - 40), (kx + 80, ky + 50), (kx - 80, ky + 50)]
    st.sheet(spline([(kx + (px - kx) * math.cos(spout) - (py - ky) * math.sin(spout), ky + (px - kx) * math.sin(spout) + (py - ky) * math.cos(spout)) for px, py in body], steps=5), (196, 160, 90), 0.4, 10)
    st.sheet(tube([(kx - 60, ky + 6), (kx - 112, ky - 6 + 34 * pour), (kx - 132, ky - 40 + 100 * pour)], [20, 14, 9])[0], (196, 160, 90), 0.3, 6)
    st.line(spline([(kx - 40, ky - 40), (kx, ky - 104), (kx + 46, ky - 40)], closed=False), INK, 14)
    if pour > 0.6:
        end = (kx - 190, 1230)
        st.line(spline([(kx - 132, ky + 62), (kx - 170, ky + 130), end], closed=False), WATER_LIGHT, 18)
        for k in range(5):
            u = (t * 2.2 + k / 5) % 1.0
            st.flat(oval(end[0] + (k - 2) * 34, end[1] - 60 * math.sin(u * math.pi), 9, 9), WATER_LIGHT)
    tub_front(st, 540, 1230, 380)


def cup(st: Stage, x: float, y: float, t: float) -> None:
    """A tall warm cup with its handle and steam."""
    st.line(oval(x + 82, y, 36, 46, 0, -90, 90), WHITE, 20)
    st.sheet(spline([(x - 80, y - 84), (x + 80, y - 84), (x + 72, y + 80), (x - 72, y + 80)], steps=3), WHITE, 0.4, 10)
    st.line(oval(x, y - 84, 78, 14), APRON, 9)
    steam(st, x, y - 110, 70, t, 0.6)


def wait_shot(st: Stage, t: float) -> None:
    """The girl, one hand in the snow and one round a cup, waiting while one turns blue and one red."""
    L = cues()
    room(st, t)
    blue, red = span(t, L[7] + 0.1, 1.6), span(t, L[8] + 0.1, 1.4)
    skins = (tuple(int(v) for v in mix(SKIN, COLD, blue)), tuple(int(v) for v in mix(SKIN, HOT, red)))
    a, b = (215, 1265), (850, 1250)
    person(st, "girl", 540, 880, t, "happy" if t < L[7] else "flat", None, None, 1.4, -0.7 if L[7] <= t < L[8] else 0.7 if t >= L[8] else 0.0)
    st.sheet(box(-100, 1420, 1180, 1470), WOOD_DARK, 0.45, 18)
    st.sheet(box(-100, 1466, 1180, 2100), WOOD, 0.2, 6)
    for side, hold, skin in ((-1, a, skins[0]), (1, b, skins[1])):
        root = (540 + side * 80, 990)
        elbow = (540 + side * 250, 1150)
        st.sheet(tube([root, elbow, hold], [42, 34, 24])[0], skin, 0.35, 10, 0.2)
        st.sheet(tube([root, (540 + side * 135, 1036)], [50, 42])[0], FROCK, 0.25, 6, 0.2)
    st.sheet(oval(215, 1235, 150, 40), HOOP, 0.3, 8)
    for dx, dy, r in ((-90, -10, 60), (-30, -40, 68), (40, -30, 66), (94, 0, 54), (0, 6, 80)):
        st.sheet(oval(215 + dx, 1255 + dy, r, r * 0.62), SNOW, 0.2, 6)
    st.sheet([(65, 1255), (365, 1255), (325, 1425), (105, 1425)], (142, 130, 156), 0.4, 14)
    st.line([(80, 1300), (350, 1300)], HOOP, 16)
    cup(st, 850, 1320, t)
    for k in (-44, -4, 36):
        st.sheet(tube([(922, 1285 + k), (864, 1292 + k), (806, 1286 + k)], [21, 19, 16])[0], skins[1], 0.3, 6)
    for k, (cx, color) in enumerate(((215, COLD), (850, HOT))):
        u = span(t, L[7 + k] + 0.3, 0.3)
        if u > 0:
            for i in range(3):
                x = cx - 90 + 90 * i
                st.line([(x, 1000 - 30 * (i == 1)), (x + (i - 1) * 16, 945 - 30 * (i == 1) - 10 * math.sin(t * 8 + i))], color, 18 * u)


def hands_shot(st: Stage, t: float) -> None:
    """Close: her own two arms down into the same water, the cold hand crying hot and the warm one cold."""
    L = cues()
    st.sheet(box(-200, -200, 1280, 2100), WALL, 0.0, 1, 0.0)
    for x in range(-60, 1200, 150):
        st.line([(x, -100), (x, 1400)], (196, 136, 102), 7)
    into = span(t, L[9] + 0.15, 0.6)
    hot, cold = t >= L[10] - 0.05, t >= L[11] - 0.05
    # Once both have spoken, they splash each other, and she follows the water and then laughs.
    fight = t - L[12]
    turn = int(fight / 0.55) % 2 if fight >= 0 else 0
    mood = "bliss" if fight > 1.4 else "shock" if hot else "happy"
    look = (0.9 if turn else -0.9) if fight >= 0 else (0.0 if not hot else 0.8 if cold else -0.8)
    torso(st, "girl", 540, 876, 1.7)
    head(st, "girl", 540, 730, 1.7, t, mood, look)
    st.sheet(oval(540, 1500, 670, 350), WOOD, 0.5, 20)
    st.sheet(oval(540, 1500, 630, 316), WATER, 0.0, 1, 0.0)
    for k in range(5):
        u = (t * 0.6 + k * 0.2) % 1.0
        for cx in (300, 780):
            st.line(oval(cx, 1500, 80 + 190 * u, 26 + 60 * u), WATER_LIGHT, 7, (1 - u) * into)
    for side, color in ((-1, COLD), (1, HOT)):
        said = hot if side < 0 else cold
        x = 540 + side * 240
        y = mix(1330, 1455, into) + 8 * math.sin(t * 3 + side)
        jump = 36 * math.sin(min(1.0, max(0.0, (t - L[10 if side < 0 else 11]) / 0.35)) * math.pi)
        y -= jump
        root = (540 + side * 150, 1000)
        elbow = (540 + side * 455, mix(1180, 1300, into))
        st.sheet(tube([root, elbow, (x + side * 46, y + 54), (x, y + 14)], [54, 48, 44, 40])[0], color, 0.4, 14, 0.2)
        st.sheet(oval(elbow[0], elbow[1], 44, 44), color, 0.0, 1, 0.0)
        cuff = (mix(root[0], elbow[0], 0.58), mix(root[1], elbow[1], 0.58))
        st.sheet(tube([(540 + side * 95, 975), root, cuff], [44, 74, 58])[0], FROCK, 0.3, 8, 0.2)
        st.sheet(oval(root[0], root[1], 72, 68), FROCK, 0.0, 1, 0.0)
        hand(st, x, y + 30, 2.3, -side * 14, color, -side)
        face(st, x + side * 4, y - 58, 0.86, t, "shout" if said else "flat", -side * 0.9)
        if into > 0.7:
            st.flat(oval(x + side * 10, y + 44, 150, 42), WATER, 0.78)
            st.line(oval(x + side * 10, y + 40, 158, 40, 0, 10, 170), WATER_LIGHT, 7)
    st.line(oval(540, 1500, 650, 332, 0, 20, 160), (214, 156, 100), 46)
    if fight >= 0:
        u = (fight % 0.55) / 0.55
        way = -1 if turn else 1
        for k in range(12):
            q = min(1.0, max(0.0, u * 1.25 - k * 0.022))
            if 0 < q < 1:
                x = 540 - way * 220 + way * 440 * q
                y = 1310 - (150 + 30 * (k % 4)) * math.sin(q * math.pi) + 10 * (k % 3)
                st.sheet(oval(x, y, 26 - k, 32 - k), WATER_LIGHT, 0.3, 6)


def look_shot(st: Stage, t: float) -> None:
    """The two old ones see her two hands, one blue and one red, and then see each other."""
    L = cues()
    room(st, t)
    u = t - (L[13] - 1.0)
    met = u >= 0.5
    mood = "happy" if met else "shock"
    person(st, "him", 320, 900, t, mood, (210, 1180), (400, 1180), 1.05, 1.0, 1420)
    person(st, "her", 760, 900, t, mood, (680, 1180), (870, 1180), 1.05, -1.0, 1420)
    tub_back(st, 540, 1440, 300, t)
    tub_front(st, 540, 1440, 300, 190)
    # Their girl, in front, holds her two hands up; they drop as the two old ones find each other.
    down = span(t, L[13] - 0.5, 0.25)
    hands = ((mix(370, 440, down), mix(1215, 1500, down)), (mix(710, 640, down), mix(1215, 1500, down)))
    person(st, "girl", 540, 1330, t, "happy", *hands, 1.1, 0.0, skins=(COLD, HOT))


def climbing(st: Stage, x: float, rim: float, t: float, start: float, who: str, side: int) -> None:
    """One of the two getting in: up on the rim with one leg over, then down into the water."""
    u = span(t, start, 0.38)
    v = span(t, start + 0.4, 0.32)
    px = mix(x + side * 130, x, max(u * 0.6, v))
    chin = mix(mix(930, 860, u), 990, v)
    inside, outside = px - side * 60, px + side * 60
    person(st, who, px, chin, t, "happy" if v > 0.5 else "shock", (px - 130, chin + mix(20, 190, v)), (px + 130, chin + mix(20, 190, v)), 1.0, -side * 0.6,
           suit=True)
    if v < 0.95:
        # The first leg is down in the water; the second swings up over the rim after it.
        foot = (inside, 1270.0)
        st.sheet(tube([(px - side * 40, chin + 290), (inside - side * 8, (chin + 1560) / 2), foot], [40, 31, 23])[0], SKIN, 0.3, 8)
        st.flat(oval(inside, 1274, 66, 24), WATER, 0.9)
        for r in (70, 108):
            st.line(oval(inside, 1266, r, r * 0.27), WATER_LIGHT, 6, 0.8)
        over = span(t, start + 0.15, 0.4)
        end = (mix(outside + side * 70, outside - side * 40, over), mix(1420, 1268, over) - 170 * math.sin(over * math.pi))
        knee = (mix(outside + side * 40, px + side * 30, over), mix(1270, 1090, math.sin(over * math.pi)))
        st.sheet(tube([(px + side * 40, chin + 290), knee, end], [40, 31, 23])[0], SKIN, 0.35, 10)
        st.sheet(oval(end[0] - side * 12, end[1] + 4, 40, 22), SKIN, 0.3, 6)


def candle(st: Stage, x: float, floor: float, t: float, height: float) -> None:
    """A candle on a stool, `height` of it left."""
    for side in (-1, 1):
        st.line([(x + side * 46, floor - 240), (x + side * 66, floor)], WOOD_DARK, 20)
    st.sheet(box(x - 80, floor - 270, x + 80, floor - 236), WOOD_DARK, 0.4, 10)
    top = floor - 270 - height
    st.sheet(box(x - 30, top, x + 30, floor - 268), APRON, 0.3, 8)
    st.sheet(oval(x - 24, top + 16, 11, 22), APRON, 0.1, 3)
    f = math.sin(t * 15) * 5
    st.glow(x, top - 36, 90, (255, 190, 90), 0.55)
    st.sheet(spline([(x - 17, top - 18), (x + f, top - 78), (x + 17, top - 18), (x, top - 4)]), (255, 176, 60), 0.0, 1)
    st.flat(oval(x, top - 22, 7, 14), (255, 236, 160))


def soak(st: Stage, t: float, moods, look: float = 0.8, arms=None) -> None:
    """The two old ones sitting in the tub."""
    a = arms or ((140, 1205), (420, 1215), (660, 1215), (940, 1205))
    person(st, "him", 330, 940, t, moods[0], a[0], a[1], 1.0, look, suit=True)
    person(st, "her", 750, 950, t, moods[1], a[2], a[3], 1.0, -look, suit=True)


def climb_shot(st: Stage, t: float) -> None:
    """In they climb, one leg over the rim and then the other."""
    L = cues()
    room(st, t)
    tub_back(st, 540, 1230, 390, t)
    climbing(st, 340, 1230, t, L[13] - 0.15, "him", -1)
    climbing(st, 740, 1230, t, L[13] - 0.02, "her", 1)
    tub_front(st, 540, 1230, 390)
    for k in range(14):
        u = (t - (L[13] + 0.5)) / 0.55
        if 0 < u < 1:
            x = 540 + (k - 6.5) * 55 * (0.5 + u)
            st.sheet(oval(x, 1220 - (180 + (k * 37) % 90) * math.sin(u * math.pi), 14, 18), WATER_LIGHT, 0.2, 4)


def hours_shot(st: Stage, t: float) -> None:
    """The candle burns down in three steps, the steam thins, and frost creeps over the window and the rim."""
    L = cues()
    step = 0 if t < L[15] - 0.05 else 1 if t < L[16] - 0.05 else 2
    room(st, t, (0.15, 0.55, 1.0)[step])
    tub_back(st, 540, 1230, 390, t, (1.0, 0.5, 0.2)[step])
    soak(st, t, ("bliss", "bliss") if step == 1 else ("happy", "bliss") if step == 0 else ("bliss", "happy"))
    tub_front(st, 540, 1230, 390)
    steam(st, 540, 1190, 340, t, (1.0, 0.45, 0.0)[step])
    if step == 2:
        for k in range(17):
            a = math.radians(8 + k * 10.3)
            x, y = 540 + 420 * math.cos(a), 1230 + 118 * math.sin(a)
            st.sheet(oval(x, y, 24 + 14 * (k * 7 % 3), 9 + 5 * (k * 5 % 3), (k * 47) % 30 - 15), SNOW, 0.2, 4)
    candle(st, 160, 1530, t, (240, 140, 44)[step])


def finger_shot(st: Stage, t: float) -> None:
    """The girl puts one finger in, and it goes blue: brrr."""
    L = cues()
    room(st, t, 1.0)
    dip = span(t, L[17], 0.45)
    brr = t >= L[17] + 0.55
    jit = math.sin(t * 50) * 8 if brr else 0.0
    tub_back(st, 540, 1230, 390, t, 0.3)
    person(st, "him", 240, 940, t, "bliss", (130, 1205), (340, 1215), 0.9, 0.6, suit=True)
    person(st, "her", 470, 950, t, "bliss", (390, 1215), (550, 1215), 0.9, -0.6, suit=True)
    tub_front(st, 540, 1230, 390)
    x = 832 + jit
    tip = (632 + jit, mix(1090, 1262, dip) - (130 if brr else 0))
    person(st, "girl", x, 1130, t, "cold" if brr else "flat", None, (x + 90, 1430), 1.15, -0.7, tint=(190, 196, 232) if brr else SKIN)
    color = COLD if brr else SKIN
    st.sheet(tube([(x - 66, 1220), (x - 130, 1310), (tip[0] + 50, tip[1] + 40)], [34, 25, 19])[0], color, 0.35, 9)
    st.sheet(tube([(x - 66, 1220), (x - 104, 1270)], [42, 34])[0], FROCK, 0.25, 6)
    st.sheet(oval(tip[0] + 40, tip[1] + 30, 40, 34), color, 0.35, 8)
    st.sheet(tube([(tip[0] + 34, tip[1] + 26), (tip[0] + 14, tip[1] + 8), (tip[0] - 12, tip[1] - 6)], [15, 13, 11])[0], color, 0.3, 6)
    if dip > 0.6:
        u = (t - L[17]) % 0.8 / 0.8
        for k in (0.0, 0.4):
            r = 30 + 90 * ((u + k) % 1.0)
            st.line(oval(626, 1268, r, r * 0.28), WATER_LIGHT, 7, 1 - (u + k) % 1.0)
    if brr:
        st.line([(tip[0] - 60 + 20 * k, tip[1] - 70 + (24 if k % 2 else 0)) for k in range(8)], SNOW, 9)


def referee_shot(st: Stage, t: float) -> None:
    """Under the invitation: the two argue over the water again, and the girl referees with her whistle."""
    L = cues()
    room(st, t, 0.3)
    tub_back(st, 540, 1230, 390, t)
    beat = int((t - L[18]) / 0.55) % 2
    moods = ("shout", "angry") if beat == 0 else ("angry", "shout")
    calm = t >= L[20] + 0.5
    if calm:
        moods = ("happy", "happy")
    soak(st, t, moods, 0.9, ((150, 1200), (430, 1100 if beat == 0 and not calm else 1215), (650, 1100 if beat == 1 and not calm else 1215), (930, 1200)))
    steam(st, 540, 1190, 340, t, 0.8)
    tub_front(st, 540, 1230, 390)
    up = spring((t - L[20]) / 0.5)
    blow = L[20] + 0.1 <= t < L[20] + 0.9
    hop = -36 * abs(math.sin((t - L[20]) * 6)) if t >= L[20] else 0.0
    y = 1290 + hop
    person(st, "girl", 540, y, t, "shock" if blow else "happy", (mix(450, 390, up), mix(y + 230, y - 90, up)), (636, y - 4 if blow else y + 200), 1.0, 0.0)
    # A referee's stripes over her frock.
    st.sheet(spline([(500, y + 24), (580, y + 24), (612, y + 70), (600, y + 190), (614, y + 306), (466, y + 306), (480, y + 190), (468, y + 70)], steps=6), WHITE, 0.25, 7)
    for k in (-2, -1, 0, 1, 2):
        st.flat(box(540 + 27 * k - 6, y + 48, 540 + 27 * k + 6, y + 304), INK)
    st.sheet(oval(540, y + 30, 40, 16), WHITE, 0.2, 4)
    if blow:
        st.sheet(oval(596, y - 38, 30, 22), HOOP, 0.3, 6)
        st.sheet(box(550, y - 52, 596, y - 30), HOOP, 0.2, 4)
        for k in (-1, 0, 1):
            st.line([(650, y - 70 + 34 * k), (722, y - 92 + 62 * k)], WHITE, 12)


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds: the shot the spoken line asks for, pushing slowly in."""
    L = cues()
    shots = (
        (0.0, arrive_shot, 540, 1060, 1.22), (L[1] - 0.1, dip_shot, 540, 1060, 1.08), (L[3] - 0.1, shovel_shot, 540, 1050, 1.08),
        (L[6] - 0.1, wait_shot, 540, 1020, 1.06), (L[9] - 0.1, hands_shot, 540, 1030, 1.0), (L[13] - 1.0, look_shot, 540, 1040, 1.12), (L[13] - 0.15, climb_shot, 540, 1060, 1.06),
        (L[14] - 0.1, hours_shot, 540, 1120, 1.08), (L[17] - 0.1, finger_shot, 540, 1110, 1.1), (L[18] - 0.1, referee_shot, 540, 1100, 1.02),
    )
    start, scene, x, y, z = [s for s in shots if t >= s[0]][-1]
    st = Stage(x, y, z * (1.0 + 0.012 * min(5.0, t - start)))
    scene(st, t)
    return np.clip(st.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def bath(ctx: Ctx, el: Element) -> None:
    """V167's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"bath": bath}
