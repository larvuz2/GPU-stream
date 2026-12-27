# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V140's one kind, `post`: two neighbors, one wall, and a letter that goes round a whole invented country.

Everything is flat cut shapes drawn with `cv2` in world coordinates and carried to the screen by a view
`(center x, center y, zoom)`, so the two rooms (`rooms`) and the map (`land`) stay sharp at any zoom. The route is
one spline that leaves door 7 and comes back to door 8, one step beside it; `travel` walks the van, the train, and
the ship along it. `draw` picks the shot from the time in seconds.
"""

import math
from functools import lru_cache

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT = "/usr/share/fonts/truetype/arvo/Arvo-Bold.ttf"
INK = (44, 30, 46)
PAPER = (251, 241, 214)
RED = (214, 52, 48)
ROSE = (232, 112, 130)
BLUE = (52, 92, 168)
NAVY = (38, 50, 88)
CAP = (226, 48, 40)
SKIN = (240, 184, 146)
BRASS = (244, 188, 52)
WOOD = (168, 108, 70)
SEA = (70, 164, 176)
LAND = (236, 214, 160)
GREEN = (112, 148, 92)
WHITE = (255, 252, 244)

# Seconds, cut to the voice.
WRITE, AWAY, TRAIN, SHIP, LANDS, ANSWER, ANGRY, LESS, FLOWER = 2.1, 3.7, 4.86, 5.38, 6.22, 7.5, 9.45, 10.1, 12.23
RIVER, STEP, ROOM, TOOT, PEN, AGAIN = 15.15, 17.35, 19.35, 21.45, 22.7, 25.85
# The making up: her nail, the flower pressed, his opening it, and the answer.
NAIL, OPENS, TEA = 10.85, 13.45, 14.1


def ease(u: float) -> float:
    """0 to 1, eased, held outside."""
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def span(t: float, start: float, length: float) -> float:
    """0 before `start`, 1 after `start + length`, eased between."""
    return ease((t - start) / length)


def mix(a, b, u: float):
    """Between `a` and `b`."""
    return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u


class Sheet:
    """A picture being cut and pasted: world points go to the screen through `view`."""

    def __init__(self, view=(540.0, 960.0, 1.0), color=PAPER):
        self.cx, self.cy, self.z = view
        self.img = np.empty((H, W, 3), np.uint8)
        self.img[:] = color

    def pts(self, p) -> np.ndarray:
        """World points as fixed-point screen points."""
        q = (np.asarray(p, float) - (self.cx, self.cy)) * self.z + (W / 2, H / 2)
        return np.round(q * 8).astype(np.int32)

    def poly(self, p, color, shadow: float = 9.0, line: float = 0.0) -> None:
        """A cut shape with a soft edge of shade below it and, optionally, an inked rim."""
        q = self.pts(p)
        if shadow:
            s = q + np.int32((shadow * 0.6 * self.z * 8, shadow * self.z * 8))
            x0, y0 = np.clip(s.min(0) // 8 - 2, 0, (W, H))
            x1, y1 = np.clip(s.max(0) // 8 + 3, 0, (W, H))
            if x1 > x0 and y1 > y0:
                roi = self.img[y0:y1, x0:x1]
                m = np.zeros(roi.shape[:2], np.uint8)
                cv2.fillPoly(m, [s - np.int32((x0 * 8, y0 * 8))], 255, cv2.LINE_AA, 3)
                roi[:] = (roi * (1 - m[..., None] * (0.25 / 255))).astype(np.uint8)
        cv2.fillPoly(self.img, [q], color, cv2.LINE_AA, 3)
        if line:
            cv2.polylines(self.img, [q], True, INK, max(1, round(line * self.z)), cv2.LINE_AA, 3)

    def rect(self, x0, y0, x1, y1, color, shadow: float = 9.0, line: float = 0.0, r: float = 0.0) -> None:
        """A rectangle, its corners rounded by `r`."""
        if not r:
            self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, shadow, line)
            return
        p = []
        for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            p += [(cx + r * math.cos(math.radians(a + k)), cy + r * math.sin(math.radians(a + k))) for k in range(0, 91, 15)]
        self.poly(p, color, shadow, line)

    def oval(self, x, y, rx, ry, color, shadow: float = 9.0, line: float = 0.0, angle: float = 0.0) -> None:
        """An ellipse."""
        a = math.radians(angle)
        k = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        px, py = rx * np.cos(k), ry * np.sin(k)
        self.poly(np.c_[x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)], color, shadow, line)

    def stroke(self, p, color, width: float) -> None:
        """A round-ended line of world width `width`."""
        cv2.polylines(self.img, [self.pts(p)], False, color, max(1, round(width * self.z)), cv2.LINE_AA, 3)

    def text(self, s: str, x, y, size, color=INK, angle: float = 0.0) -> None:
        """Words centered on a world point."""
        stamp = lettering(s, max(8, round(size * self.z)))
        if angle:
            stamp = np.asarray(Image.fromarray(stamp).rotate(-angle, expand=True, resample=Image.BICUBIC))
        h, w = stamp.shape
        sx, sy = self.pts((x, y)) // 8
        x0, y0 = sx - w // 2, sy - h // 2
        a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if c <= a or d <= b:
            return
        m = stamp[b - y0 : d - y0, a - x0 : c - x0, None] / 255
        roi = self.img[b:d, a:c]
        roi[:] = (roi * (1 - m) + np.array(color) * m).astype(np.uint8)


@lru_cache(maxsize=256)
def lettering(s: str, size: int) -> np.ndarray:
    """A word as a mask."""
    font = ImageFont.truetype(FONT, size)
    box = font.getbbox(s)
    im = Image.new("L", (box[2] - box[0] + 4, box[3] - box[1] + 4))
    ImageDraw.Draw(im).text((2 - box[0], 2 - box[1]), s, 255, font)
    return np.asarray(im)


# ---- people ------------------------------------------------------------------------------------------------------


def face(s: Sheet, x, y, r, mood: str, t: float, d: int = 0) -> None:
    """Eyes, brows, and mouth on a head of radius `r`, looking toward `d`."""
    blink = (t + x * 0.013) % 2.6 < 0.11
    for side in (-1, 1):
        ex, ey = x + side * 0.36 * r + d * 0.16 * r, y - 0.08 * r
        if mood == "bliss" or blink:
            s.stroke([(ex - 0.16 * r, ey), (ex, ey - 0.1 * r), (ex + 0.16 * r, ey)], INK, 0.09 * r)
        else:
            big = 0.2 * r if mood == "shock" else 0.13 * r
            s.oval(ex, ey, big, big * 1.15, WHITE, 0)
            s.oval(ex + d * 0.05 * r, ey, 0.09 * r, 0.1 * r, INK, 0)
        lift = {"shock": (-0.2, 0.2), "soft": (-0.04, 0.1), "flat": (0.02, 0.02), "tired": (0.06, 0.1)}.get(mood, (-0.04, 0.06))
        inner, outer = (ex - side * 0.2 * r, ey - 0.3 * r - lift[1] * r), (ex + side * 0.22 * r, ey - 0.3 * r + lift[0] * r)
        if mood == "angry":
            inner, outer = (ex - side * 0.2 * r, ey - 0.16 * r), (ex + side * 0.22 * r, ey - 0.46 * r)
        s.stroke([inner, outer], INK, 0.11 * r)
    mx, my = x + d * 0.18 * r, y + 0.46 * r
    if mood == "shock":
        s.oval(mx, my, 0.17 * r, 0.24 * r, (110, 40, 52), 0)
    elif mood in ("angry", "tired"):
        s.stroke([(mx - 0.26 * r, my + 0.1 * r), (mx, my - 0.05 * r), (mx + 0.26 * r, my + 0.1 * r)], INK, 0.09 * r)
    elif mood == "flat":
        s.stroke([(mx - 0.22 * r, my), (mx + 0.22 * r, my)], INK, 0.09 * r)
    else:
        deep = 0.24 if mood in ("happy", "bliss") else 0.12
        s.stroke([(mx - 0.3 * r, my - 0.06 * r), (mx - 0.14 * r, my + deep * r * 0.7), (mx, my + deep * r), (mx + 0.14 * r, my + deep * r * 0.7), (mx + 0.3 * r, my - 0.06 * r)], INK, 0.09 * r)


def arm(s: Sheet, a, b, color, bend: float = 40.0) -> None:
    """A sleeve from shoulder to hand, sagging by `bend`, and the hand with its thumb."""
    m = mix(a, b, 0.5) + (0, bend)
    s.stroke([a, m, b], INK, 38)
    s.stroke([a, m, b], color, 30)
    s.oval(b[0], b[1], 20, 19, SKIN, 0, 3)


def woman(s: Sheet, x, y, mood: str, t: float, hands, d: int = 1, hop: float = 0.0) -> None:
    """Her: rose dress, bun, round glasses; `y` is the floor."""
    y -= hop
    for dx in (-30, 30):
        s.stroke([(x + dx, y - 90), (x + dx * 1.2, y - 8)], INK, 22)
        s.oval(x + dx * 1.2 + 8 * d, y - 8, 30, 13, INK, 0)
    s.poly([(x - 48, y - 290), (x + 48, y - 290), (x + 104, y - 70), (x - 104, y - 70)], ROSE, 9, 3)
    hy = y - 370 + math.sin(t * 2.4) * 3
    s.oval(x - d * 40, hy - 92, 46, 42, (92, 52, 44), 6, 3)
    s.oval(x, hy - 14, 98, 96, (92, 52, 44), 9, 3)
    s.oval(x, hy, 84, 86, SKIN, 0, 3)
    s.poly([(x - 84, hy - 20), (x - 66, hy - 74), (x, hy - 92), (x + 66, hy - 74), (x + 84, hy - 20), (x + 20, hy - 56), (x - 30, hy - 46)], (92, 52, 44), 0)
    face(s, x, hy, 84, mood, t, d)
    skew = 12 if mood == "shock" else 0
    for side in (-1, 1):
        cx, cy = x + side * 31 + d * 13, hy - 7 + side * skew
        s.stroke([(cx + 25 * math.cos(a), cy + 25 * math.sin(a)) for a in np.linspace(0, 6.3, 24)], INK, 5)
    for side, hand in zip((-1, 1), hands):
        arm(s, (x + side * 46, y - 265), (x + hand[0], y + hand[1]), ROSE)


def man(s: Sheet, x, y, mood: str, t: float, hands, d: int = -1, flower: bool = False) -> None:
    """Him: blue waistcoat over shirt sleeves, a head of curls; `y` is the floor."""
    for dx in (-34, 34):
        s.stroke([(x + dx, y - 110), (x + dx * 1.2, y - 8)], NAVY, 34)
        s.oval(x + dx * 1.2 + 12 * d, y - 8, 36, 14, INK, 0)
    s.poly([(x - 70, y - 300), (x + 70, y - 300), (x + 84, y - 100), (x - 84, y - 100)], BLUE, 9, 3)
    s.poly([(x - 22, y - 300), (x + 22, y - 300), (x, y - 190)], WHITE, 0)
    hy = y - 382 + math.sin(t * 2.1 + 1) * 3
    for k in range(9):
        a = math.radians(178 + k * 23)
        s.oval(x + 78 * math.cos(a), hy - 8 + 76 * math.sin(a), 33, 33, (190, 104, 40), 3)
    s.oval(x, hy, 82, 84, SKIN, 0, 3)
    for k in range(4):
        s.oval(x - 48 + 32 * k, hy - 74, 26, 24, (190, 104, 40), 0)
    face(s, x, hy, 82, mood, t, d)
    if flower:
        blossom(s, x + d * 34, y - 250, 26)
    for side, hand in zip((-1, 1), hands):
        arm(s, (x + side * 66, y - 272), (x + hand[0], y + hand[1]), WHITE)


def cap(s: Sheet, x, y, r) -> None:
    """The postman's one large thing: a red cap twice as wide as the head."""
    s.poly([(x - 1.35 * r, y - 0.55 * r), (x - 1.6 * r, y - 1.35 * r), (x - 0.8 * r, y - 1.9 * r), (x + 0.8 * r, y - 1.9 * r), (x + 1.6 * r, y - 1.35 * r), (x + 1.35 * r, y - 0.55 * r)], CAP, 8, 3)
    s.rect(x - 1.15 * r, y - 0.75 * r, x + 1.15 * r, y - 0.45 * r, INK, 0)
    s.oval(x, y - 1.22 * r, 0.3 * r, 0.3 * r, BRASS, 0, 3)


def postman_head(s: Sheet, x, y, r, t: float, mood: str, beard: float, d: int = 0) -> None:
    """Head, cap, and a white beard that grows with every round."""
    if beard > 0.05:
        low = y + r * (1.0 + 1.5 * beard)
        s.poly([(x - 0.95 * r, y + 0.1 * r), (x - 0.8 * r, y + r), (x - 0.3 * r, low), (x, low - 0.15 * r), (x + 0.3 * r, low), (x + 0.8 * r, y + r), (x + 0.95 * r, y + 0.1 * r)], WHITE, 6, 3)
    s.oval(x, y, r, r, SKIN, 0, 3)
    face(s, x, y, r, mood, t, d)
    for side in (-1, 1):
        s.oval(x + side * 0.3 * r + d * 0.15 * r, y + 0.27 * r, 0.34 * r, 0.14 * r, WHITE, 0, 3, side * 14)
    cap(s, x, y, r)


def shoe(s: Sheet, x, y, d: int, worn: int) -> None:
    """A big shoe; worn once it gapes, worn twice the toes are out."""
    s.poly([(x - d * 34, y - 50), (x + d * 8, y - 50), (x + d * 76, y - 28), (x + d * 84, y), (x - d * 40, y)], (112, 70, 44), 4, 3)
    if worn >= 1:
        s.oval(x + d * 3, y - 20, 15, 12, SKIN, 0, 3)
    if worn >= 2:
        for k in range(3):
            s.oval(x + d * (68 + 14 * (k % 2)), y - 33 + 14 * k, 12, 10, SKIN, 0, 3)


def postman(s: Sheet, x, y, t: float, mood: str, beard: float, worn: int, d: int = 1, hand=None) -> None:
    """The whole postman standing on `y`, with a bag, and `hand` held out relative to the feet."""
    step = math.sin(t * 9)
    for side in (-1, 1):
        s.stroke([(x + side * 24, y - 100), (x + side * 30, y - 24)], NAVY, 28)
        shoe(s, x + side * 34, y - 2 + min(0, side * step) * 2, d, worn)
    s.poly([(x - 56, y - 250), (x + 56, y - 250), (x + 72, y - 90), (x - 72, y - 90)], NAVY, 9, 3)
    s.stroke([(x - d * 50, y - 240), (x + d * 55, y - 130)], WOOD, 10)
    s.rect(x + d * 22, y - 150, x + d * 108, y - 90, WOOD, 6, 3, 0)
    postman_head(s, x, y - 310, 62, t, mood, beard, d)
    if hand is not None:
        arm(s, (x + d * 50, y - 225), (x + hand[0], y + hand[1]), NAVY)


# ---- things ------------------------------------------------------------------------------------------------------


def blossom(s: Sheet, x, y, r) -> None:
    """A pressed flower, flat and yellow."""
    s.stroke([(x, y), (x - 0.4 * r, y + 2.3 * r)], (84, 128, 62), 0.22 * r)
    s.oval(x + 0.35 * r, y + 1.3 * r, 0.55 * r, 0.25 * r, (84, 128, 62), 0, 0, -30)
    for k in range(7):
        a = k * 2 * math.pi / 7
        s.oval(x + 0.7 * r * math.cos(a), y + 0.7 * r * math.sin(a), 0.55 * r, 0.33 * r, (252, 204, 48), 2, 2, math.degrees(a))
    s.oval(x, y, 0.4 * r, 0.4 * r, (170, 92, 36), 0, 2)


def envelope(s: Sheet, x, y, w, words: str = "", angle: float = 0.0, seal=RED) -> None:
    """A letter, its flap, its seal, and what is written on it."""
    a = math.radians(angle)

    def at(px, py):
        return (x + px * w * math.cos(a) - py * w * math.sin(a), y + px * w * math.sin(a) + py * w * math.cos(a))

    s.poly([at(-0.5, -0.32), at(0.5, -0.32), at(0.5, 0.32), at(-0.5, 0.32)], WHITE, 12, 4)
    s.stroke([at(-0.5, -0.32), at(0, -0.02), at(0.5, -0.32)], INK, 0.012 * w)
    s.oval(*at(0, -0.04), 0.07 * w, 0.07 * w, seal, 0)
    if words:
        s.text(words, *at(0, 0.17), 0.14 * w, INK, angle)


def note(s: Sheet, x, y, r, color=INK) -> None:
    """An eighth note."""
    s.oval(x, y, r, 0.72 * r, color, 0, 0, -20)
    s.stroke([(x + 0.85 * r, y), (x + 0.85 * r, y - 3 * r), (x + 1.9 * r, y - 1.9 * r)], color, 0.34 * r)


def trumpet(s: Sheet, x, y, d: int, blast: float) -> None:
    """A brass trumpet with its mouthpiece at `x`, its bell swelling with the blast."""
    end = x + d * (185 + 25 * blast)
    s.stroke([(x, y), (end - d * 60, y)], INK, 25)
    s.stroke([(x, y), (end - d * 60, y)], BRASS, 17)
    s.stroke([(x + d * 40, y), (x + d * 45, y + 34), (x + d * 100, y + 34), (x + d * 105, y)], BRASS, 12)
    for k in range(3):
        s.stroke([(x + d * (55 + 20 * k), y - 6), (x + d * (55 + 20 * k), y - 30)], BRASS, 9)
    h = 52 + 30 * blast
    s.poly([(end - d * 70, y - 9), (end - d * 20, y - 24), (end, y - h), (end + d * 12, y), (end, y + h), (end - d * 20, y + 24), (end - d * 70, y + 9)], BRASS, 6, 3)


def picture(s: Sheet, x, y, w, what: int, angle: float) -> None:
    """A framed picture: a hill, a boat, or a flower."""
    a = math.radians(angle)

    def at(px, py):
        return (x + px * w * math.cos(a) - py * w * math.sin(a), y + px * w * math.sin(a) + py * w * math.cos(a))

    s.poly([at(-0.5, -0.4), at(0.5, -0.4), at(0.5, 0.4), at(-0.5, 0.4)], WOOD, 10, 3)
    s.poly([at(-0.4, -0.3), at(0.4, -0.3), at(0.4, 0.3), at(-0.4, 0.3)], (176, 220, 232), 0)
    if what == 0:
        s.poly([at(-0.4, 0.3), at(-0.1, -0.1), at(0.1, 0.12), at(0.22, 0), at(0.4, 0.3)], GREEN, 0)
    elif what == 1:
        s.poly([at(-0.28, 0.08), at(0.28, 0.08), at(0.16, 0.22), at(-0.18, 0.22)], RED, 0)
        s.poly([at(0, -0.24), at(0, 0.05), at(0.22, 0.05)], WHITE, 0)
    else:
        blossom(s, *at(0, -0.06), 0.13 * w)


# ---- the two rooms -----------------------------------------------------------------------------------------------

FLOOR = 1330


def house(s: Sheet, x0, x1, wall, stripe, roof, door_x, number: str) -> None:
    """One half of the semi-detached house in section, its door beside the party wall."""
    s.poly([(x0 - 14, 640), (x0 + 110, 420), (x1 - 110, 420), (x1 + 14, 640)], roof, 14, 4)
    for row in range(1, 4):
        s.stroke([(x0 + 100 - 30 * row, 420 + 55 * row), (x1 - 100 + 30 * row, 420 + 55 * row)], INK, 3)
    s.rect(x0, 640, x1, FLOOR, wall, 0, 4)
    for x in range(int(x0) + 30, int(x1) - 10, 62):
        s.rect(x, 644, x + 16, FLOOR - 4, stripe, 0)
    s.rect(door_x - 74, 846, door_x + 74, FLOOR, INK, 0, 0, 30)
    s.rect(door_x - 62, 858, door_x + 62, FLOOR, roof, 0, 0, 22)
    s.oval(door_x + (40 if door_x < 540 else -40), 1100, 11, 11, BRASS, 0, 3)
    s.oval(door_x, 750, 78, 78, WHITE, 8, 6)
    s.text(number, door_x, 752, 104)


def rooms(s: Sheet, t: float, shake: float = 0.0) -> None:
    """Sky, both halves, the floor, and the street in front."""
    s.rect(-1500, -1500, 2600, FLOOR, (158, 208, 222), 0)
    for k, (cx, cy) in enumerate(((150, 330), (830, 250), (1200, 420))):
        dx = (t * 14 + k * 90) % 260 - 130
        for ox, oy, r in ((0, 0, 52), (56, 8, 40), (-54, 12, 36)):
            s.oval(cx + dx + ox, cy + oy, r, r * 0.7, WHITE, 0)
    house(s, 40, 540, (250, 220, 206), (244, 204, 192), (184, 72, 84), 445, "7")
    house(s, 540, 1040, (204, 222, 236), (188, 208, 228), (58, 84, 130), 635, "8")
    wx = 540 + shake * math.sin(t * 70)
    s.rect(wx - 14, 636, wx + 14, FLOOR, (150, 92, 74), 0, 3)
    s.rect(-1500, FLOOR, 2600, 2900, (130, 160, 96), 0)
    s.rect(20, FLOOR, 1060, FLOOR + 46, WOOD, 12, 4)
    for x in range(70, 1060, 110):
        s.stroke([(x, FLOOR + 4), (x - 16, FLOOR + 44)], INK, 3)
    for x in (445, 635):
        s.poly([(x - 46, FLOOR + 46), (x + 46, FLOOR + 46), (x + (x - 540) * 1.1 + 90, 2000), (x + (x - 540) * 1.1 - 90, 2000)], (222, 204, 166), 0, 3)
    for k, x in enumerate((-20, 90, 200, 880, 990, 1100)):
        s.oval(x, FLOOR + 130 + 40 * (k % 2), 74, 50, (92, 130, 76), 10, 3)
        for j in range(3):
            s.oval(x - 36 + 34 * j, FLOOR + 112 + 40 * (k % 2) + 14 * (j % 2), 13, 13, (RED, BRASS, WHITE)[(j + k) % 3], 0, 3)


def blast_notes(s: Sheet, t: float, start: float, x0: float = 690, x1: float = 80) -> None:
    """Notes leaving the bell and crossing the wall."""
    for k in range(9):
        u = (t - start - k * 0.11) / 0.9
        if 0 < u < 1:
            x = x0 + (x1 - x0) * u
            note(s, x, 930 + 190 * math.sin(u * 7 + k) * u - 120 * (k % 3) * u, 22 + 14 * u, (INK, RED, NAVY)[k % 3])


def pictures(s: Sheet, t: float, down_at: float) -> None:
    """Her three pictures: on the wall, then off it."""
    for k, (x, y, w) in enumerate(((140, 800, 130), (285, 730, 116), (185, 950, 108))):
        u = max(0.0, t - down_at - 0.07 * k)
        fall = min(FLOOR - 50 - y, 1500 * u * u)
        picture(s, x + 90 * min(u, 0.5) * (k - 1), y + fall, w, k, (-1) ** k * min(330 * u, 70 + 20 * k))


def anger(s: Sheet, x, y, t: float) -> None:
    """Four red strokes that pulse beside a furious head."""
    k = 1 + 0.25 * math.sin(t * 18)
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.stroke([(x + dx * 8 * k, y + dy * 30 * k), (x + dx * 10 * k, y + dy * 10 * k), (x + dx * 30 * k, y + dy * 8 * k)], RED, 9)


def opening(t: float) -> np.ndarray:
    """The blast, and her letter."""
    push = span(t, 2.0, 0.6) - span(t, 3.45, 0.3)
    s = Sheet((540 - 130 * push, 900 + 90 * push - 50 * span(t, 3.4, 0.3), 1.17 + 0.09 * push - 0.1 * span(t, 3.4, 0.3)))
    blast = max(0.0, 1 - abs(t - 0.45) / 0.7) if t < 1.2 else 0.0
    rooms(s, t, 9 * blast)
    pictures(s, t, 0.12)
    man_mood = "bliss" if t < 1.6 else "happy"
    lower = span(t, 1.5, 0.4)
    man(s, 900, FLOOR, man_mood, t, [(-130, -350 + 180 * lower), (-50, -340 + 170 * lower)])
    if t < 1.7:
        trumpet(s, 850, FLOOR - 340 + 170 * lower, -1, blast + 0.15 * math.sin(t * 30) * (t < 1.2))
    else:
        trumpet(s, 850, FLOOR - 170, -1, 0)
    blast_notes(s, t, -0.25)
    if t < 1.35:
        hop = 60 * math.sin(min(1, max(0, (t - 0.2) / 0.4)) * math.pi)
        woman(s, 245, FLOOR, "shock", t, [(-130, -360), (130, -380)], 1, hop)
    elif t < WRITE:
        shake = 34 * math.sin(t * 26)
        woman(s, 245, FLOOR, "angry", t, [(-70, -160), (135, -330 + shake)], 1, 30 * abs(math.sin(t * 13)))
        anger(s, 335, 790, t)
    elif t < 2.9:
        scratch = 14 * math.sin(t * 38)
        woman(s, 245, FLOOR, "angry", t, [(-10, -190), (70 + scratch, -200)])
        anger(s, 335, 790, t)
        envelope(s, 270, FLOOR - 160, 230, "To No. 8", -4)
        s.stroke([(315 + scratch, FLOOR - 190), (360 + scratch, FLOOR - 290)], INK, 12)
    else:
        u = span(t, 2.9, 0.45)
        woman(s, 230, FLOOR, "angry", t, [(-66, -150), (150, -215)])
        away = span(t, 3.4, 0.35)
        postman(s, 420 - 500 * away, FLOOR, t, "happy", 0.0, 0, -1, (-90, -215))
        envelope(s, float(mix(360, 330 - 500 * away, u)), FLOOR - 215, 150, "To No. 8", 4)
    return s.img


# ---- the country -------------------------------------------------------------------------------------------------


def spline(p, steps: int = 40) -> np.ndarray:
    """A smooth open curve through the points."""
    p = np.array([p[0], *p, p[-1]], float)
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        u = np.linspace(0, 1, steps, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3))
    return np.vstack([*out, p[-2]])


HOME7, HOME8 = (505.0, 1180.0), (575.0, 1180.0)
ROUTE = spline([HOME7, (430, 1280), (250, 1300), (160, 1170), (150, 960), (250, 830), (190, 640), (300, 520), (430, 500), (560, 620), (700, 560), (850, 520),
                (900, 700), (780, 850), (920, 1010), (890, 1250), (730, 1310), HOME8])
STEPS = 40
# Shares of the route where the van gives way to the train, and the train to the ship.
TO_TRAIN, TO_SHIP, TO_DOOR = 4 / 17, 7 / 17, 12 / 17


def route(u: float) -> np.ndarray:
    """The place a share `u` of the way round."""
    i = min(len(ROUTE) - 1, max(0, u * (len(ROUTE) - 1)))
    a = int(i)
    return mix(ROUTE[a], ROUTE[min(a + 1, len(ROUTE) - 1)], i - a)


def land(s: Sheet, t: float) -> None:
    """The invented country: sea, coast, hills, woods, a road, a rail line, and the two little houses."""
    s.img[:] = SEA
    for k in range(70):
        x, y = (k * 379) % 1500 - 200 + 12 * math.sin(t * 2 + k), (k * 613) % 2100 - 50
        s.stroke([(x, y), (x + 18, y - 9), (x + 36, y)], (120, 198, 204), 5)
    coast = [(40, 1450), (70, 1180), (30, 900), (110, 760), (80, 560), (220, 420), (460, 400), (520, 500), (470, 640), (560, 800), (660, 790), (760, 700), (800, 450), (960, 400),
             (1060, 600), (990, 830), (1060, 1050), (1010, 1380), (800, 1470), (550, 1420), (300, 1500)]
    loop = spline([*coast, coast[0]], 8)
    s.poly(loop * 1.0, (252, 236, 190), 26)
    s.poly(loop, LAND, 0, 4)
    for x, y, r in ((330, 1040, 90), (430, 990, 120), (540, 1040, 80), (900, 560, 60)):
        s.poly([(x - r, y), (x, y - 1.25 * r), (x + r, y)], (168, 138, 104), 8, 3)
        s.poly([(x - 0.36 * r, y - 0.8 * r), (x, y - 1.25 * r), (x + 0.36 * r, y - 0.8 * r), (x, y - 0.66 * r)], WHITE, 0)
    for k in range(46):
        x, y = 640 + (k * 97) % 210 - (420 if k % 2 else 0), 880 + (k * 53) % 180 + (k % 3) * 20
        s.poly([(x - 17, y), (x, y - 42), (x + 17, y)], GREEN, 4)
    s.stroke(ROUTE, (206, 180, 130), 30)
    rail = ROUTE[int(TO_TRAIN * len(ROUTE)) : int(TO_SHIP * len(ROUTE))]
    for p in rail[::8]:
        s.stroke([p + (-18, -10), p + (18, 10)], INK, 6)
    for x, color, number, door in ((HOME7[0] - 6, (184, 72, 84), "7", 0), (HOME8[0] + 6, (58, 84, 130), "8", 0)):
        y = HOME7[1]
        s.rect(x - 34, y - 60, x + 34, y + door, WHITE, 8, 3)
        s.poly([(x - 42, y - 56), (x, y - 100), (x + 42, y - 56)], color, 6, 3)
        s.text(number, x, y - 30, 44)


def red_line(s: Sheet, u: float, width: float, back: bool = False, t: float = 0.0, flow: float = 0.0) -> None:
    """The letter's way so far; `back` draws an answer's, from door 8 backward."""
    n = max(2, int(u * len(ROUTE)))
    p = ROUTE[::-1][:n] if back else ROUTE[:n]
    s.stroke(p, INK, width + 6)
    s.stroke(p, RED, width)
    if flow:
        for k in range(0, len(p) - 8, 36):
            a = (k + int(t * 60)) % (len(p) - 8)
            s.stroke(p[a : a + 8], (250, 150, 130), width * 0.2)


def rider(s: Sheet, what: str, at, t: float, size: float, beard: float, d: int, mood: str = "happy") -> None:
    """The postman in a van, a train, or a ship, drawn at a constant size on the screen."""
    k = size / s.z
    q = Sheet((0, 0, 1))
    q.img, q.z = s.img, s.z * k
    q.cx, q.cy = -(at[0] - s.cx) / k, -(at[1] - s.cy) / k
    bob = 7 * math.sin(t * 17)
    if what == "van":
        q.rect(-190, -110 + bob, 190, 90 + bob, (250, 200, 60), 16, 5, 40)
        q.rect(-10, -92 + bob, 150, 18 + bob, (176, 220, 232), 0, 4, 20)
        postman_head(q, 70, -10 + bob, 54, t, mood, beard, d)
        for x in (-110, 110):
            q.oval(x, 98, 52, 52, INK, 6)
            q.oval(x, 98, 20, 20, (190, 190, 196), 0)
        envelope(q, -105, -10 + bob, 120)
    elif what == "train":
        for j in range(3):
            q.oval(-d * 40 - d * 90 * ((t * 1.7 + j / 3) % 1) - d * 40, -200 - 130 * ((t * 1.7 + j / 3) % 1), 30 + 40 * ((t * 1.7 + j / 3) % 1), 30, WHITE, 0)
        q.rect(-200, -60 + bob, 40, 80 + bob, (76, 132, 100), 16, 5, 30)
        q.rect(30, -140 + bob, 190, 80 + bob, (76, 132, 100), 16, 5, 20)
        q.rect(-150, -150 + bob, -100, -60 + bob, INK, 8)
        q.rect(52, -112 + bob, 170, 2 + bob, (176, 220, 232), 0, 4, 14)
        postman_head(q, 110, -20 + bob, 46, t, mood, beard, d)
        for x in (-150, -50, 70, 150):
            q.oval(x, 90, 38, 38, INK, 4)
            q.oval(x, 90, 12, 12, RED, 0)
    else:
        roll = 8 * math.sin(t * 6)
        q.stroke([(0, -250), (0, 20)], INK, 12)
        q.poly([(10, -250), (150 * 1.0, -80 + roll), (10, -60)], WHITE, 10, 4)
        postman_head(q, -70, -34 + roll, 54, t, mood, beard, d)
        q.poly([(-210, 20 + roll), (210, 20 - roll), (140, 110), (-140, 110)], (190, 70, 60), 16, 5)
        for x in range(-240, 241, 80):
            q.stroke([(x, 112), (x + 24, 98), (x + 48, 112)], WHITE, 10)


def arrival(t: float) -> np.ndarray:
    """At door 8, one step from where it began: the postman, older, hands it over."""
    k = span(t, LANDS + 0.35, 0.4)
    s = Sheet((540, 850 + 60 * k, 1.07 + 0.13 * k))
    rooms(s, t)
    pictures(s, t, -9)
    woman(s, 235, FLOOR, "flat", t, [(30, -190), (-30, -200)])
    u = span(t, LANDS + 0.65, 0.3)
    man(s, 900, FLOOR, "shock" if u > 0.9 else "happy", t, [(-150, -240), (40, -190)])
    postman(s, 560, FLOOR, t, "tired", 0.25, 1, 1, (130, -225))
    envelope(s, float(mix(690, 760, u)), FLOOR - 235, 170, "To No. 8", -5)
    # The way it could have gone: one step.
    s.stroke([(430, 662), (475, 600), (540, 578), (605, 600), (642, 648)], INK, 30)
    s.stroke([(430, 662), (475, 600), (540, 578), (605, 600), (642, 648)], RED, 22)
    s.poly([(664, 690), (606, 660), (666, 624)], RED, 0, 4)
    return s.img


def travel(t: float) -> np.ndarray:
    """The first letter's journey: van, train, ship, and the arrival one door along."""
    u = float(np.interp(t, [AWAY, TRAIN, SHIP, LANDS], [0.02, TO_TRAIN, TO_SHIP, TO_DOOR]))
    u = float(np.interp(t, [LANDS, LANDS + 0.45], [u, 1.0])) if t > LANDS else u
    far = span(t, LANDS + 0.2, 0.45)
    p = route(u)
    view = mix((p[0] * 0.75 + 540 * 0.25, p[1] * 0.75 + 920 * 0.25, 1.75), (540, 930, 1.0), far)
    start = span(t, AWAY, 0.35)
    view = mix((540, 1140, 3.0), view, start)
    s = Sheet(tuple(view))
    land(s, t)
    red_line(s, u, 16)
    what = "van" if t < TRAIN else "train" if t < SHIP else "ship" if t < LANDS + 0.05 else "van"
    d = 1 if route(min(1, u + 0.02))[0] >= p[0] else -1
    if far < 0.6:
        rider(s, what, p, t, 1.25 * (1 - 0.5 * far), 0.0, d)
    else:
        ring = 1 + 0.12 * math.sin(t * 9)
        for x, y in (HOME7, HOME8):
            s.stroke([(x + 70 * ring * math.cos(a), y - 44 + 70 * ring * math.sin(a)) for a in np.linspace(0, 6.3, 40)], RED, 9)
        envelope(s, 700, 1050 + 8 * math.sin(t * 8), 130, "To No. 8", -8)
    return s.img


def rounds(t: float) -> np.ndarray:
    """His long answer, then three rounds: fury, a flat face, and a pressed flower."""
    if t < ANGRY:
        u = span(t, ANSWER + 0.65, ANGRY - ANSWER - 0.65)
        if t < ANSWER + 0.65:
            s = Sheet((770, 930, 1.45))
            rooms(s, t)
            pictures(s, t, -9)
            read = t < ANSWER + 0.45
            man(s, 800, FLOOR, "happy" if t < ANSWER + 0.25 else "shock" if read else "angry", t, [(-150, -215), (40, -205)])
            y = FLOOR - 190
            s.rect(540, y - 100, 790, y + 60, WHITE, 8, 4)
            s.text("TOO LOUD!", 665, y - 25, 42, RED, -4)
            s.stroke([(570, y + 20), (650, y + 12), (755, y + 24)], INK, 6)
            return s.img
        s = Sheet((540, 930, 1.0))
        land(s, t)
        red_line(s, 1, 16)
        red_line(s, u, 24, True)
        p = ROUTE[::-1][int(u * (len(ROUTE) - 1))]
        rider(s, "ship" if 0.29 < u < 0.6 else "train" if 0.6 <= u < 0.77 else "van", p, t, 0.85, 0.25, -1, "tired")
        return s.img
    return peace(t)


def nail(s: Sheet, x, y, size: float, angle: float = 0.0) -> None:
    """A big iron nail, its head at `x`, `y`."""
    a = math.radians(angle)
    tip = (x + size * math.sin(a), y + size * math.cos(a))
    s.stroke([(x, y), tip], INK, size * 0.16)
    s.stroke([(x, y), tip], (170, 176, 190), size * 0.09)
    s.oval(x, y, size * 0.24, size * 0.09, (170, 176, 190), 2, 3, -angle)


def peace(t: float) -> np.ndarray:
    """Fury, a nail for her picture, a flower pressed flat, and the answer to it.

    Every close shot keeps the house number below the caption, so it says whose room this is.
    """
    scratch = math.sin(t * 40)
    if t < LESS:
        # Round one, hers: the pen nearly tears the paper.
        s = Sheet((250 + 6 * scratch, 935, 1.7))
        rooms(s, t, 4)
        woman(s, 250, FLOOR, "angry", t, [(-70, -150), (60 + 30 * scratch, -185)])
        envelope(s, 250, FLOOR - 130, 240, "", -5)
        s.stroke([(190 + 20 * k + 16 * scratch * (-1) ** k, FLOOR - 95 - 50 * (k % 2)) for k in range(7)], INK, 9)
        s.stroke([(315 + 30 * scratch, FLOOR - 185), (365 + 30 * scratch, FLOOR - 270)], INK, 13)
    elif t < NAIL:
        # Round two, his: one plain line, and something small goes in with it.
        s = Sheet((815, 935, 1.7))
        rooms(s, t)
        down = span(t, LESS + 0.25, 0.35)
        man(s, 820, FLOOR, "flat", t, [(-70, -150), (110, -330 + 150 * down)])
        envelope(s, 790, FLOOR - 125, 240, "", 3)
        s.stroke([(730, FLOOR - 95), (850, FLOOR - 95)], INK, 7)
        nail(s, 930 - 110 * down, FLOOR - 390 + 210 * down, 100, -20 + 90 * down)
    elif t < FLOWER:
        # The nail goes into her wall, the boat goes back up, and she looks at it.
        s = Sheet((270, 950, 1.6))
        rooms(s, t)
        picture(s, 100, FLOOR - 60, 130, 0, -18)
        hung = span(t, NAIL + 0.45, 0.35)
        look = t > NAIL + 0.85
        tap = max(0.0, math.sin((t - NAIL) * 22)) if t < NAIL + 0.45 else 0.0
        woman(s, 345, FLOOR, "happy" if t > NAIL + 1.05 else "soft" if look else "flat", t,
              [(-200 + 130 * float(look), -420 + 270 * float(look) + 40 * tap), (50, -160)], -1)
        nail(s, 140 + 14 * tap, 790, 70, 70)
        picture(s, float(mix(255, 150, hung)), float(mix(FLOOR - 200, 850, hung)), 150, 1, (1 - hung) * 18 + 4 * math.sin(t * 9) * (t < NAIL + 1.1))
        if t < NAIL + 0.45:
            grip = (145, 910 + 40 * tap)
            s.stroke([grip, (185 - 8 * tap, 790 + 12 * tap)], WOOD, 16)
            s.rect(152 - 8 * tap, 762 + 12 * tap, 222 - 8 * tap, 802 + 12 * tap, (110, 116, 130), 6, 3)
            s.oval(*grip, 20, 19, SKIN, 0, 3)
    elif t < OPENS:
        # The flower, large, laid on the paper and pressed flat under a heavy book.
        s = Sheet((250, 940, 1.7))
        rooms(s, t)
        picture(s, 150, 850, 150, 1, 0)
        u = t - FLOWER
        press = span(u, 0.45, 0.2) - span(u, 0.85, 0.2)
        woman(s, 250, FLOOR, "soft", t, [(-120, -190), (120, -190)])
        s.rect(100, FLOOR - 235, 400, FLOOR - 35, WHITE, 10, 4)
        flat = span(u, 0.6, 0.05)
        down = span(u, 0.0, 0.35)
        blossom(s, 262, FLOOR - 322 + 150 * down + 10 * flat, 58 + 14 * flat)
        if 0.3 < u < 1.15:
            y = FLOOR - 420 + 250 * press
            s.rect(130, y - 36, 390, y + 36, BLUE, 16, 5, 8)
            s.rect(150, y + 14, 380, y + 30, WHITE, 0)
    elif t < TEA:
        # He opens it, and looks.
        k = span(t, OPENS + 0.1, 0.3)
        s = Sheet((820, 935, 1.7))
        rooms(s, t)
        man(s, 830, FLOOR, "flat" if t < OPENS + 0.3 else "soft", t, [(-110, -170), (90, -170)])
        y = FLOOR - 150
        s.poly([(700, y - 70), (820, y - 70 - 90 * k + 130 * (1 - k)), (940, y - 70)], (236, 226, 206), 4, 4)
        blossom(s, 815, y - 60 - 80 * k, 46)
        s.rect(700, y - 70, 940, y + 80, WHITE, 6, 4)
        s.stroke([(700, y - 70), (820, y + 5), (940, y - 70)], INK, 4)
    else:
        # And the answer: he wears it, and asks her to tea.
        s = Sheet((815, 935, 1.7 + 0.08 * span(t, TEA, 0.8)))
        rooms(s, t)
        up = span(t, TEA, 0.25)
        man(s, 850, FLOOR, "happy", t, [(-160, -180 - 30 * up), (-70, -150 - 30 * up)], -1, True)
        x, y = 720, FLOOR - 160 - 30 * up
        envelope(s, x, y, 230, "", -4)
        s.rect(x - 100, y - 66, x + 100, y + 62, WHITE, 6, 4)
        s.text("Tea at 4?", x, y, 44, RED, -4)
    return s.img


def river(t: float) -> np.ndarray:
    """All the rounds on one line, thick as a river, the postman rowing on it."""
    k = span(t, RIVER, 1.2)
    s = Sheet((540, 930 + 20 * k, 1.0 + 0.05 * k))
    land(s, t)
    red_line(s, 1, 40 + 66 * k, False, t, 1)
    p = route(0.72 + 0.16 * (t - RIVER) / 2.2)
    rider(s, "ship", p, t, 0.95, 0.75, 1, "tired")
    for j in range(5):
        v = (t * 0.5 + j / 5) % 1
        q = route(v)
        envelope(s, q[0], q[1], 70, "", 20 * math.sin(t * 5 + j))
    return s.img


def move(t: float) -> np.ndarray:
    """One step: her box from door 7 to door 8, and the key."""
    s = Sheet((540, 855, 1.07))
    rooms(s, t)
    u = span(t, STEP + 0.3, 0.9)
    x = float(mix(330, 715, u))
    man(s, 935, FLOOR, "happy", t, [(-140, -230), (40, -170)], -1, True)
    hop = 24 * abs(math.sin(u * 3 * math.pi))
    woman(s, x, FLOOR, "happy", t, [(-60, -170), (60, -170)], 1, hop)
    y = FLOOR - 165 - hop
    s.rect(x - 92, y - 60, x + 92, y + 56, (206, 156, 100), 10, 4)
    s.stroke([(x - 92, y - 14), (x + 92, y - 14)], RED, 12)
    picture(s, x - 34, y - 80, 100, 2, -14)
    picture(s, x + 46, y - 72, 82, 1, 16)
    come = span(t, STEP + 0.45, 0.5)
    px = float(mix(-160, 225, come))
    postman(s, px, FLOOR, t, "tired" if t < 15.5 else "happy", 0.85, 2, 1, (110, -215))
    k = (px + 125, FLOOR - 215)
    s.stroke([(k[0] + 20 * math.cos(a), k[1] + 20 * math.sin(a)) for a in np.linspace(0, 6.3, 24)], BRASS, 9)
    s.stroke([k, (k[0], k[1] + 66), (k[0] + 20, k[1] + 66)], BRASS, 10)
    s.oval(k[0] + 4, k[1] + 112, 40, 40, WHITE, 6, 4)
    s.text("7", k[0] + 4, k[1] + 113, 54)
    return s.img


def resting(t: float) -> np.ndarray:
    """The postman in her old room, feet in a tub; then the trumpet, again."""
    hit = max(0.0, 1 - abs(t - TOOT - 0.3) / 0.5)
    pen = span(t, PEN + 0.2, 0.6)
    close = pen - span(t, AGAIN - 0.35, 0.35)
    s = Sheet(tuple(mix((540, 850, 1.07), (330, 950, 1.55), close)))
    rooms(s, t, 10 * hit)
    # His own wall map: the long line draws itself together into one dot.
    s.rect(98, 690, 318, 850, (255, 238, 218), 0)
    u = max(0.0, t - TOOT - 0.15)
    drop, side = min(350.0, 1400 * u * u), 90 * min(u, 0.6)
    lean = math.radians(min(34.0, 160 * u))
    turned = np.array(((math.cos(lean), math.sin(lean)), (-math.sin(lean), math.cos(lean))))

    def hung(p):
        return (np.asarray(p, float) - (208, 770)) @ turned + (208 + side, 770 + drop)

    shrink = span(t, ROOM + 0.9, 0.8)
    s.poly(hung([(98, 690), (318, 690), (318, 850), (98, 850)]), LAND, 10, 4)
    s.stroke(hung((ROUTE - (540, 930)) * 0.17 * (1 - 0.97 * shrink) + (208, 770)), RED, 10)
    if shrink > 0.05:
        s.oval(*hung((208, 770)), 16 * shrink, 16 * shrink, RED, 0)
    woman(s, 950, FLOOR, "happy", t, [(-60, -220 + 40 * math.sin(t * 9)), (20, -225 - 40 * math.sin(t * 9))], -1)
    blow = span(t, TOOT - 0.35, 0.3)
    man(s, 780, FLOOR, "bliss" if t > TOOT - 0.1 else "happy", t, [(-130, -180 - 170 * blow), (-50, -170 - 170 * blow)], -1, True)
    trumpet(s, 730, FLOOR - 170 - 170 * blow, -1, max(hit, 0.25 * max(0.0, math.sin(t * 8)) * (t > TOOT)))
    if t > TOOT - 0.05:
        blast_notes(s, t, TOOT, 540, 110)
        blast_notes(s, t, TOOT + 1.5, 540, 180)
        blast_notes(s, t, TOOT + 3.0, 540, 140)
    mood = "bliss" if t < TOOT else "shock" if t < TOOT + 0.8 else "angry"
    x = 285
    # The stool, the man on it, and the tub over his bare feet.
    s.rect(x - 90, FLOOR - 130, x + 60, FLOOR - 100, WOOD, 8, 3)
    for dx in (-70, 40):
        s.stroke([(x + dx, FLOOR - 105), (x + dx, FLOOR)], INK, 16)
    s.poly([(x - 60, FLOOR - 290), (x + 46, FLOOR - 290), (x + 60, FLOOR - 126), (x - 74, FLOOR - 126)], NAVY, 9, 3)
    s.stroke([(x - 10, FLOOR - 130), (x + 110, FLOOR - 150), (x + 128, FLOOR - 40)], INK, 40)
    s.stroke([(x - 10, FLOOR - 130), (x + 110, FLOOR - 150), (x + 128, FLOOR - 40)], NAVY, 32)
    s.poly([(x + 62, FLOOR - 92), (x + 196, FLOOR - 92), (x + 176, FLOOR), (x + 82, FLOOR)], (150, 170, 190), 10, 4)
    s.oval(x + 129, FLOOR - 92, 68, 13, (176, 220, 232), 0, 4)
    for j in range(3):
        v = (t * 0.8 + j / 3) % 1
        s.stroke([(x + 90 + 40 * j + 12 * math.sin(v * 9), FLOOR - 105 - 110 * v - 14 * k) for k in range(3)], WHITE, 9 * (1 - v) + 1)
    shoe(s, x - 150, FLOOR - 2, -1, 2)
    shoe(s, x - 92, FLOOR - 2, -1, 2)
    postman_head(s, x - 8, FLOOR - 350, 66, t, mood, 0.9, 1 if t > TOOT else 0)
    if t < PEN:
        arm(s, (x + 36, FLOOR - 255), (x + 60, FLOOR - 170), NAVY)
    else:
        wx = 30 * math.sin(t * 21) * (t < 24.9)
        s.poly([(x + 16, FLOOR - 262), (x + 250, FLOOR - 278), (x + 262, FLOOR - 130), (x + 28, FLOOR - 118)], WHITE, 14, 4)
        words = "To No. 8"[: int(np.clip((t - PEN - 0.4) * 6, 0, 8))]
        if words:
            s.text(words, x + 164, FLOOR - 228, 42, RED, -3)
        for j in range(3):
            if t > 24.2 + 0.25 * j:
                s.stroke([(x + 48, FLOOR - 190 + 22 * j), (x + 130, FLOOR - 196 + 22 * j + 6 * math.sin(j)), (x + 232, FLOOR - 196 + 22 * j)], INK, 6)
        arm(s, (x + 36, FLOOR - 255), (x + 150 + wx, FLOOR - 138), NAVY)
        s.stroke([(x + 150 + wx, FLOOR - 140), (x + 196 + wx, FLOOR - 218)], INK, 11)
    return s.img


def again(t: float) -> np.ndarray:
    """And off it goes, the long way."""
    u = min(1.0, (t - AGAIN) / 2.55)
    k = span(t, AGAIN, 0.5)
    s = Sheet((540, 930, 1.0 + 0.6 * (1 - k)))
    land(s, t)
    red_line(s, u, 26)
    if u < 1:
        what = "van" if u < TO_TRAIN or u >= TO_DOOR else "train" if u < TO_SHIP else "ship"
        rider(s, what, route(u + 0.03), t, 0.95 - 0.4 * span(u, 0.85, 0.15), 1.0, 1, "tired")
    else:
        ring = 1 + 0.14 * math.sin(t * 10)
        for x, y in (HOME7, HOME8):
            s.stroke([(x + 76 * ring * math.cos(a), y - 44 + 76 * ring * math.sin(a)) for a in np.linspace(0, 6.3, 40)], RED, 10)
    return s.img


@lru_cache(maxsize=1)
def grain() -> np.ndarray:
    """Paper tooth."""
    noise = np.random.default_rng(140).standard_normal((H, W)).astype(np.float32)
    return (1 + cv2.GaussianBlur(noise, (0, 0), 0.8) * 0.05)[..., None]


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    if t < AWAY:
        img = opening(t)
    elif t < LANDS + 0.35:
        img = travel(t)
    elif t < ANSWER:
        img = arrival(t)
    elif t < RIVER:
        img = rounds(t)
    elif t < STEP:
        img = river(t)
    elif t < ROOM:
        img = move(t)
    elif t < AGAIN:
        img = resting(t)
    else:
        img = again(t)
    return np.clip(img * grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def post(ctx: Ctx, el: Element) -> None:
    """V140's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"post": post}
