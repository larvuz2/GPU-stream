# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V108's one kind, `skipped`: a birthday on a Friday that Samoa left out, in cut paper.

Five pictures, each a sheet slid over the last: a hand pulls the page "Friday 30" off a wall before the girl's cake is
lit; a sleeper goes to bed under Thursday and wakes under Saturday; the date line, on Natural Earth's coasts, swings
from one side of Samoa to the other, and then the Friday page drops into the sea; a great-great-grandmother, a girl then, has two cakes under
two pages of the same Monday; and the girl of 2011 catches her Friday under that ancestor's portrait. The captions own the top 500 pixels. The girl and the
great-great-grandmother are invented. The paper shapes and their shadows are `dragon.py`'s `Stage`; the lettering is
`cleo.py`'s.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit import naturalearth
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from cleo import box, tag, write  # noqa: E402
from dragon import H, W, Stage, ease, mix, oval, spline, spring, tube  # noqa: E402

CREAM, INK, RED, GOLD = (248, 236, 208), (42, 30, 46), (216, 68, 52), (244, 186, 62)
WALL, WALL_LOW, WOOD, WOOD_DARK = (64, 128, 136), (50, 102, 114), (168, 108, 72), (122, 76, 56)
SEA, SEA_DARK, LAND, LAND_EDGE = (52, 108, 140), (40, 84, 118), (232, 204, 150), (176, 136, 100)
NIGHT, MORNING = (44, 40, 92), (250, 188, 126)
SKIN, SKIN_DARK, BLUSH = (184, 116, 80), (144, 82, 60), (214, 104, 90)
HAIR, WHITE = (36, 26, 40), (250, 246, 238)
PINK, LEAF, PLUM = (238, 134, 128), (70, 138, 88), (124, 72, 128)


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


def turned(points, at, turn: float) -> np.ndarray:
    """Points turned `turn` degrees about the origin and set down at `at`."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.asarray(points, np.float64) @ np.array([[c, s], [-s, c]]) + at


def page(stage: Stage, x: float, y: float, day: str, number: str, s: float = 1.0, turn: float = 0.0, month: str = "DECEMBER") -> None:
    """A calendar page, its middle at `(x, y)`, hung from a red band."""

    def at(pairs):
        return turned(np.asarray(pairs, np.float64) * s, (x, y), turn)

    stage.sheet(at([(-132, -158), (132, -158), (136, 154), (60, 162), (-134, 156)]), CREAM, drop=max(2, int(14 * s)))
    stage.sheet(at([(-132, -158), (132, -158), (133, -92), (-133, -92)]), RED, shadow=0.1, drop=2)
    for side in (-70, 70):
        stage.flat(at(oval(side, -150, 10, 10, n=12)), INK)
    for text, dy, size, color in ((month, -120, 30, CREAM), (number, 2, 150, INK), (day, 112, 38, RED)):
        px, py = at([(0, dy)])[0]
        write(stage, px, py, text, size * s, color)


def hand(stage: Stage, x: float, y: float, turn: float = 0.0, sleeve=PLUM) -> None:
    """A right hand pinching from the right, `(x, y)` where thumb and finger meet."""

    def at(pairs):
        return turned(pairs, (x, y), turn)

    arm, _, _ = tube(at([(110, 30), (300, 90), (640, 130)]), (52, 70, 92))
    stage.sheet(arm, sleeve, drop=16)
    finger, _, _ = tube(at([(108, -12), (55, -42), (6, -18)]), (30, 23, 17))
    stage.sheet(finger, SKIN, drop=8)
    stage.sheet(spline(at([(60, -40), (125, -48), (152, 10), (140, 70), (84, 72), (52, 36)])), SKIN, drop=10)
    for k in range(3):
        curl, _, _ = tube(at([(118, 30 + 17 * k), (70, 38 + 20 * k), (52, 24 + 20 * k)]), (15, 13, 11))
        stage.sheet(curl, SKIN_DARK if k % 2 else SKIN, drop=3)
    thumb, _, _ = tube(at([(100, 40), (48, 26), (6, 4)]), (30, 22, 16))
    stage.sheet(thumb, SKIN, drop=8)
    stage.flat(at(oval(12, -20, 9, 7)), (232, 184, 160))


def girl(stage: Stage, x: float, y: float, s: float, t: float, mood: str = "happy", look=(0.0, 0.0), then: bool = False,
         reach=None) -> None:
    """The girl, or her great-great-grandmother as a girl when `then`: `(x, y)` the chin, `reach` a point her right hand goes to."""

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + (x, y)

    hair = HAIR
    dress = PLUM if then else GOLD
    blink = max(0.08, 1.0 - max(0.0, 1 - abs((t % 3.1) - 2.7) / 0.11))
    tilt = 4 * math.sin(t * 1.3)
    if then:
        stage.sheet(at(oval(0, -262, 66, 56)), hair, drop=8)
        stage.sheet(spline(at([(-132, -150), (-96, -244), (0, -268), (96, -244), (132, -150), (104, -60), (0, -90), (-104, -60)])), hair, drop=10)
    else:
        stage.sheet(spline(at([(-138, -150), (-90, -262), (30, -278), (124, -220), (148, -60), (170, 70), (96, 52),
                               (0, 60), (-120, 50), (-172, 66), (-146, -40)])), hair, drop=14)
    stage.sheet(at([(-34, -20), (34, -20), (36, 44), (-36, 44)]), SKIN_DARK, shadow=0, drop=2)
    stage.sheet(spline(at([(-58, 34), (0, 56), (58, 34), (132, 86), (168, 330), (0, 350), (-168, 330), (-132, 86)])), dress, drop=16)
    for dx, dy in ((-70, 150), (62, 196), (-20, 262), (96, 290), (-108, 286), (10, 120)):
        stage.flat(at(oval(dx, dy, 13, 13, n=14)), CREAM, 0.9)
    stage.line(at(oval(0, 30, 56, 34, a0=20, a1=160)), CREAM, 11 * s)
    for side in (-1, 1):
        ear = at(oval(side * 112, -106, 20, 28))
        stage.sheet(ear, SKIN, drop=4)
        stage.line(at(oval(side * 114, -106, 8, 13, a0=90, a1=270 if side > 0 else -90)), SKIN_DARK, 4 * s)
    stage.sheet(spline(at([(-112, -150), (-70, -222), (30, -226), (108, -168), (112, -92), (80, -30), (30, 6), (-30, 6),
                           (-82, -30), (-114, -92)])), SKIN, drop=10)
    fringe = [(-118, -116), (-126, -200), (-50, -256), (60, -250), (126, -180), (118, -112), (86, -176), (20, -190),
              (-10, -160), (-40, -194), (-92, -172)]
    stage.sheet(spline(at(fringe), steps=6), hair, drop=6)
    if then:
        for side in (-1, 1):
            stage.sheet(spline(at([(0, 42), (side * 62, 32), (side * 86, 82), (side * 34, 96)])), WHITE, drop=4)
    else:
        stage.sheet(spline(at([(74, -250), (140, -292), (132, -226), (86, -222), (60, -196), (48, -240)])), RED, drop=6)
    lx, ly = look
    for side in (-1, 1):
        ex, ey = side * 46, -108 + side * tilt * 0.5
        stage.sheet(at(oval(ex, ey, 25, 29 * blink)), WHITE, shadow=0.2, drop=2)
        if blink > 0.3:
            stage.flat(at(oval(ex + lx * 8, ey + 3 + ly * 9, 14, 18 * blink)), (74, 44, 36))
            stage.flat(at(oval(ex + lx * 8, ey + 3 + ly * 9, 8, 11 * blink)), INK)
            stage.flat(at(oval(ex + lx * 8 - 6, ey - 5 + ly * 9, 5, 5, n=10)), (255, 255, 255))
        stage.line(at(oval(ex, ey + 2, 28, 31 * blink, a0=205, a1=335)), INK, 7 * s)
        inner, outer = {"sad": (-166, -148), "happy": (-156, -154), "wonder": (-170, -166)}[mood]
        stage.line(at([(side * 24, inner), (side * 46, (inner + outer) / 2 - 7), (side * 70, outer)]), HAIR, 9 * s)
        stage.flat(at(oval(side * 72, -62, 22, 13)), BLUSH, 0.55)
    stage.line(at([(4, -94), (13, -68), (-3, -64)]), SKIN_DARK, 6 * s)
    if mood == "happy":
        stage.sheet(at([(-36, -44), (36, -44), (24, -22), (0, -14), (-24, -22)]), (108, 40, 52), shadow=0, drop=1)
        stage.flat(at([(-28, -43), (28, -43), (22, -35), (-22, -35)]), WHITE)
    elif mood == "sad":
        stage.line(at(oval(0, -18, 24, 16, a0=208, a1=332)), (120, 48, 54), 8 * s)
    else:
        stage.sheet(at(oval(0, -30, 14, 17)), (108, 40, 52), shadow=0, drop=1)
    for side in (-1, 1):
        rest = (side * 96, 318)
        end = rest if reach is None or side < 0 else ((reach[0] - x) / s, (reach[1] - y) / s)
        elbow = ((side * 122 + end[0]) / 2 + side * 56, (98 + end[1]) / 2 + 40)
        arm, _, _ = tube(at([(side * 116, 100), elbow, end]), (36 * s, 28 * s, 20 * s))
        stage.sheet(arm, SKIN, drop=8)
        sleeve, _, _ = tube(at([(side * 104, 84), (side * 134, 128)]), (44 * s, 36 * s))
        stage.sheet(sleeve, dress, drop=4)
        stage.sheet(at(oval(end[0], end[1], 30, 26)), SKIN, drop=5)
        stage.sheet(at(oval(end[0] - side * 24, end[1] - 14, 12, 19, turn=-side * 40)), SKIN, drop=3)


def cake(stage: Stage, x: float, y: float, s: float, t: float, lit: float = 1.0) -> None:
    """A frosted cake on its plate, `(x, y)` the middle of its foot, its five candles burning as far as `lit`."""

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + (x, y)

    stage.sheet(at(oval(0, 0, 178, 34)), WHITE, drop=10)
    stage.sheet(at([(-142, -118), (142, -118), (146, -8), (0, 12), (-146, -8)]), PINK, drop=8)
    stage.sheet(at(oval(0, -118, 143, 30)), CREAM, drop=3)
    for k in range(9):
        dx = -128 + 32 * k
        stage.sheet(spline(at([(dx - 18, -110), (dx + 18, -110), (dx + 8, -74 + 12 * (k % 3)), (dx - 8, -74 + 12 * (k % 3))])), CREAM, shadow=0.15, drop=3)
    for k in range(5):
        dx, dy = -88 + 44 * k, -118 + (8 if k % 2 else -6)
        stage.sheet(at([(dx - 8, dy - 62), (dx + 8, dy - 62), (dx + 8, dy), (dx - 8, dy)]), (SEA, RED, LEAF, PLUM, SEA)[k], drop=3)
        if lit > k / 5:
            f = 1 + 0.16 * math.sin(t * 17 + 2.3 * k)
            stage.flat(at(oval(dx, dy - 90, 30 * f, 38 * f)), GOLD, 0.22)
            stage.sheet(spline(at([(dx, dy - 64), (dx + 13, dy - 82), (dx + 3 * math.sin(t * 9 + k), dy - 70 - 46 * f), (dx - 13, dy - 82)])), GOLD, shadow=0, drop=1)
            stage.flat(at(oval(dx, dy - 77, 5, 10)), (255, 244, 200))


def room(stage: Stage, t: float, wall=WALL, low=WALL_LOW) -> None:
    """A wall with paper dots, a window on the sea with a palm, and a wooden dado."""
    box(stage, -60, -60, W + 60, H + 60, wall, shadow=0, drop=0)
    for row in range(13):
        for col in range(8):
            stage.flat(oval(col * 150 + (row % 2) * 75 - 20, 90 + row * 118, 9, 9, n=10), low)
    box(stage, -60, 1500, W + 60, H + 60, low, drop=12)


def window(stage: Stage, x: float, y: float, sky, t: float, night: bool = False) -> None:
    """A framed window: sky, sea, a swaying palm, and a sun or a moon."""
    box(stage, x - 160, y - 190, x + 160, y + 190, sky, drop=14)
    disc = (CREAM, x + 76, y - 110) if night else (GOLD, x - 70, y - 100)
    stage.sheet(oval(disc[1], disc[2], 42, 42), disc[0], shadow=0.1, drop=3)
    if night:
        stage.flat(oval(disc[1] - 18, disc[2] - 10, 36, 36), sky)
    box(stage, x - 160, y + 60, x + 160, y + 190, SEA_DARK if night else SEA, drop=4)
    sway = 10 * math.sin(t * 1.7)
    trunk, _, _ = tube([(x + 96, y + 190), (x + 70, y + 40), (x + 40 + sway, y - 40)], (17, 12, 8))
    stage.sheet(trunk, WOOD_DARK, drop=6)
    for turn, reach in ((-160, 120), (-118, 104), (-62, 100), (-20, 118), (28, 96)):
        a = math.radians(turn + sway * 0.5)
        tip = (x + 40 + sway + math.cos(a) * reach, y - 40 + math.sin(a) * reach + 40)
        leaf, _, _ = tube([(x + 40 + sway, y - 42), ((x + 40 + tip[0]) / 2, y - 82 + math.sin(a) * 30), tip], (8, 17, 2))
        stage.sheet(leaf, LEAF, drop=4)
    for x0, y0, x1, y1 in ((-176, -206, 176, -186), (-176, 186, 176, 214), (-176, -200, -156, 196), (156, -200, 176, 196), (-6, -190, 6, 190)):
        box(stage, x + x0, y + y0, x + x1, y + y1, CREAM, drop=5)


def table(stage: Stage, y: float, x0: float = -60, x1: float = W + 60) -> None:
    """A table top and its cloth."""
    box(stage, x0, y, x1, y + 34, WOOD, drop=16)
    stage.sheet([(x0 + 40, y + 30), (x1 - 40, y + 30), *[(x, y + 130 + 26 * (i % 2)) for i, x in enumerate(np.linspace(x1 - 40, x0 + 40, 13))]], CREAM, drop=10)
    box(stage, x0 + 40, y + 74, x1 - 40, y + 92, RED, shadow=0, drop=1)


def pulled(stage: Stage, t: float, at: dict) -> None:
    """The hook: the Friday page leaves the wall in a hand, and the girl looks at the bare nail."""
    room(stage, t)
    u = span(t, 0.15, 1.0)
    rope = [(60, 560), (540, 590), (1020, 560)]
    stage.line(spline(rope, closed=False), WOOD_DARK, 8)
    stage.flat(oval(540, 590, 13, 13), INK)
    page(stage, 190, 738, "THURSDAY", "29", turn=-2 + math.sin(t * 2))
    page(stage, 890, 738, "SATURDAY", "31", turn=2 + math.sin(t * 2 + 1))
    bare = span(t, 0.7, 0.5)
    if bare > 0:
        for k in range(26):
            a0 = k * 360 / 26
            pts = turned(np.asarray([(-118, -140), (118, -140), (118, 140), (-118, 140)], np.float64), (540, 738), 0)
            p, q = pts[k % 4], pts[(k + 1) % 4]
            v = (k // 4) / 7 + a0 * 0
            stage.line([p + (q - p) * v, p + (q - p) * min(1.0, v + 0.08)], CREAM, 7, bare * 0.8)
    px, py = mix(540, 800, u), mix(738, 940, u) - 90 * math.sin(math.pi * u)
    turn = 16 * u + 3 * math.sin(t * 4)
    mood = "happy" if t < 0.6 else ("wonder" if t < at["but"] + 0.5 else "sad")
    look = (mix(0.0, 0.9, span(t, 0.4, 0.3)), -0.7) if t < at["but"] else (0.0, -0.95)
    girl(stage, 330, 1240, 1.12, t, mood, look)
    page(stage, px, py, "FRIDAY", "30", s=mix(1.0, 0.8, u), turn=turn)
    gone = span(t, at["but"] + 0.5, 0.9)
    hand(stage, px + 80 + 700 * gone, py + 100, turn=8)
    table(stage, 1545)
    cake(stage, 640, 1548, 1.15, t)


def night(stage: Stage, t: float, at: dict) -> None:
    """To bed on Thursday, up on Saturday: the sleeper, the window, and the page that changes over the bed."""
    woke = span(t, at["woke"] - 0.1, 0.45)
    room(stage, t, mix((58, 60, 110), (226, 160, 118), woke), mix((46, 46, 92), (196, 128, 104), woke))
    window(stage, 250, 800, mix(NIGHT, MORNING, woke), t, night=woke < 0.5)
    stage.flat(oval(760, 640, 12, 12), INK)
    if woke < 1:
        page(stage, 760, 800, "THURSDAY", "29", s=1.1)
    if woke > 0:
        page(stage, 760 + 40 * (1 - woke), mix(640, 800, woke), "SATURDAY", "31", s=1.1, turn=7 * (1 - spring(max(0.0, t - at["woke"]))))
    box(stage, 60, 1080, 150, 1640, WOOD, drop=14)
    stage.sheet(spline([(150, 1220), (300, 1170), (480, 1200), (490, 1330), (160, 1340)]), WHITE, drop=10)
    up = span(t, at["woke"] + 0.2, 0.5)
    hx, hy = mix(320, 350, up), mix(1230, 1100, up)
    stage.sheet(spline([(hx - 120, hy - 70), (hx - 30, hy - 130), (hx + 90, hy - 90), (hx + 96, hy + 40), (hx - 110, hy + 30)]), HAIR, drop=10)
    stage.sheet(oval(hx, hy, 92, 86, turn=0 if up else 12), SKIN, drop=8)
    stage.sheet(spline([(hx - 94, hy - 10), (hx - 60, hy - 84), (hx + 40, hy - 88), (hx + 94, hy - 22), (hx + 20, hy - 46)]), HAIR, drop=4)
    for side in (-1, 1):
        ex, ey = hx + side * 34, hy
        if up < 0.6:
            stage.line(oval(ex, ey - 6, 19, 13, a0=20, a1=160), INK, 7)
        else:
            stage.sheet(oval(ex, ey, 19, 22), WHITE, drop=2)
            stage.flat(oval(ex + 7, ey - 6, 10, 13), INK)
            stage.flat(oval(ex + 4, ey - 10, 4, 4, n=8), (255, 255, 255))
            stage.line([(ex - 20, ey - 40), (ex + 20, ey - 44)], HAIR, 7)
        stage.flat(oval(hx + side * 54, hy + 28, 17, 10), BLUSH, 0.55)
    if up < 0.6:
        stage.line(oval(hx, hy + 34, 16, 9, a0=30, a1=150), INK, 6)
        for k in range(3):
            v = (t * 0.5 + k / 3) % 1
            write(stage, hx + 110 + 80 * v, hy - 90 - 150 * v, "z", 40 + 40 * v, CREAM, (1 - v) * 0.9)
    else:
        stage.sheet(oval(hx, hy + 44, 15, 18), (108, 40, 52), shadow=0, drop=1)
    breath = 7 * math.sin(t * 2.2)
    stage.sheet(spline([(150, 1330), (330, 1270 + up * 40), (560, 1220 + breath), (820, 1290 - breath), (990, 1340), (1010, 1500), (150, 1500)]), RED, drop=18)
    for k in range(7):
        stage.flat(oval(260 + k * 112, 1420 + 24 * (k % 2), 24, 24), GOLD)
    box(stage, 120, 1490, 1030, 1570, WOOD, drop=12)
    box(stage, 980, 1180, 1050, 1640, WOOD, drop=14)


def flat_map(lon: float, lat: float) -> tuple[float, float]:
    """A longitude (east of Greenwich, 0 to 360) and latitude on the map's sheet."""
    return 70 + (lon - 140) * 17.2, 640 - (lat + 2) * 19.5


SAMOA = (187.9, -13.8)


@lru_cache(maxsize=1)
def coasts() -> tuple[np.ndarray, ...]:
    """Natural Earth's land rings that reach the map, in sheet pixels, longitudes unwrapped past 180."""
    layer = naturalearth.layer("land10")
    rings = []
    for i in range(len(layer.feature)):
        ring = np.array(layer.ring(i), np.float64)
        ring[:, 0] %= 360
        if layer.hole[i] or ring[:, 0].max() < 112 or ring[:, 0].min() > 205 or ring[:, 1].max() < -55 or ring[:, 1].min() > 2:
            continue
        if np.ptp(ring[:, 0]) > 200:
            continue
        x, y = flat_map(ring[:, 0], ring[:, 1])
        rings.append(np.stack([x, y], 1))
    return tuple(rings)


def date_line(swung: float) -> np.ndarray:
    """The line near Samoa: west of it before the night (`swung` 0), between it and American Samoa after (1)."""
    east = mix(183.6, 188.9, swung)
    return spline([flat_map(*p) for p in ((180, 0), (180, -4), (mix(182, 187.4, swung), -9), (east, -13.8),
                                          (mix(184, 186.5, swung), -19), (185, -27), (182, -39), (180, -47), (180, -56))],
                  closed=False, steps=16)


def chart(stage: Stage, t: float, at: dict) -> None:
    """The map: the line swings round Samoa in full view, then the Friday page drops into the sea, and the weeks come to agree."""
    swung = span(t, at["changed"] - 0.1, 1.25)
    closer = 1 - span(t, at["changed"] + 1.3, 0.9)
    zoom = 1 + 0.55 * closer
    fx, fy = flat_map(*SAMOA)
    stage.zoom, stage.eye = zoom, np.array((mix(W / 2, fx - 70, closer), mix(H / 2, fy + 90, closer)))
    box(stage, -600, -200, W + 700, H + 400, SEA, shadow=0, drop=0)
    for k in range(40):
        x, y = (k * 263) % 1250 - 80, 520 + (k * 157) % 1300
        stage.line(oval(x + 8 * math.sin(t * 1.5 + k), y, 26, 10, a0=20, a1=160), SEA_DARK, 6)
    for ring in coasts():
        if np.ptp(ring[:, 0]) + np.ptp(ring[:, 1]) > 6:
            stage.sheet(ring, LAND, drop=9)
    line = date_line(swung)
    for i in range(0, len(line) - 3, 5):
        stage.line(line[i : i + 4], CREAM, 9)
    for place in ((187.55, -13.65), (188.25, -13.95)):
        stage.sheet(oval(*flat_map(*place), 17, 11, turn=15), GOLD, drop=5)
    ax, ay = flat_map(189.35, -14.3)
    stage.sheet(oval(ax, ay, 8, 5), LAND, drop=3)
    lx, ly = flat_map(180, -38)
    tag(stage, lx + 26, ly, "date line", 30, color=INK, ink=CREAM)
    # The names stand on one side of the line and hop over as it swings past, so it is seen crossing the islands.
    over = span(t, at["changed"] + 0.15, 0.7)
    tag(stage, fx + mix(22, -108, over), fy - 62 - 26 * math.sin(math.pi * over), "SAMOA", 40, color=GOLD)
    tag(stage, *flat_map(146.5, -24), "AUSTRALIA", 34)
    if closer < 0.3:
        tag(stage, *flat_map(166, -44), "NEW ZEALAND", 30, 1 - closer / 0.3)
    agree = span(t, at["to"], 0.4)
    day = "FRI" if swung < 0.5 else "SAT"
    tag(stage, fx + mix(16, -84, over), fy + 58 - 26 * math.sin(math.pi * over), day, 40, color=RED if swung < 0.5 else CREAM, ink=CREAM if swung < 0.5 else INK)
    for k, (place, when) in enumerate((((146.5, -29.5), "australia"), ((172, -35.5), "new"))):
        u = spring((t - at[when]) / 0.6) if t >= at[when] else 0.0
        if agree > 0:
            x, y = flat_map(*place)
            tag(stage, x, y - (14 if k else 0), "SAT", 40 * (1 + 0.25 * max(0.0, u * (1 - span(t, at[when] + 0.3, 0.4)))), agree)
    fall = span(t, at["changed"] + 1.15, 1.2)
    if 0 < fall < 1:
        x, y = fx + 30, fy - 40 - 90 * math.sin(math.pi * min(1.0, fall * 1.2)) + 260 * fall * fall
        page(stage, x, y, "FRIDAY", "30", s=0.72 * (1 - 0.55 * max(0.0, fall - 0.6) / 0.4), turn=200 * fall)
    if fall >= 0.85:
        x, y = fx + 30, fy + 220
        for k in range(3):
            v = (t * 0.8 + k / 3) % 1
            stage.line(oval(x, y + 30, 30 + 90 * v, 10 + 26 * v), CREAM, 5, (1 - v) * 0.8)
        stage.sheet([(x - 46, y - 26), (x + 40, y - 46), (x + 56, y + 24), (x - 30, y + 26)], CREAM, drop=4)
        write(stage, x + 5, y - 6, "FRI 30", 24, RED)


def twice(stage: Stage, t: float, at: dict) -> None:
    """1892: the same Monday hangs twice, and the great-great-grandmother, a girl then, gets a cake under each."""
    room(stage, t, (176, 132, 92), (148, 106, 78))
    tag(stage, 540, 690, "1892", 62, spring((t - at["in2"]) / 0.5) if t >= at["in2"] else 0.0, INK, CREAM)
    first = span(t, at["lived"] - 0.1, 0.4)
    second = span(t, at["twice"] - 0.25, 0.4)
    for x, u in ((285, first), (795, second)):
        stage.flat(oval(x, 625, 12, 12), INK)
        if u > 0:
            page(stage, x, mix(300, 790, u), "MONDAY", "4", s=1.05 * u + 0.01, turn=(x - 540) / 120 + math.sin(t * 2 + x), month="JULY")
    glad = "happy" if t >= at["twice"] else "wonder"
    look = (-0.8, -0.6) if t < at["twice"] else ((0.8, -0.6) if t < at["so"] else (0.0, 0.0))
    girl(stage, 540, 1200, 1.08, t, glad, look, then=True)
    table(stage, 1545)
    for x, when in ((255, at["lived"] + 0.2), (825, at["twice"])):
        if t >= when:
            cake(stage, x, 1548 - 300 * (1 - span(t, when, 0.35)), 0.98, t, lit=span(t, when + 0.2, 0.6))


def given(stage: Stage, t: float, at: dict) -> None:
    """The girl catches her Friday under the portrait of the girl of 1892, and the candles are lit."""
    room(stage, t)
    window(stage, 540, 760, MORNING, t)
    drift = span(t, at["her"] - 0.1, 1.9)
    rest = (505, 1010)
    x = mix(1000, rest[0], drift) + 90 * math.sin(drift * math.pi * 3) * (1 - drift)
    y = mix(560, rest[1], drift)
    box(stage, 672, 940, 958, 1372, GOLD, drop=14)
    box(stage, 694, 962, 936, 1350, (214, 190, 156), shadow=0.2, drop=2)
    girl(stage, 815, 1150, 0.55, t + 1.3, "happy", (-0.7, 0.1), then=True)
    tag(stage, 815, 1392, "1892", 34, color=INK, ink=CREAM)
    mood = "wonder" if t < at["her"] + 1.5 else "happy"
    wave = span(t, at["which"], 0.4)
    # The arm goes up only as the page comes near, so it is never stretched across the room.
    near = span(drift, 0.55, 0.4)
    held = (mix(376, x + 70, near), mix(1488, y + 110, near))
    if t >= at["which"] + 0.4:
        held = (mix(held[0], 376, wave), mix(held[1], 1488, wave))
    girl(stage, 280, 1185, 0.95, t, mood, (0.8, -0.3) if t < at["which"] else (0.0, 0.0), reach=held)
    put = span(t, at["which"], 0.6)
    px, py = mix(x, 565, put), mix(y, 905, put)
    page(stage, px, py, "FRIDAY", "30", s=mix(0.7, 0.92, put), turn=mix(25 * (1 - drift) + 5 * math.sin(t * 3), 3 * math.sin(t * 2), put))
    table(stage, 1545)
    if t >= at["open"]:
        u = spring((t - at["open"]) / 0.5)
        tag(stage, 540, 626, "moody.tools", 62 * min(1.08, u), min(1.0, u * 2), INK, CREAM)
    blow = span(t, at["open"] + 0.9, 0.3)
    cake(stage, 540, 1548, 1.05, t, lit=1.0 - blow)


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds; each new picture slides up over the last like a sheet."""
    order = [(0.0, pulled), (at["in"], night), (at["it"], chart), (at["in2"], twice), (at["her"], given)]

    def shot(i):
        stage = Stage()
        order[i][1](stage, t, at)
        return stage.c

    i = max(k for k, (start, _) in enumerate(order) if t >= start - 0.2 or k == 0)
    frame = shot(i)
    u = span(t, order[i][0] - 0.2, 0.35) if i else 1.0
    if u < 1:
        under = shot(i - 1)
        cut = int(H * (1 - u))
        under[max(0, cut - 40) : cut] *= np.linspace(1.0, 0.55, cut - max(0, cut - 40), dtype=np.float32)[:, None, None]
        under[cut:] = frame[: H - cut]
        frame = under
    return np.clip(frame, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def skipped(ctx: Ctx, el: Element) -> None:
    """V108's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"skipped": skipped}
