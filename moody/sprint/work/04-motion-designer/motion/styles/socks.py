# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V170's one kind, `socks`: an old man fishes up eight socks and a jumper, and gives them back to their octopus.

The paper is V87's (`Stage`, from `dragon.py`) and the face is V167's (`bath.py`). The film is a run of shots chosen by
the spoken line, cued from `motion/V170/cues.json`, which `art.py` writes from the voice. The octopus and the jumper are
both built from `limb`, so that eight arms and eight sleeves can be counted one by one in the same places.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_P, _B = _load("v87_paper", "dragon.py"), _load("v167_bath", "bath.py")
Stage, ease, spring, mix, spline, tube, oval = _P.Stage, _P.ease, _P.spring, _P.mix, _P.spline, _P.tube, _P.oval
INK, WHITE, box, span, face, hand = _B.INK, _B.WHITE, _B.box, _B.span, _B.face, _B.hand

SKIN, COLD = (238, 182, 146), (150, 170, 226)
UNDIES, BEARD = (196, 82, 74), (244, 240, 232)
SKY, SUN, NIGHT = (196, 220, 216), (252, 222, 150), (38, 46, 90)
SEA, DEEP, FOAM = (50, 116, 128), (30, 70, 100), (150, 206, 200)
WOOD, WOOD_DARK = (168, 112, 76), (112, 74, 58)
JUMPER, BAND = (228, 172, 54), (52, 118, 122)
OCTO, OCTO_COLD, SUCKER = (232, 118, 112), (156, 140, 206), (250, 200, 180)
SOCKS = ((214, 82, 74), (62, 132, 170), (232, 180, 60), (104, 150, 92), (170, 92, 150), (230, 126, 60), (80, 96, 160), (200, 90, 110))


@lru_cache(maxsize=1)
def cues() -> list[float]:
    """The start of each spoken line."""
    return json.loads((Path(__file__).parents[1] / "V170" / "cues.json").read_text())["lines"]


def sock(st: Stage, x: float, y: float, s: float, i: int, turn: float = 0.0) -> None:
    """A striped sock hanging from its cuff at `(x, y)`."""
    a = math.radians(turn)
    c, n = math.cos(a), math.sin(a)

    def at(pts):
        return [(x + (u * c - v * n) * s, y + (u * n + v * c) * s) for u, v in pts]

    body = spline(at([(-30, 0), (30, 0), (30, 70), (36, 100), (82, 112), (92, 140), (66, 156), (6, 146), (-28, 112), (-30, 60)]), steps=6)
    st.sheet(body, SOCKS[i % 8], 0.35, 9)
    for v in (26, 52):
        st.line(at([(-27, v), (27, v)]), WHITE, 11 * s)
    st.line(at([(-30, 4), (30, 4)]), WHITE, 9 * s)


def limb(st: Stage, pts, radius: float, color, cuff=None) -> np.ndarray:
    """A tapering arm or a sleeve along `pts`; `cuff` makes it a knitted sleeve with bands and an open end."""
    if cuff is None:
        outline, spine, normal = tube(pts, [radius, radius * 0.75, radius * 0.48, radius * 0.22])
    else:
        outline, spine, normal = tube(pts, [radius, radius * 0.92, radius * 0.84])
    st.sheet(outline, color, 0.3, 9)
    end = spine[-1]
    if cuff is None:
        st.sheet(oval(end[0], end[1], radius * 0.22, radius * 0.22), color, 0.0, 1, 0.0)
        for u in (0.3, 0.45, 0.6, 0.74, 0.86):
            k = int(u * (len(spine) - 1))
            st.flat(oval(spine[k][0], spine[k][1], radius * 0.2 * (1.2 - u), radius * 0.2 * (1.2 - u)), SUCKER)
    else:
        for u in (0.45, 0.62, 0.94):
            k = int(u * (len(spine) - 1))
            r = radius * (1 - 0.16 * u)
            st.line([tuple(spine[k] - normal[k] * r * 0.9), tuple(spine[k] + normal[k] * r * 0.9)], cuff, radius * 0.34)
    return end


def spread(x: float, y: float, i: int, length: float, t: float, lift: float = 1.0) -> list:
    """The line of the `i`th of eight arms fanned below and beside `(x, y)`."""
    a = math.radians(mix(196, -16, i / 7))
    wave = 26 * math.sin(t * 3 + i * 1.7) * lift
    mid = (x + math.cos(a) * length * 0.55, y + math.sin(a) * length * 0.55 + wave)
    tip = (x + math.cos(a) * length, y + math.sin(a) * length - wave * 0.6 + 30)
    return [(x + math.cos(a) * 40, y + math.sin(a) * 40), mid, tip]


def jumper(st: Stage, x: float, y: float, s: float, t: float, sleeves=None) -> None:
    """The eight-sleeved jumper, its neck at `(x, y)`; `sleeves` gives each sleeve's line in place of the fan."""
    for line in sleeves if sleeves is not None else [spread(x, y + 150 * s, i, 300 * s, t, 0.5) for i in range(8)]:
        limb(st, line, 40 * s, JUMPER, BAND)
    body = spline([(x - 70 * s, y), (x + 70 * s, y), (x + 116 * s, y + 70 * s), (x + 108 * s, y + 250 * s),
                   (x - 108 * s, y + 250 * s), (x - 116 * s, y + 70 * s)], steps=7)
    st.sheet(body, JUMPER, 0.3, 10)
    for v in (100, 160):
        st.line([(x - 104 * s, y + v * s), (x, y + (v + 16) * s), (x + 104 * s, y + v * s)], BAND, 30 * s)
    st.sheet(oval(x, y + 6 * s, 66 * s, 24 * s), BAND, 0.2, 5)


def man(st: Stage, x: float, chin: float, t: float, mood: str, left=None, right=None, s: float = 1.0, look: float = 0.0,
        floor: float = 0.0, cold: bool = False) -> None:
    """The old man: bare feet to `floor`, red long underwear, both arms to the hands' places, and his bearded head."""
    skin = COLD if cold else SKIN
    x = x + (math.sin(t * 45) * 4 if cold else 0.0)
    if floor:
        for side in (-1, 1):
            foot = (x + side * 66 * s, floor)
            st.sheet(tube([(x + side * 44 * s, chin + 260 * s), (x + side * 68 * s, (chin + 260 * s + floor) / 2), foot], [44 * s, 34 * s, 22 * s])[0], UNDIES, 0.3, 8)
            st.sheet(oval(foot[0] + side * 22 * s, floor + 8 * s, 48 * s, 24 * s), skin, 0.3, 6)
    body = spline([(x - 44 * s, chin + 10 * s), (x + 44 * s, chin + 10 * s), (x + 108 * s, chin + 70 * s), (x + 94 * s, chin + 190 * s),
                   (x + 96 * s, chin + 300 * s), (x - 96 * s, chin + 300 * s), (x - 94 * s, chin + 190 * s), (x - 108 * s, chin + 70 * s)])
    st.sheet(body, UNDIES, 0.3, 9)
    for k in range(3):
        st.flat(oval(x, chin + (130 + 52 * k) * s, 9 * s, 9 * s), WHITE)
    for side, to in ((-1, left), (1, right)):
        if to is None:
            continue
        root = (x + side * 86 * s, chin + 80 * s)
        elbow = ((root[0] + to[0]) / 2 + side * 34 * s, (root[1] + to[1]) / 2 + 40 * s)
        st.sheet(tube([root, elbow, to], [36 * s, 27 * s, 17 * s])[0], UNDIES, 0.3, 8)
        turn = math.degrees(math.atan2(to[1] - elbow[1], to[0] - elbow[0])) + 90
        hand(st, to[0], to[1], 0.5 * s, turn, skin, side)
    y = chin - 88 * s + math.sin(t * 2.4) * 3 * s
    for side in (-1, 1):
        st.sheet(oval(x + side * 86 * s, y, 20 * s, 28 * s), skin, 0.2, 4)
    st.sheet(oval(x, y - 6 * s, 86 * s, 100 * s), skin, 0.3, 8, 0.15)
    for side in (-1, 1):
        st.sheet(oval(x + side * 76 * s, y - 38 * s, 22 * s, 34 * s, side * 20), BEARD, 0.2, 4)
    face(st, x, y - 6 * s, s, t, mood, look)
    beard = spline([(x - 84 * s, y + 22 * s), (x - 70 * s, y + 92 * s), (x, y + 140 * s), (x + 70 * s, y + 92 * s),
                    (x + 84 * s, y + 22 * s), (x + 42 * s, y + 66 * s), (x, y + 62 * s), (x - 42 * s, y + 66 * s)])
    st.sheet(beard, BEARD, 0.25, 6)
    for side in (-1, 1):
        st.sheet(tube([(x + look * 14 * s, y + 24 * s), (x + side * 30 * s, y + 22 * s), (x + side * 60 * s, y + 42 * s)], [10 * s, 13 * s, 3 * s])[0], BEARD, 0.2, 3)
    st.sheet(oval(x + look * 18 * s, y + 8 * s, 17 * s, 20 * s), (226, 140, 120), 0.2, 4, 0.2)


def octopus(st: Stage, x: float, y: float, s: float, t: float, mood: str, look: float = 0.0, cold: float = 0.0, arms=None) -> None:
    """The octopus, the middle of its head at `(x, y)`; `arms` gives each arm's line in place of the fan."""
    color = tuple(int(v) for v in mix(OCTO, OCTO_COLD, cold))
    x += math.sin(t * 40) * 5 * cold
    for i in range(8):
        limb(st, arms[i] if arms else spread(x, y + 70 * s, i, 330 * s, t), 46 * s, color)
    st.sheet(spline([(x - 140 * s, y + 90 * s), (x - 156 * s, y - 60 * s), (x - 90 * s, y - 170 * s), (x + 90 * s, y - 170 * s),
                     (x + 156 * s, y - 60 * s), (x + 140 * s, y + 90 * s), (x, y + 130 * s)]), color, 0.35, 12)
    for dx, dy, r in ((-70, -120, 20), (-34, -142, 12), (88, -108, 16)):
        st.flat(oval(x + dx * s, y + dy * s, r * s, r * s), SUCKER, 0.6)
    face(st, x, y - 10 * s, 1.5 * s, t, mood, look)


def sky(st: Stage, t: float, night: float = 0.0) -> None:
    """Sky, sun or moon and stars, and the sea below the horizon."""
    st.sheet(box(-300, -300, 1380, 2200), tuple(int(v) for v in mix(SKY, NIGHT, night)), 0.0, 1, 0.0)
    if night > 0.5:
        for i in range(34):
            st.flat(oval((i * 271) % 1080, 420 + (i * 97) % 520, 5, 5), WHITE, 0.5 + 0.5 * math.sin(t * 2 + i))
    st.glow(860, 620, 190, (255, 220, 150), 0.6 * (1 - night))
    st.sheet(oval(860, 620, 74, 74), tuple(int(v) for v in mix(SUN, WHITE, night)), 0.0, 1, 0.0)
    sea = tuple(int(v) for v in mix(SEA, DEEP, night))
    st.sheet(box(-300, 1130, 1380, 2200), sea, 0.3, 10)
    for row in range(5):
        y = 1180 + row * 105
        for k in range(-1, 7):
            x = k * 230 + (row * 90 + t * (30 + 8 * row)) % 230
            st.line(spline([(x, y), (x + 50, y - 16), (x + 100, y)], closed=False), FOAM, 8, 0.6)


def pier(st: Stage) -> None:
    """The planks he stands on, their end at the right."""
    for x in (90, 330, 560):
        st.sheet(box(x, 1420, x + 46, 2100), WOOD_DARK, 0.4, 14)
    st.sheet(box(-300, 1380, 660, 1446), WOOD, 0.45, 16)
    for x in range(-60, 660, 110):
        st.line([(x, 1382), (x, 1444)], WOOD_DARK, 7)


def bucket(st: Stage, x: float, y: float) -> None:
    """The empty supper bucket, a fish painted on it."""
    st.line(oval(x, y - 66, 66, 56, 0, 180, 360), INK, 10)
    st.sheet([(x - 76, y - 66), (x + 76, y - 66), (x + 58, y + 62), (x - 58, y + 62)], (132, 140, 164), 0.4, 12)
    st.sheet(oval(x, y - 66, 76, 16), (96, 100, 128), 0.0, 1)
    st.sheet(oval(x - 8, y + 2, 38, 20), WHITE, 0.0, 1)
    st.flat([(x + 22, y + 2), (x + 50, y - 16), (x + 50, y + 20)], WHITE)
    st.flat(oval(x - 28, y - 3, 5, 5), INK)


def rod(st: Stage, grip, tip, end, hook: bool = True) -> None:
    """The rod from his hands to its tip, and the line down to `end`."""
    st.line([(grip[0] - 40, grip[1] + 22), grip, tip], WOOD_DARK, 18)
    st.line([tip, end], WHITE, 5)
    if hook:
        st.line(oval(end[0] + 16, end[1] + 4, 16, 18, 0, 0, 180), INK, 7)


def first_shot(st: Stage, t: float) -> None:
    """A wet sock swings up out of the sea and hangs before his face."""
    L = cues()
    sky(st, t)
    pier(st)
    bucket(st, 120, 1318)
    up = spring(t / 0.55)
    swing = math.sin(t * 5) * 60 * math.exp(-t * 0.7)
    end = (640 + swing, mix(1500, 790, up))
    got = t >= L[1]
    reach = span(t, L[1], 0.35)
    man(st, 330, 930, t, "shock" if got else "happy", mix((400, 1160), (575, 935), reach), (500, 1090), 1.05, 0.8, 1385)
    rod(st, (500, 1090), (690, 620), end)
    sock(st, end[0], end[1], 1.35, 0, swing * 0.3)
    for k in range(5):
        v = (t * 1.8 + k / 5) % 1.0
        st.sheet(oval(end[0] - 20 + 22 * k, end[1] + 200 + 260 * v * v, 9, 13), FOAM, 0.1, 3)


def heap_shot(st: Stage, t: float) -> None:
    """Seven more fly up, one after another, and he wears them on feet, hands, and ears."""
    L = cues()
    sky(st, t)
    pier(st)
    bucket(st, 120, 1318)
    u = t - (L[2] - 0.1)
    x, chin = 330, 930
    hands = ((150, 1060 + 14 * math.sin(t * 6)), (510, 1060 - 14 * math.sin(t * 6)))
    man(st, x, chin, t, "happy", hands[0], hands[1], 1.05, 0.0, 1385)
    places = ((258, 1352, -10), (404, 1352, 10), (150, 1030, 150), (510, 1030, -150), (232, 810, 30), (428, 810, -30), (330, 660, 185))
    for i, (px, py, turn) in enumerate(places):
        v = span(u, 0.04 + 0.14 * i, 0.34)
        if v <= 0:
            continue
        sx = mix(900, px, v)
        sy = mix(1400, py, v) - 420 * math.sin(v * math.pi)
        sock(st, sx, sy, 0.72, i + 1, mix(360, turn, v))
    st.sheet(oval(900, 1400, 90 * (1 - span(u, 1.2, 0.3)), 26 * (1 - span(u, 1.2, 0.3))), FOAM, 0.0, 1)


def jumper_shot(st: Stage, t: float) -> None:
    """The jumper comes up with all eight sleeves spread, and then he is in it, warm."""
    L = cues()
    sky(st, t)
    pier(st)
    if t < L[4] - 0.1:
        up = spring((t - L[3] + 0.1) / 0.6)
        man(st, 200, 1000, t, "shock", (170, 1190), (310, 1100), 0.9, 0.9, 1385)
        y = mix(1500, 720, up)
        rod(st, (310, 1100), (480, 560), (600, y))
        jumper(st, 600, y, 1.15, t)
        return
    x, y = 540, 930
    man(st, x, y - 20, t, "bliss", None, None, 1.2, 0.0, 1385)
    jumper(st, x, y + 14, 1.15, t)


def below_shot(st: Stage, t: float) -> None:
    """Under the sea: an empty washing line with its pegs, and beside it an octopus that hugs itself and shivers."""
    L = cues()
    st.sheet(box(-300, -300, 1380, 2200), DEEP, 0.0, 1, 0.0)
    for i in range(22):
        v = (t * 0.12 + i * 0.173) % 1.0
        st.line(oval((i * 193) % 1080, 1700 - 1300 * v, 9 + i % 4 * 3, 9 + i % 4 * 3), FOAM, 4, 0.6)
    st.sheet(spline([(-300, 1520), (260, 1480), (760, 1530), (1380, 1490), (1380, 2200), (-300, 2200)], steps=8), (196, 164, 120), 0.3, 12)
    for x in (90, 990):
        st.line([(x, 1540), (x, 690)], WOOD_DARK, 26)
    sag = [(90, 710), (540, 780 + 8 * math.sin(t * 2)), (990, 710)]
    st.line(spline(sag, closed=False), WHITE, 7)
    for i, px in enumerate((200, 310, 420, 540, 660, 770, 880, 940)):
        py = 710 + 70 * math.sin((px - 90) / 900 * math.pi) + 6 * math.sin(t * 3 + i)
        st.sheet(box(px - 11, py - 24, px + 11, py + 34), WOOD, 0.3, 6)
        st.line([(px, py - 4), (px, py + 32)], WOOD_DARK, 4)
    x, y = 540, 1130
    arms = []
    for i in range(8):
        side = -1 if i < 4 else 1
        k = i % 4
        arms.append([(x + side * 60, y + 80), (x + side * (230 - 20 * k), y + 90 + 75 * k), (x - side * (90 - 20 * k), y + 60 + 70 * k + 10 * math.sin(t * 9 + i))])
    reach = span(t, L[6], 0.5)
    if reach > 0:
        along = 760 - 420 * span(t, L[6] + 0.5, 1.0)
        tip = (mix(x + 200, along, reach), mix(y + 120, 778, reach))
        arms[7] = [(x + 80, y + 40), (mix(x + 250, x + 290, reach), mix(y + 150, 940, reach)), tip]
    octopus(st, x, y, 1.15, t, "shock" if t >= L[6] + 1.0 else "cold", 0.9 - 1.8 * span(t, L[6] + 0.5, 1.0) if reach > 0 else 0.0, 1.0, arms)


def rise_shot(st: Stage, t: float) -> None:
    """It comes up beside the pier, blue with cold, and looks at him."""
    L = cues()
    sky(st, t)
    up = spring((t - L[7] + 0.1) / 0.8)
    octopus(st, 800, mix(1800, 1070, up), 0.82, t, "cold", -0.9, 1.0)
    st.sheet(box(640, 1300, 1380, 2200), SEA, 0.0, 1, 0.0)
    for k in range(3):
        st.line(oval(800, 1320 + 40 * k, 150 + 60 * k + 12 * math.sin(t * 5), 30 + 10 * k), FOAM, 8, 0.7 - 0.2 * k)
    pier(st)
    man(st, 300, 950, t, "shock", None, None, 1.05, 1.0, 1385)
    jumper(st, 300, 1012, 0.85, t)


def count_shot(st: Stage, t: float) -> None:
    """He counts its eight arms, one by one, and then his eight sleeves."""
    L = cues()
    sky(st, t)
    second = t >= L[9] - 0.05
    start = L[9] if second else L[8]
    lit = max(0, min(8, int((t - start) / 0.13) + 1))
    x, y = 540, 900
    if second:
        man(st, x, y - 40, t, "shock", None, None, 1.2, 0.0)
        jumper(st, x, y, 1.3, t)
    else:
        octopus(st, x, y, 1.15, t, "cold", 0.0, 1.0)
    for i in range(lit):
        tip = spread(x, y + (195 if second else 80), i, 390 if second else 380, t, 0.5 if second else 1.0)[-1]
        a = math.radians(mix(196, -16, i / 7))
        px, py = tip[0] + 30 * math.cos(a), tip[1] + 40 * math.sin(a)
        px = min(930.0, max(110.0, px))
        pop = 0.6 + 0.4 * spring((t - start - 0.13 * i) / 0.3)
        st.sheet(oval(px, py, 46 * pop, 46 * pop), WHITE, 0.35, 8)
        number(st, px, py, i + 1, 40 * pop)


DIGITS = {
    1: [[(-0.2, -0.6), (0.1, -0.9), (0.1, 0.9)]],
    2: [[(-0.5, -0.5), (0, -0.9), (0.5, -0.5), (0.3, 0), (-0.5, 0.9), (0.55, 0.9)]],
    3: [[(-0.5, -0.9), (0.5, -0.9), (0, -0.15), (0.5, 0.25), (0.3, 0.85), (-0.5, 0.8)]],
    4: [[(0.25, 0.9), (0.25, -0.9), (-0.6, 0.35), (0.6, 0.35)]],
    5: [[(0.5, -0.9), (-0.4, -0.9), (-0.45, -0.1), (0.2, -0.2), (0.55, 0.3), (0.2, 0.9), (-0.5, 0.75)]],
    6: [[(0.35, -0.9), (-0.3, -0.2), (-0.45, 0.5), (0, 0.9), (0.45, 0.45), (0, 0.05), (-0.4, 0.35)]],
    7: [[(-0.5, -0.9), (0.55, -0.9), (-0.15, 0.9)]],
    8: [[(0, -0.9), (-0.42, -0.5), (0, -0.05), (0.48, 0.45), (0, 0.9), (-0.48, 0.45), (0, -0.05), (0.42, -0.5), (0, -0.9)]],
}


def number(st: Stage, x: float, y: float, n: int, size: float) -> None:
    """A digit drawn in ink strokes."""
    for stroke in DIGITS[n]:
        st.line([(x + u * size * 0.7, y + v * size * 0.75) for u, v in stroke], INK, size * 0.2)


def give_shot(st: Stage, t: float) -> None:
    """He lifts the jumper off, slowly, holds it a moment, and hands it over; the octopus turns rosy."""
    L = cues()
    sky(st, t)
    u = t - L[10]
    lift, over = span(u, 0.0, 0.8), span(u, 1.0, 0.5)
    warm = span(u, 1.4, 0.35)
    octopus(st, 800, 1080, 0.82, t, "happy" if warm > 0.5 else "cold", -0.9, 1.0 - warm)
    st.sheet(box(640, 1300, 1380, 2200), SEA, 0.0, 1, 0.0)
    pier(st)
    jx = mix(300, 800, over)
    jy = mix(mix(1012, 560, lift), 1150, over)
    held = over < 0.6
    hands = ((jx - 110, jy + 110), (jx + 110, jy + 110)) if held else ((190, 1180), (420, 1180))
    man(st, 300, 950, t, "flat" if u < 1.0 else "happy", None, None, 1.05, 0.6, 1385, cold=lift > 0.7)
    jumper(st, jx, jy, mix(0.85, 0.72, over), t)
    for side, to in zip((-1, 1), hands):
        if held:
            root = (300 + side * 90, 1034)
            st.sheet(tube([root, ((root[0] + to[0]) / 2 + side * 60, (root[1] + to[1]) / 2 + 30), to], [36, 28, 18])[0], UNDIES, 0.3, 8)
            hand(st, to[0], to[1], 0.5, -side * 30, COLD if lift > 0.7 else SKIN, side)


def night_shot(st: Stage, t: float) -> None:
    """Night on the pier: he shivers beside it, and then all eight sleeves close round him."""
    L = cues()
    sky(st, t, 1.0)
    pier(st)
    close = span(t, L[12] + 0.1, 0.9)
    ox = mix(830, 610, close)
    bucket(st, 80, 1318)
    warm = close > 0.7
    octopus(st, ox, 1080, 0.82, t, "bliss" if warm else "happy", -0.8)
    if close <= 0:
        jumper(st, ox, 1165, 0.74, t)
    else:
        # Four sleeves reach round behind him and four across his knees and belly; none comes near his neck.
        fan = [spread(ox, 1276, i, 222, t, 0.5) for i in range(8)]
        ends = [(140, 1040), (130, 1120), (140, 1200), (160, 1280), (215, 1150), (225, 1230), (245, 1310), (300, 1385)]
        mids = [(330, 1010), (320, 1100), (310, 1200), (330, 1300), (450, 1175), (450, 1285), (470, 1390), (500, 1470)]
        lines = [[(ox - 50, 1180 + 14 * (i % 4)), mix(fan[i][1], mids[i], close), mix(fan[i][2], ends[i], close)] for i in range(8)]
        jumper(st, ox, 1165, 0.74, t, lines[:4])
    man(st, 330, 960, t, "bliss" if warm else "cold", (250, 1180), (410, 1180), 1.0, 0.7, 1385, cold=close < 0.7)
    if close > 0:
        for line in lines[4:]:
            limb(st, line, 21, JUMPER, BAND)
    for k in range(3):
        v = (t - L[12] - 1.0 - 0.3 * k) / 1.2
        if 0 < v < 1:
            x, y = 470 + 70 * k, 800 - 160 * v
            r = 24
            st.sheet(spline([(x, y + r), (x - r, y - r * 0.2), (x - r * 0.5, y - r), (x, y - r * 0.4), (x + r * 0.5, y - r), (x + r, y - r * 0.2)], steps=6), (232, 96, 96), 0.2, 5, 0.2, 1 - v)


def ask_shot(st: Stage, t: float) -> None:
    """Under the invitation: he casts again, and up comes something new with its owner right behind it."""
    L = cues()
    sky(st, t, 1.0 - span(t, L[13], 0.8))
    pier(st)
    bucket(st, 80, 1318)
    up = spring((t - L[14] - 0.2) / 0.7)
    owner = spring((t - L[15]) / 0.7)
    end = (700 + 30 * math.sin(t * 4), mix(1500, 830, up))
    # At the address the owner takes its boot back off the line.
    reach, away = span(t, L[16] + 0.15, 0.45), span(t, L[16] + 0.75, 0.6)
    boot = mix(end, (850.0, 1090.0), away)
    man(st, 300, 950, t, "shock" if up > 0.3 and (t < L[15] or reach > 0.5) else "happy", (380, 1180), (470, 1100), 1.0, 0.9, 1385)
    rod(st, (470, 1100), (640, 650), end if away <= 0 else (end[0], end[1] + 40 * math.sin(t * 14) * (1 - away)), hook=reach <= 0)
    if owner > 0.02:
        y = mix(1900, 1240, owner)
        arms = None
        if reach > 0:
            arms = [spread(850, y + 38, i, 182, t) for i in range(8)]
            arms[0] = [(810, y + 20), mix((720.0, y + 60), (boot[0] + 120, boot[1] + 190), reach), mix((650.0, y + 40), (boot[0] + 20, boot[1] + 90), reach)]
    if up > 0.05:
        # A lone boot: what somebody else is missing.
        x, by = boot
        st.sheet(spline([(x - 50, by), (x + 40, by), (x + 40, by + 90), (x + 110, by + 130), (x + 100, by + 170), (x - 50, by + 170)], steps=4), (92, 120, 74), 0.35, 10)
        st.line([(x - 52, by + 166), (x + 100, by + 166)], INK, 14)
    if owner > 0.02:
        octopus(st, 850, y, 0.55, t, "happy" if away > 0.8 else "angry", -0.9, arms=arms)
        night = 1.0 - span(t, L[13], 0.8)
        st.sheet(box(660, 1420, 1380, 2200), tuple(int(v) for v in mix(SEA, DEEP, night)), 0.0, 1, 0.0)


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds: the shot the spoken line asks for, pushing slowly in."""
    L = cues()
    shots = (
        (0.0, first_shot, 500, 1030, 1.16), (L[2] - 0.1, heap_shot, 480, 1040, 1.12), (L[3] - 0.1, jumper_shot, 540, 1040, 1.08),
        (L[5] - 0.1, below_shot, 540, 1100, 1.0), (L[7] - 0.1, rise_shot, 540, 1090, 1.02), (L[8] - 0.1, count_shot, 540, 1040, 1.0),
        (L[10] - 0.1, give_shot, 540, 1040, 1.02), (L[11] - 0.1, night_shot, 500, 1070, 1.08), (L[13] - 0.1, ask_shot, 540, 1060, 1.02),
    )
    start, scene, x, y, z = [s for s in shots if t >= s[0]][-1]
    st = Stage(x, y, z * (1.0 + 0.012 * min(5.0, t - start)))
    scene(st, t)
    return np.clip(st.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def socks(ctx: Ctx, el: Element) -> None:
    """V170's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"socks": socks}
