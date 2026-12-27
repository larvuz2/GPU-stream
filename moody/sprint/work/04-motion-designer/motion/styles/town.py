# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V151's one kind, `town`: a mapmaker, a copier, a dog, and a town that was only ink.

The cut-paper helpers (`Sheet`, `face`, `arm`, `spline`) are `letter.py`'s, loaded from beside this file. `draw` picks
the shot from the time in seconds, cut to the voice: the two maps, her studio, the dog's tag, the copier, the trap, the
crossroads that fills up (`grow`), the welcome, the hidden places, and the dog's ceremony.
"""

import importlib.util
import math
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_spec = importlib.util.spec_from_file_location("cutpaper", Path(__file__).with_name("letter.py"))
paper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paper)
Sheet, face, arm, span, mix, spline = paper.Sheet, paper.face, paper.arm, paper.span, paper.mix, paper.spline
INK, WHITE, SKIN, WOOD, W, H = paper.INK, paper.WHITE, paper.SKIN, paper.WOOD, paper.W, paper.H

CREAM = (246, 236, 206)
OLIVE = (164, 176, 100)
MOSS = (104, 126, 70)
MUSTARD = (226, 170, 50)
PLUM = (118, 60, 112)
CHERRY = (208, 46, 52)
TEAL = (86, 150, 156)
BISCUIT = (214, 152, 84)
BROWN = (128, 78, 50)
NIGHT = (58, 52, 86)

# Seconds, cut to the voice.
STAIN, DREW, NAMED, NAME, COPY, GOT, BUT, THERE, GROW, BOW, HATS, DOG, SOME, CATCH, COULD, CHAT, CART, OPEN = (
    1.07, 2.16, 4.11, 5.56, 6.26, 7.45, 8.24, 8.58, 9.55, 11.62, 12.43, 15.08, 15.8, 18.98, 20.49, 21.74, 23.52, 24.92)
# She sees that the hats are not for her, then follows their eyes to the dog.
UNSEEN, FOLLOW = 13.3, 14.0


def bob(t: float, k: float = 0.0, amp: float = 4.0) -> float:
    """A slow breath."""
    return math.sin(t * 3 + k) * amp


# ---- people and the dog ------------------------------------------------------------------------------------------


def mapmaker(s, x, y, mood, t, hands, d: int = 1, lean: float = 0.0, k: float = 1.0) -> None:
    """Her: tall, plum coat, mustard beret with a pencil through it, a white streak; `y` is the floor, `k` the size."""
    def p(px, py):
        return (x + px * k + lean * max(0.0, -py / 420), y + py * k)

    for dx in (-34, 34):
        s.stroke([p(dx * 0.7, -130), p(dx, -10)], INK, 24 * k)
        s.oval(*p(dx + 14 * d, -8), 34 * k, 14 * k, BROWN, 0, 3)
    s.poly([p(-52, -340), p(52, -340), p(96, -110), p(30, -96), p(-96, -110)], PLUM, 9, 3)
    s.stroke([p(4 * d, -330), p(10 * d, -110)], INK, 5 * k)
    for j in range(3):
        s.oval(*p(22 * d, -290 + 56 * j), 9 * k, 9 * k, MUSTARD, 0, 2)
    s.stroke([p(0, -365), p(0, -330)], SKIN, 34 * k)
    hx, hy = p(0, -430 + bob(t) / k)
    hair = (74, 46, 58)
    s.oval(hx - d * 34 * k, hy + 12 * k, 66 * k, 82 * k, hair, 8, 3)
    s.oval(hx, hy, 70 * k, 80 * k, SKIN, 0, 3)
    s.poly([(hx - 72 * k, hy + 4 * k), (hx - 64 * k, hy - 62 * k), (hx + 60 * k, hy - 68 * k), (hx + 70 * k, hy - 20 * k), (hx + d * 10 * k, hy - 48 * k)], hair, 0)
    s.stroke([(hx + d * 16 * k, hy - 64 * k), (hx + d * 46 * k, hy - 44 * k)], WHITE, 9 * k)
    face(s, hx, hy, 74 * k, mood, t, d)
    s.oval(hx - d * 8 * k, hy - 82 * k, 92 * k, 36 * k, MUSTARD, 7, 3, -d * 9)
    s.stroke([(hx - d * 8 * k, hy - 112 * k), (hx - d * 4 * k, hy - 128 * k)], INK, 9 * k)
    s.stroke([(hx - d * 80 * k, hy - 110 * k), (hx + d * 30 * k, hy - 66 * k)], (240, 196, 80), 10 * k)
    for side, hand in zip((-1, 1), hands):
        arm(s, p(side * 46, -312), p(*hand), PLUM, 36 * k)


def copier(s, x, y, mood, t, hands, d: int = -1, hat: float = 0.0, pale: float = 0.0, k: float = 1.0) -> None:
    """Him: thin, long-nosed, green eyeshade or bowler (`hat` lifts it), striped waistcoat."""
    def p(px, py):
        return (x + px * k, y + py * k)

    for dx in (-30, 30):
        s.stroke([p(dx * 0.6, -150), p(dx, -10)], NIGHT, 26 * k)
        s.oval(*p(dx + 18 * d, -8), 44 * k, 13 * k, INK, 0)
    s.poly([p(-48, -346), p(48, -346), p(58, -140), p(-58, -140)], MUSTARD, 9, 3)
    for dx in (-28, 0, 28):
        s.stroke([p(dx, -336), p(dx * 1.15, -148)], BROWN, 6 * k)
    s.poly([p(-20, -346), p(20, -346), p(0, -296)], WHITE, 0)
    s.poly([p(-24, -340), p(0, -328), p(24, -340), p(24, -312), p(0, -326), p(-24, -312)], CHERRY, 0, 2)
    s.stroke([p(0, -376), p(0, -344)], SKIN, 28 * k)
    hx, hy = p(0, -444 + bob(t, 2) / k)
    skin = tuple(int(v) for v in mix(SKIN, (226, 232, 226), pale))
    s.oval(hx, hy, 62 * k, 86 * k, skin, 7, 3)
    s.poly([(hx + d * 26 * k, hy - 2 * k), (hx + d * 112 * k, hy + 22 * k), (hx + d * 30 * k, hy + 32 * k)], skin, 0, 3)
    face(s, hx - d * 4 * k, hy - 6 * k, 64 * k, mood, t, d)
    for side in (-1, 1):
        s.stroke([(hx + d * 18 * k, hy + 36 * k), (hx + d * 18 * k + side * 40 * k, hy + 34 * k), (hx + d * 18 * k + side * 52 * k, hy + 20 * k)], INK, 7 * k)
    top = hy - 70 * k - 120 * hat * k
    s.oval(hx + d * 34 * hat * k, top, 94 * k, 17 * k, NIGHT, 5, 3, hat * d * 18)
    s.oval(hx + d * 34 * hat * k, top - 30 * k, 56 * k, 40 * k, NIGHT, 4, 3, hat * d * 18)
    s.stroke([(hx - 50 * k + d * 34 * hat * k, top - 12 * k), (hx + 50 * k + d * 34 * hat * k, top - 12 * k)], CHERRY, 9 * k)
    for side, hand in zip((-1, 1), hands):
        arm(s, p(side * 44, -318), p(*hand), WHITE, 30 * k)


def dog_head(s, x, y, r, t, d: int = 1, happy: bool = False, tag: bool = True) -> None:
    """Biscuit's head, neck, collar, and name tag, the head of radius `r` at `x`, `y`."""
    flop = math.sin(t * 5) * 0.06 * r
    s.poly([(x - 0.62 * r, y + 0.5 * r), (x + 0.62 * r, y + 0.5 * r), (x + 0.78 * r, y + 1.7 * r), (x - 0.78 * r, y + 1.7 * r)], BISCUIT, 8, 3)
    s.oval(x, y, r, 0.9 * r, BISCUIT, 9, 3)
    for side in (-1, 1):
        s.oval(x + side * 0.98 * r, y + 0.22 * r + flop * side, 0.33 * r, 0.82 * r, BROWN, 7, 3, -side * 20)
    s.oval(x + d * 0.1 * r, y + 0.36 * r, 0.56 * r, 0.42 * r, (240, 206, 154), 4, 3)
    blink = (t % 2.9) < 0.12
    for side in (-1, 1):
        ex, ey = x + side * 0.38 * r, y - 0.2 * r
        if happy or blink:
            s.stroke([(ex - 0.13 * r, ey + 0.04 * r), (ex, ey - 0.08 * r), (ex + 0.13 * r, ey + 0.04 * r)], INK, 0.07 * r)
        else:
            s.oval(ex, ey, 0.13 * r, 0.14 * r, INK, 0)
            s.oval(ex + 0.04 * r, ey - 0.05 * r, 0.04 * r, 0.04 * r, WHITE, 0)
        s.stroke([(ex - 0.13 * r, ey - 0.26 * r), (ex + 0.13 * r, ey - 0.3 * r - side * 0.03 * r)], BROWN, 0.07 * r)
    s.oval(x + d * 0.12 * r, y + 0.2 * r, 0.2 * r, 0.14 * r, INK, 0)
    s.stroke([(x + d * 0.12 * r, y + 0.3 * r), (x + d * 0.12 * r, y + 0.5 * r)], INK, 0.04 * r)
    if happy:
        s.oval(x + d * 0.14 * r, y + 0.68 * r, 0.14 * r, 0.2 * r, (232, 110, 120), 0, 3)
    s.stroke([(x + d * 0.12 * r - 0.2 * r, y + 0.5 * r), (x + d * 0.12 * r, y + 0.58 * r), (x + d * 0.12 * r + 0.2 * r, y + 0.5 * r)], INK, 0.045 * r)
    s.stroke([(x - 0.68 * r, y + 0.93 * r), (x, y + 1.1 * r), (x + 0.68 * r, y + 0.93 * r)], CHERRY, 0.19 * r)
    if tag:
        sway = math.sin(t * 4) * 0.05 * r
        s.oval(x + sway, y + 1.52 * r, 0.74 * r, 0.36 * r, (250, 206, 70), 8, 4)
        s.text("BISCUIT", x + sway, y + 1.53 * r, 0.27 * r)


def dog(s, x, y, r, t, d: int = 1, happy: bool = True, chain: float = 0.0) -> None:
    """The whole dog sitting on `y`: long body, short legs, a wagging tail; `chain` drops the mayor's chain on."""
    wag = math.sin(t * 14) * 0.45 * r
    s.stroke([(x - d * 1.3 * r, y - 0.7 * r), (x - d * 2.0 * r, y - 1.2 * r), (x - d * 2.1 * r + wag, y - 1.9 * r)], BROWN, 0.3 * r)
    s.oval(x - d * 0.55 * r, y - 0.75 * r, 1.25 * r, 0.72 * r, BISCUIT, 8, 3, -d * 14)
    for dx in (-1.25, -0.5, 0.25, 0.8):
        s.stroke([(x + d * dx * r, y - 0.55 * r), (x + d * dx * r, y - 0.12 * r)], BISCUIT, 0.34 * r)
        s.oval(x + d * (dx * r + 0.1 * r), y - 0.08 * r, 0.27 * r, 0.14 * r, (240, 206, 154), 0, 3)
    hy = y - 2.2 * r + bob(t, 1, 0.04 * r)
    dog_head(s, x + d * 0.2 * r, hy, r, t, d, happy, False)
    s.oval(x + d * 0.2 * r, hy + 1.32 * r, 0.62 * r, 0.3 * r, (250, 206, 70), 4, 3)
    s.text("BISCUIT", x + d * 0.2 * r, hy + 1.33 * r, 0.24 * r)
    if chain > 0:
        drop = (1 - chain) * -3 * r
        cx = x + d * 0.2 * r
        pts = [(cx + 0.92 * r * math.sin(a), hy + 0.72 * r + 1.15 * r * math.cos(a) + drop) for a in np.linspace(-1.25, 1.25, 15)]
        for p in pts:
            s.oval(p[0], p[1], 0.11 * r, 0.11 * r, (250, 206, 70), 2, 3)
        s.oval(cx, hy + 1.95 * r + drop, 0.3 * r, 0.3 * r, (250, 206, 70), 5, 4)
        s.oval(cx, hy + 1.95 * r + drop, 0.12 * r, 0.12 * r, CHERRY, 0)


def townie(s, x, y, t, who: int, look: int = 0, hat: float = 0.0, mood: str = "happy", k: float = 1.0, sits: bool = False) -> None:
    """A townsperson: a baker, an old gardener, or a child, each with a hat that `hat` lifts off."""
    coat = (TEAL, BROWN, CHERRY)[who]
    size = (1.0, 0.95, 0.72)[who] * k
    for dx in (-24, 24):
        knee = [(x + dx * 2.6 * size, y - 56 * size), (x + dx * 2.6 * size, y + 30 * size)]
        s.stroke([(x + dx * size, y - 100 * size), *(knee if sits else [(x + dx * size, y - 8)])], INK, 26 * size)
    wide = (92, 66, 72)[who]
    s.poly([(x - 42 * size, y - 270 * size), (x + 42 * size, y - 270 * size), (x + wide * size, y - 86 * size), (x - wide * size, y - 86 * size)], coat, 8, 3)
    if who == 0:
        s.rect(x - 34 * size, y - 210 * size, x + 34 * size, y - 92 * size, WHITE, 0, 3)
    hy = y - 332 * size + bob(t, who * 2)
    s.oval(x, hy, 62 * size, 64 * size, (SKIN, (214, 160, 120), SKIN)[who], 6, 3)
    if who == 1:
        for side in (-1, 1):
            s.oval(x + side * 24 * size + look * 8, hy + 26 * size, 30 * size, 13 * size, (232, 232, 228), 0, 3, side * 16)
    face(s, x, hy - 2 * size, 62 * size, mood, t, look)
    top = hy - 56 * size - 80 * hat * size
    side = hat * (1 if who else -1) * 56 * size
    color = (WHITE, (200, 160, 80), PLUM)[who]
    if who == 0:
        for ox in (-30, 0, 30):
            s.oval(x + side + ox * size, top - 34 * size, 30 * size, 32 * size, color, 4, 3)
        s.rect(x + side - 44 * size, top - 26 * size, x + side + 44 * size, top + 6 * size, color, 3, 3)
    else:
        s.oval(x + side, top, 78 * size, 17 * size, color, 4, 3, hat * 20)
        s.oval(x + side, top - 22 * size, 44 * size, 30 * size, color, 3, 3, hat * 20)
    hands = [(x - 74 * size, y - 130 * size), (x + 74 * size, y - 130 * size)]
    if hat > 0:
        j = 1 if who else 0
        hands[j] = tuple(mix(hands[j], (x + side * 1.3, top + 10), min(1, hat * 2)))
    for sd, hand in zip((-1, 1), hands):
        arm(s, (x + sd * 38 * size, y - 250 * size), hand, coat, 24 * size)


def reach(s, shoulder, elbow, hand, color, k: float = 1.0) -> None:
    """A sleeve bent at the elbow, its cuff, and the hand: an arm that stretches across a map."""
    s.stroke([shoulder, elbow, hand], INK, 52 * k)
    s.stroke([shoulder, elbow, hand], color, 40 * k)
    cuff = tuple(mix(elbow, hand, 0.8))
    s.stroke([cuff, tuple(mix(elbow, hand, 0.9))], CHERRY, 44 * k)
    s.oval(*hand, 30 * k, 28 * k, SKIN, 0, 3)


# ---- places ------------------------------------------------------------------------------------------------------


def stain(s, x, y, r, amount: float = 1.0) -> None:
    """A coffee ring with its three drops, the same on both maps."""
    if amount <= 0:
        return
    color = (156, 106, 66)
    a = np.linspace(-1.4, -1.4 + 6.0 * amount, 46)
    s.stroke([(x + r * math.cos(v) * (1 + 0.05 * math.sin(3 * v)), y + r * math.sin(v)) for v in a], color, r * 0.17)
    for dx, dy, q in ((1.35, 0.35, 0.16), (1.6, 0.75, 0.09), (-1.2, -0.9, 0.11)):
        s.oval(x + dx * r, y + dy * r, q * r, q * r, color, 0)


def house_small(s, x, y, w, color, roof) -> None:
    """A little house standing on `y`."""
    s.rect(x - w / 2, y - w * 0.8, x + w / 2, y, color, 7, 3)
    s.poly([(x - w * 0.66, y - w * 0.78), (x, y - w * 1.34), (x + w * 0.66, y - w * 0.78)], roof, 6, 3)
    s.rect(x - w * 0.12, y - w * 0.4, x + w * 0.12, y, BROWN, 0, 2)
    for side in (-1, 1):
        s.rect(x + side * w * 0.3 - w * 0.1, y - w * 0.62, x + side * w * 0.3 + w * 0.1, y - w * 0.42, (250, 214, 100), 0, 2)


def tree(s, x, y, r, t) -> None:
    """One round tree that sways."""
    sway = math.sin(t * 2.2 + x) * r * 0.07
    s.stroke([(x, y), (x + sway * 0.4, y - r * 1.3)], BROWN, r * 0.26)
    for dx, dy, q in ((0, -1.9, 0.82), (-0.6, -1.45, 0.6), (0.62, -1.5, 0.58)):
        s.oval(x + dx * r + sway, y + dy * r, q * r, q * r, MOSS, 7, 3)


def settlers(s, x, y, u, t, how: int) -> None:
    """Tiny people at the crossroads, never mentioned: one, then two and a bench, then a hut too."""
    if how >= 3:
        house_small(s, x - 2.6 * u, y - 0.4 * u, 1.5 * u, (200, 160, 110), BROWN)
    if how >= 2:
        s.rect(x - 2.2 * u, y + 1.55 * u, x - 0.2 * u, y + 1.8 * u, WOOD, 4, 2)
    for j, color in enumerate((PLUM, TEAL, CHERRY)[: min(how, 2)]):
        px, py = x - (1.7 - 1.1 * j) * u, y + 1.5 * u + bob(t, j * 2, 0.08 * u)
        s.poly([(px - 0.45 * u, py + 0.6 * u), (px, py - 0.5 * u), (px + 0.45 * u, py + 0.6 * u)], color, 4, 2)
        s.oval(px, py - 0.7 * u, 0.34 * u, 0.34 * u, SKIN, 0, 2)


def chart(s, x0, y0, x1, y1, t, name: str = "", letters: float = 7, stained: float = 1.0, drawn: float = 1.0, lines: bool = True) -> None:
    """The invented country on a sheet: sea, river, hills, two roads that cross, one tree, and the town's name."""
    w, h = x1 - x0, y1 - y0

    def at(u, v):
        return (x0 + u * w, y0 + v * h)

    s.rect(x0, y0, x1, y1, CREAM, 18, 4)
    s.poly([at(0, 0), at(0.3, 0), at(0.22, 0.14), at(0.1, 0.2), at(0.13, 0.33), at(0, 0.4)], (150, 196, 196), 0, 3)
    s.poly([at(0.55, 1), at(0.66, 0.86), at(0.84, 0.84), at(1, 0.72), at(1, 1)], OLIVE, 0, 3)
    river = spline([at(0.2, 0.16), at(0.36, 0.3), at(0.3, 0.52), at(0.12, 0.66), at(0.16, 0.86), at(0.06, 1.0)], 12)
    s.stroke(river[: max(2, int(len(river) * drawn))], TEAL, w * 0.025)
    for u, v, r in ((0.72, 0.16, 0.09), (0.84, 0.21, 0.07), (0.62, 0.2, 0.06)):
        if drawn > 0.5:
            s.poly([at(u - r, v), at(u, v - r * 1.2 * w / h), at(u + r, v)], (176, 146, 106), 4, 3)
    if lines:
        road = [at(0.04, 0.52), at(0.4, 0.57), at(0.62, 0.55), at(0.97, 0.45)]
        lane = [at(0.55, 0.04), at(0.6, 0.3), at(0.62, 0.55), at(0.5, 0.96)]
        for p in (road, lane):
            line = spline(p, 16)
            s.stroke(line[: max(2, int(len(line) * drawn))], (176, 122, 80), w * 0.014)
    if drawn > 0.8:
        tree(s, *at(0.73, 0.5), w * 0.035, t)
    stain(s, *at(0.27, 0.77), w * 0.09, stained)
    if name:
        word = name[: int(letters)]
        if word:
            size = w * 0.11
            full = paper.lettering(name, max(8, round(size * s.z))).shape[1] / s.z
            part = paper.lettering(word, max(8, round(size * s.z))).shape[1] / s.z
            cx, cy = at(0.64, 0.68)
            cx = min(cx, x1 - full / 2 - 16)
            s.text(word, cx - full / 2 + part / 2, cy, size, CHERRY)
        s.oval(*at(0.62, 0.55), w * 0.022, w * 0.022, CHERRY, 0, 3)


def pen(s, x, y, color, t) -> None:
    """A dip pen whose nib is at `x`, `y`."""
    s.stroke([(x, y), (x + 40, y - 70)], INK, 14)
    s.stroke([(x + 34, y - 60), (x + 130, y - 225)], color, 30)
    s.oval(x + 134, y - 232, 17, 17, INK, 0)


def desk(s, color=WOOD) -> None:
    """A table top seen from above, its boards filling the frame."""
    s.img[:] = color
    for y in range(-200, 2400, 190):
        s.stroke([(-400, y), (1500, y + 14)], (138, 86, 56), 6)
        for x in range((y % 7) * 90, 1100, 430):
            s.stroke([(x, y + 4), (x, y + 190)], (138, 86, 56), 5)


def bunting(s, x0, y0, x1, y1, sag, t, up: float = 1.0) -> None:
    """A string of flags."""
    pts = [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + sag * math.sin(u * math.pi)) for u in np.linspace(0, up, 30)]
    s.stroke(pts, INK, 5)
    for k, (x, y) in enumerate(pts[1::3]):
        swing = math.sin(t * 6 + k) * 7
        s.poly([(x - 24, y), (x + 24, y), (x + swing, y + 56)], (CHERRY, MUSTARD, TEAL, PLUM, WHITE)[k % 5], 4, 2)


def street(s, t, flags: float = 1.0) -> None:
    """The town's square: sky, hills, four houses, the pavement."""
    s.rect(-600, -600, 1700, 2600, (172, 214, 220), 0)
    for k, (cx, cy) in enumerate(((150, 560), (890, 500))):
        dx = math.sin(t * 0.5 + k) * 60
        for ox, oy, r in ((0, 0, 60), (60, 10, 44), (-60, 14, 40)):
            s.oval(cx + dx + ox, cy + oy, r, r * 0.68, WHITE, 0)
    s.poly([(-600, 1010), (80, 760), (460, 920), (840, 720), (1700, 960), (1700, 1300), (-600, 1300)], OLIVE, 0, 3)
    for x, w, c, r in ((60, 210, (240, 206, 190), CHERRY), (320, 180, (250, 226, 160), TEAL), (770, 190, (206, 220, 232), PLUM), (1040, 230, (232, 214, 180), BROWN)):
        house_small(s, x, 1150, w, c, r)
    s.rect(-600, 1150, 1700, 2600, (214, 190, 150), 0, 3)
    for y in range(1200, 1980, 90):
        for x in range(-100 + (y // 90 % 2) * 70, 1200, 140):
            s.oval(x, y, 52, 24, (196, 170, 132), 0)
    if flags > 0:
        bunting(s, -40, 620, 1120, 640, 100, t, flags)


def banner(s, x, y, t) -> None:
    """The sign that says where this is."""
    wave = math.sin(t * 3) * 6
    for side in (-1, 1):
        s.stroke([(x + side * 360, y - 80), (x + side * 372, y + 400)], BROWN, 22)
    s.poly([(x - 380, y - 100 + wave), (x + 380, y - 100 - wave), (x + 380, y + 100 - wave), (x - 380, y + 100 + wave)], CREAM, 16, 5)
    s.text("WELCOME TO", x, y - 45, 58)
    s.text("BISCUIT", x, y + 36, 108, CHERRY)


# ---- shots -------------------------------------------------------------------------------------------------------


def two_maps(t: float) -> np.ndarray:
    """Her map and his copy, side by side: his pen finishes a road, then his cup prints the same stain."""
    s = Sheet((540, 965 - 10 * t, 1.04 + 0.03 * t))
    desk(s)
    drawn = min(1.0, 0.42 + t / 1.5)
    press = span(t, 0.85, 0.2) - span(t, 1.25, 0.25)
    nib = mix((690, 1400), (880, 1150), min(1, t / 0.85)) + (12 * math.sin(t * 40), 9 * math.cos(t * 33))
    cup = (555 + 0.27 * 470, 880 + 0.77 * 640 - 190 * (1 - press))
    mapmaker(s, 290, 1250, "angry" if t > 1.3 else "flat", t, [(-90, -250), (90, -250)], 1, 14, 1.35)
    copier(s, 800, 1260, "happy", t, [(-90, -220), (80, -220)], -1, 0, 0, 1.3)
    chart(s, 50, 880, 520, 1520, t, "", 0, 1.0, 1.0)
    chart(s, 555, 880, 1025, 1520, t, "", 0, span(t, STAIN, 0.12), drawn)
    if t < 0.95:
        reach(s, (866, 862), (1010, 1130), (nib[0] + 70, nib[1] - 90), WHITE)
        pen(s, nib[0], nib[1], MUSTARD, t)
    if 0.7 < t < 1.6:
        cx, cy = cup
        reach(s, (866, 862), (1010, 1200), (cx + 84, cy + 8), WHITE)
        s.oval(cx, cy, 56, 56, WHITE, 26 * (1 - press) + 4, 5)
        s.oval(cx, cy, 38, 38, (110, 68, 44), 0)
        s.stroke([(cx + 52, cy - 14), (cx + 92, cy), (cx + 52, cy + 26)], WHITE, 15)
    return s.img


def studio(t: float) -> np.ndarray:
    """Her empty crossroads, the pen going in, and the dog's head on the table."""
    k = span(t, DREW + 0.2, 1.2)
    s = Sheet(tuple(mix((540, 960, 1.0), (630, 1000, 1.45), k)))
    desk(s)
    chart(s, 100, 560, 980, 1500, t)
    cx, cy = 100 + 0.62 * 880, 560 + 0.55 * 940
    if t > 3.0:
        settlers(s, cx - 40, cy, 46, t, 1)
    if t < 3.0:
        ring = 1 + 0.16 * math.sin(t * 9)
        s.stroke([(cx + 96 * ring * math.cos(a), cy + 96 * ring * math.sin(a)) for a in np.linspace(0, 6.3, 40)], CHERRY, 7)
    else:
        u = span(t, 3.0, 0.9)
        for j, (dx, w) in enumerate(((-70, 62), (30, 76), (-30, 52))):
            q = span(t, 3.05 + 0.25 * j, 0.2)
            if q > 0:
                house_small(s, cx + dx, cy - 14 + (j == 2) * 90, w * q, WHITE, CHERRY)
        pen(s, cx - 80 + 150 * u + 8 * math.sin(t * 40), cy + 10 + 14 * math.sin(t * 23) + 90 * (u > 0.7), PLUM, t)
    rise = span(t, 3.3, 0.5)
    dog_head(s, 420, 1640 - 300 * rise, 105, t, 1, False, False)
    return s.img


def tag(t: float) -> np.ndarray:
    """The tag, large, and then the same word going onto the map."""
    if t < NAME - 0.25:
        s = Sheet((540, 1010 + 50 * span(t, NAMED, 1.0), 1.0 + 0.09 * span(t, NAMED, 1.2)))
        s.img[:] = PLUM
        mapmaker(s, 900, 1700, "bliss", t, [(-240, -300), (60, -150)], -1, -20, 1.25)
        dog_head(s, 470, 830 + bob(t, 0, 8), 250, t, 1, t > 4.7)
        return s.img
    s = Sheet((630, 1000, 1.45 + 0.1 * span(t, NAME, 0.6)))
    desk(s)
    n = 7 * min(1.0, (t - NAME + 0.25) / 0.55)
    chart(s, 100, 560, 980, 1500, t, "Biscuit", n)
    for dx, dy, w in ((-70, -14, 62), (30, -14, 76), (-30, 76, 52)):
        house_small(s, 646 + dx, 1077 + dy, w, WHITE, CHERRY)
    settlers(s, 590, 985, 46, t, 2)
    if n < 7:
        pen(s, 560 + 27 * n, 1205 + 10 * math.sin(t * 40), PLUM, t)
    return s.img


def traced(t: float) -> np.ndarray:
    """He traces it, letter by letter, stain and all."""
    n = 7 * min(1.0, (t - COPY) / 0.85)
    s = Sheet((560, 1040, 1.1 + 0.06 * span(t, COPY, 1.1)))
    desk(s, (84, 74, 100))
    copier(s, 780, 1300, "happy", t, [(-160, -210), (60, -230)], -1, 0, 0, 1.2)
    chart(s, 110, 1030, 950, 1620, t, "Biscuit", n)
    settlers(s, 110 + 0.62 * 840 - 60, 1030 + 0.55 * 590 - 90, 44, t, 3)
    x, y = 420 + 66 * n, 1455 + 14 * math.sin(t * 36)
    if t < GOT - 0.1:
        reach(s, (833, 918), (1000, 1200), (x + 72, y - 92), WHITE, 1.1)
        pen(s, x, y, MUSTARD, t)
    return s.img


def got_you(t: float) -> np.ndarray:
    """Her finger comes down on the name."""
    hit = span(t, GOT, 0.14)
    shake = 16 * math.sin(t * 80) * max(0.0, 1 - (t - GOT - 0.12) / 0.3) * (t > GOT + 0.12)
    s = Sheet((540 + shake, 960, 1.04 + 0.05 * hit))
    desk(s, (84, 74, 100))
    mapmaker(s, 250, 1030, "angry", t, [(-70, -200), (60, -260)], 1, 40 * hit)
    copier(s, 830, 1040, "shock", t, [(-120, -330), (80, -340)], -1, 0.25 * hit, 0.8 * hit)
    chart(s, 110, 880, 950, 1540, t, "Biscuit")
    tip = tuple(mix((420, 850), (765, 1300), hit))
    arm(s, (280, 900), (tip[0] - 40, tip[1] - 55), PLUM, -40)
    s.stroke([(tip[0] - 40, tip[1] - 55), tip], INK, 34)
    s.stroke([(tip[0] - 40, tip[1] - 55), tip], SKIN, 25)
    dog_head(s, 130, 1420 + bob(t, 0, 10), 82, t, 1, False)
    if t > GOT + 0.12:
        for j in range(9):
            a = math.radians(188 + j * 20)
            s.stroke([(tip[0] + 70 * math.cos(a), tip[1] + 70 * math.sin(a)), (tip[0] + 120 * math.cos(a), tip[1] + 120 * math.sin(a))], CHERRY, 11)
    return s.img


def window(t: float) -> np.ndarray:
    """He lifts his hat and points: the town is out there."""
    k = span(t, THERE, 0.55)
    s = Sheet(tuple(mix((540, 960, 1.0), (460, 830, 1.22), k)))
    s.img[:] = (84, 74, 100)
    view = Sheet((540, 960, 1.0))
    street(view, t)
    for j, who in enumerate((1, 0, 2)):
        townie(view, 260 + 270 * j + 30 * math.sin(t * 2 + j), 1350, t, who, 1, 0, "happy", 0.85)
    small = cv2.resize(view.img[500:1400, 60:1020], None, fx=0.75 * s.z, fy=0.75 * s.z)
    x0, y0 = s.pts((60, 540)) // 8
    h, w = small.shape[:2]
    a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    s.img[b:d, a:c] = small[b - y0 : d - y0, a - x0 : c - x0]
    for seg in (((60, 540), (780, 540)), ((60, 1215), (780, 1215)), ((60, 540), (60, 1215)), ((780, 540), (780, 1215)), ((420, 540), (420, 1215))):
        s.stroke(seg, BROWN, 30)
    pulled = span(t, THERE - 0.15, 0.4)
    for x_in, x_out in ((420, 60), (420, 780)):
        edge = float(mix(x_in, x_out + (40 if x_out < x_in else -40), pulled))
        s.rect(min(edge, x_out), 540, max(edge, x_out), 1215, CHERRY, 10, 4)
        for j in range(1, 4):
            fold = float(mix(x_out, edge, j / 4))
            s.stroke([(fold, 556), (fold, 1200)], (160, 34, 44), 12)
    s.rect(30, 500, 810, 548, BROWN, 8, 4)
    s.rect(30, 1215, 810, 1260, WOOD, 12, 4)
    s.rect(-500, 1560, 1600, 2400, WOOD, 0, 4)
    up = span(t, BUT + 0.1, 0.25)
    point = span(t, THERE - 0.2, 0.3)
    copier(s, 870, 1570, "flat" if t < THERE else "soft", t,
           [tuple(mix((-90, -200), (-330, -470), point)), tuple(mix((80, -200), (110, -610), up))], -1, up, 1 - 0.7 * k)
    mapmaker(s, 160, 1640, "shock" if t > THERE else "angry", t, [(-80, -220), (100, -250)], 1)
    dog_head(s, 450, 1430, 80, t, 1, False)
    return s.img


def grow(t: float) -> np.ndarray:
    """The crossroads from a little above: a reader, a bench, a table, a hut, a street, bunting."""
    u = (t - GROW) / (BOW - GROW)
    s = Sheet(tuple(mix((330, 1290, 2.0), (540, 1060, 1.12), span(t, GROW + 0.35, 1.35))))
    s.img[:] = OLIVE
    for k in range(60):
        x, y = (k * 383) % 1300 - 110, (k * 617) % 1900 + 100
        s.stroke([(x, y), (x + 10, y - 22), (x + 20, y)], MOSS, 6)
    s.stroke([(-200, 1210), (540, 1150), (1300, 1070)], (222, 196, 150), 120)
    s.stroke([(590, 200), (540, 1150), (440, 2100)], (222, 196, 150), 110)
    tree(s, 830, 880, 80, t)

    def pop(at):
        q = span(u, at, 0.08)
        return q * (1 + 0.25 * math.sin(q * math.pi))

    if pop(0.66):
        house_small(s, 200, 820, 210 * pop(0.66), (250, 226, 160), TEAL)
    if pop(0.74):
        house_small(s, 420, 700, 180 * pop(0.74), (240, 206, 190), CHERRY)
    if pop(0.82):
        house_small(s, 900, 1500, 220 * pop(0.82), (206, 220, 232), PLUM)
    if pop(0.46):
        house_small(s, 250, 1010, 170 * pop(0.46), (200, 160, 110), BROWN)
    if pop(0.28):
        q = pop(0.28)
        s.rect(720 - 90 * q, 1300 - 90 * q, 720 + 90 * q, 1300 - 68 * q, WOOD, 8, 3)
        for dx in (-70, 70):
            s.stroke([(720 + dx * q, 1300 - 70 * q), (720 + dx * q, 1300)], BROWN, 14)
        s.oval(700, 1200 - 8 * math.sin(t * 8), 26 * q, 26 * q, WHITE, 4, 3)
    if pop(0.14):
        q = pop(0.14)
        s.rect(170, 1345, 170 + 210 * q, 1375, WOOD, 7, 3)
        s.rect(170, 1280, 170 + 210 * q, 1305, WOOD, 4, 3)
    arrive = span(u, 0.0, 0.16)
    x = float(mix(170, 280, arrive))
    townie(s, x, 1440 + 20 * math.sin(t * 20) * (arrive < 1), t, 1, 1, 0, "flat" if u < 0.3 else "happy", 0.9, arrive >= 1)
    chart(s, x - 75, 1270, x + 75, 1385, t, "Biscuit", 7, 1, 1, False)
    if u > 0.28:
        townie(s, float(mix(1180, 850, span(u, 0.28, 0.14))), 1380, t, 0, -1, 0, "happy", 0.9)
    if u > 0.5:
        townie(s, float(mix(1150, 590, span(u, 0.5, 0.2))), 1520, t, 2, -1, 0, "happy")
    if u > 0.84:
        bunting(s, 60, 640, 1030, 700, 90, t, span(u, 0.84, 0.12))
    return s.img


def welcome(t: float) -> np.ndarray:
    """She bows; they look past her, and the hats come off for the dog."""
    k = span(t, HATS, 0.55)
    s = Sheet(tuple(mix((540, 930, 1.05), (580, 1020, 1.12), k)))
    street(s, t)
    banner(s, 540, 750, t)
    looking = t > HATS - 0.15
    hat = span(t, HATS + 0.15, 0.35)
    look = 2 if looking else -1
    townie(s, 420, 1350, t, 0, look, hat, "soft" if looking else "happy")
    townie(s, 630, 1330, t, 1, look, span(t, HATS + 0.3, 0.35), "soft" if looking else "happy")
    bow = span(t, BOW, 0.35) - span(t, HATS + 0.35, 0.25)
    if bow > 0.4:
        mapmaker(s, 230, 1490, "bliss", t, [(-190, -250), (110, -190)], 1, 130 * bow, 0.92)
    elif t < UNSEEN:
        mapmaker(s, 230, 1490, "bliss", t, [(-150, -370), (150, -370)], 1, 130 * bow)
    elif t < FOLLOW:
        mapmaker(s, 230, 1490, "flat", t, [(-100, -280), (110, -290)], 2)
    else:
        mapmaker(s, 230, 1490, "shock" if t < FOLLOW + 0.6 else "soft", t, [(-80, -190), (190, -260)], 2, 30 * span(t, FOLLOW, 0.3))
    dog(s, 845, 1500, 98, t, -1, True, span(t, FOLLOW + 0.15, 0.35))
    return s.img


def lens(s, x, y, r, inside) -> None:
    """A reading glass at `x`, `y` over the picture `inside` draws at twice the size."""
    big = Sheet(((x - s.cx) * 1.0 + s.cx, y, s.z * 1.9), OLIVE)
    big.cx, big.cy = x, y
    inside(big)
    q = s.pts((x, y)) // 8
    rr = int(r * s.z)
    shift = (int(q[0] - W // 2), int(q[1] - H // 2))
    moved = cv2.warpAffine(big.img, np.float32([[1, 0, shift[0]], [0, 1, shift[1]]]), (W, H), borderValue=CREAM)
    mask = np.zeros((H, W), np.uint8)
    cv2.circle(mask, (int(q[0]), int(q[1])), rr, 255, -1, cv2.LINE_AA)
    m = mask[..., None] / 255
    s.img[:] = (s.img * (1 - m) + moved * m).astype(np.uint8)
    s.stroke([(x + r * 0.7, y + r * 0.7), (x + r * 1.5, y + r * 1.5)], BROWN, 46)
    s.stroke([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 6.3, 60)], (236, 180, 60), 24)


def hidden(t: float) -> np.ndarray:
    """A street map with one lane that is not there, found under a reading glass, and found again on a copy."""

    def streets(s, x0, y0, seed_red: float = 1.0) -> None:
        s.rect(x0, y0, x0 + 860, y0 + 500, CREAM, 16, 4)
        for k in range(1, 6):
            s.stroke([(x0 + 20, y0 + 82 * k), (x0 + 840, y0 + 82 * k + 26 * math.sin(k * 2.1))], (196, 160, 120), 14)
        for k in range(1, 8):
            s.stroke([(x0 + 108 * k, y0 + 20), (x0 + 108 * k + 34 * math.sin(k), y0 + 480)], (196, 160, 120), 14)
        for k in range(14):
            house_small(s, x0 + 56 + (k * 3 % 8) * 108, y0 + 76 + (k * 2 % 5) * 82, 38, WHITE, MOSS)
        lane = [(x0 + 470, y0 + 205), (x0 + 520, y0 + 232), (x0 + 560, y0 + 288), (x0 + 640, y0 + 300)]
        s.stroke(lane, CHERRY if seed_red else (196, 160, 120), 15)
        s.text("Dog Lane", x0 + 600, y0 + 250, 42, CHERRY if seed_red else INK, 14)

    s = Sheet((550, 1010, 1.14 + 0.05 * span(t, SOME, 4.0)) if t < CATCH else (540, 970, 1.0 + 0.03 * span(t, CATCH, 1.5)))
    desk(s)
    if t < CATCH:
        streets(s, 110, 620, span(t, SOME + 1.6, 0.3))
        x = float(np.interp(t, [SOME, SOME + 1.0, SOME + 1.7, CATCH], [240, 440, 700, 705]))
        y = float(np.interp(t, [SOME, SOME + 1.0, SOME + 1.7, CATCH], [720, 990, 880, 875]))
        lens(s, x, y, 205, lambda b: streets(b, 110, 620, span(t, SOME + 1.6, 0.3)))
        mapmaker(s, 230, 1680, "happy", t, [(-80, -220), (140, -330)], 1)
        dog_head(s, 830, 1390 + bob(t, 0, 10), 90, t, -1, t > SOME + 1.9)
    else:
        streets(s, 40, 560, 1)
        streets(s, 60, 1010, span(t, CATCH + 0.45, 0.2))
        hit = span(t, CATCH + 0.55, 0.2)
        for x, y in ((625, 812), (645, 1262)):
            if hit > 0:
                s.stroke([(x + 115 * math.cos(a), y + 75 * math.sin(a)) for a in np.linspace(0, 6.3 * hit, 40)], CHERRY, 12)
        mapmaker(s, 180, 1700, "happy", t, [(-80, -200), (150, -300)], 1)
        copier(s, 920, 1720, "shock" if t > CATCH + 0.55 else "happy", t, [(-160, -250), (40, -200)], -1, span(t, CATCH + 0.7, 0.3) * 0.5)
    return s.img


def ceremony(t: float) -> np.ndarray:
    """The dog on a crate, the flags going up, and a biscuit of the town's own."""
    k = span(t, COULD, 0.5)
    s = Sheet((550, 1090, 1.42 - 0.16 * k + 0.04 * span(t, CHAT, 6.0)))
    street(s, t, span(t, CHAT, 1.2))
    if t > CHAT + 0.8:
        bunting(s, -40, 470, 1120, 500, 70, t, span(t, CHAT + 0.8, 1.0))
    hop = 30 * abs(math.sin(t * 7)) * (t > CART)
    townie(s, 190, 1250, t, 1, 1, hop / 40, "happy")
    townie(s, 900, 1240, t, 2, -1, hop / 30, "happy")
    s.rect(380, 1330, 700, 1490, WOOD, 14, 4)
    for x in (430, 540, 650):
        s.stroke([(x, 1336), (x, 1484)], BROWN, 7)
    dog(s, 520, 1335, 108, t, 1, True, 1)
    come = span(t, CHAT + 0.9, 1.0)
    bx = float(mix(1250, 815, come))
    townie(s, bx, 1520, t, 0, -1, 0, "happy")
    bite = span(t, CART + 0.55, 0.3)
    cx, cy = float(mix(bx - 110, 712, span(t, CART, 0.5))), float(mix(1320, 1130, span(t, CART, 0.5)))
    arm(s, (bx - 40, 1270), (cx + 66, cy + 26), TEAL, 20)
    rim = []
    for a in np.linspace(0, 2 * math.pi, 120, endpoint=False):
        px, py = 88 * math.cos(a), 84 * math.sin(a)
        if bite > 0.5:
            # The bite: the rim draws back in three scallops on the dog's side.
            for bx0, by0 in ((-80, -20), (-62, -56), (-86, 20)):
                while (px - bx0) ** 2 + (py - by0) ** 2 < 30**2:
                    px, py = px * 0.97, py * 0.97
        rim.append((cx + px, cy + py))
    s.poly(rim, BISCUIT, 10, 4)
    for j in range(7):
        a = j * 0.9
        s.oval(cx + 44 * math.cos(a), cy + 42 * math.sin(a), 9, 9, BROWN, 0)
    if bite > 0.5:
        for j in range(6):
            v = (t * 1.6 + j / 6) % 1
            s.oval(cx - 80 - 60 * v + 30 * (j % 3), cy - 20 + 260 * v * v, 9, 8, BISCUIT, 0, 2)
    mapmaker(s, 255, 1590, "happy", t, [(-90, -250 - 40 * math.sin(t * 9)), (80, -255 + 40 * math.sin(t * 9))], 1, 0, 0.85)
    if t > CART:
        for j in range(60):
            v = (t - CART) * 420 + (j * 97) % 800 - 500
            if -40 < v < 1900:
                x = (j * 191) % 1080 + 24 * math.sin(t * 4 + j)
                s.oval(x, v, 13, 7, (CHERRY, MUSTARD, TEAL, PLUM, WHITE)[j % 5], 0, 0, t * 200 + j * 40)
    return s.img


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    shots = ((DREW - 0.05, two_maps), (NAMED - 0.05, studio), (COPY - 0.03, tag), (GOT - 0.05, traced), (BUT - 0.04, got_you),
             (GROW - 0.05, window), (BOW - 0.04, grow), (SOME - 0.06, welcome), (COULD - 0.05, hidden))
    for end, shot in shots:
        if t < end:
            return np.clip(shot(t) * paper.grain(), 0, 255)
    return np.clip(ceremony(t) * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def town(ctx: Ctx, el: Element) -> None:
    """V151's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"town": town}
