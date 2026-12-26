# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map story on a globe: one great circle from Sagres to Quanzhou, and the same line on a flat map.

The `globe` is an orthographic view whose center is a point of the line and whose up direction is the line's heading
there, so the line stands straight up the screen while the world turns under it. That is the claim made visible: a
great circle through the center of this view projects to a straight segment. The `flat` map is the Mercator sheet of
the same stretch, where the same points make a curve and a ruled segment between the two ends runs through the sea,
its wet stretches found from the same mask the map is painted from.

`fold` is the way from one to the other: every point of the world is placed both on the flat sheet and on a north-up
globe whose center is the middle of the line, and drawn part of the way between, so the bow is seen to pull straight.
Circles of one true size ride along, large in the north on the sheet and alike on the globe.

The coasts are Natural Earth's, painted once onto a longitude-latitude sheet and sampled for every frame. The ends
are the two towns' own coordinates, which the length is measured from in the script's `.json`.
"""

from functools import lru_cache

import cv2
import numpy as np
from motionkit import naturalearth
from motionkit.core import Box
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

A, B = (-8.94, 37.01), (118.55, 24.78)
EARTH_KM = 6371.0
PER_DEGREE = 22
PAPER, SEA, LAND, HATCH = (243, 236, 220), (168, 196, 204), (232, 214, 170), (148, 176, 188)
INK, RED, SHEET, WET = (38, 34, 40), (214, 58, 40), (251, 248, 241), (30, 92, 150)
FLAT_X, FLAT_Y = 540, 1040
FOLD_RADIUS, FOLD_Y = 520.0, 1060.0
WIDE = (7.0, 54.0, 36.0)
POLAR = 82.0
NAVY = (33, 38, 58)
BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
FELL = "/usr/share/fonts/truetype/imfellenglish/IMFeENrm28P.ttf"


def vector(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Unit vectors, last axis `x y z`, of points given in degrees."""
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


START, END = vector(*A), vector(*B)
ARC = float(np.arccos(START @ END))
SIDE = (END - START * np.cos(ARC)) / np.sin(ARC)
LENGTH = ARC * EARTH_KM


def along(km: np.ndarray | float) -> np.ndarray:
    """The point of the line `km` from Sagres, as a unit vector."""
    w = np.asarray(km, dtype=float)[..., None] / EARTH_KM
    return START * np.cos(w) + SIDE * np.sin(w)


def heading(km: float) -> np.ndarray:
    """The unit direction of travel along the line at `km`."""
    return -START * np.sin(km / EARTH_KM) + SIDE * np.cos(km / EARTH_KM)


def lonlat(v: np.ndarray) -> tuple:
    """Longitude and latitude in degrees of unit vectors."""
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])), np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


def pixels(ring: np.ndarray) -> np.ndarray:
    """A ring of the source in sheet pixels."""
    return np.stack([(ring[:, 0] + 180) * PER_DEGREE, (90 - ring[:, 1]) * PER_DEGREE], 1).astype(np.int32)


@lru_cache(maxsize=1)
def sheet() -> tuple:
    """The painted world, longitude across and latitude down, and the mask that is 255 on land."""
    size = (180 * PER_DEGREE, 360 * PER_DEGREE)
    mask = np.zeros(size, np.uint8)
    for name, value in (("land10", 255), ("lakes10", 0)):
        layer = naturalearth.layer(name)
        for i in range(len(layer.feature)):
            cv2.fillPoly(mask, [pixels(layer.ring(i))], 0 if layer.hole[i] else value)
    art = np.zeros((*size, 3), np.uint8)
    art[:] = SEA
    for reach, width in ((13, 2), (25, 2)):
        near = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach)))
        ring, _ = cv2.findContours(near, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(art, ring, -1, HATCH, width, cv2.LINE_AA)
    art[mask > 0] = LAND
    for i in range(-180, 180, 15):
        cv2.line(art, ((i + 180) * PER_DEGREE, 0), ((i + 180) * PER_DEGREE, size[0]), (140, 140, 130), 1)
    for j in range(-75, 90, 15):
        cv2.line(art, (0, (90 - j) * PER_DEGREE), (size[1], (90 - j) * PER_DEGREE), (140, 140, 130), 1)
    borders = naturalearth.layer("countries50")
    for i in range(len(borders.feature)):
        cv2.polylines(art, [pixels(borders.ring(i))], True, (164, 138, 104), 2, cv2.LINE_AA)
    coast, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(art, coast, -1, INK, 3, cv2.LINE_AA)
    return art, mask


def ease(p: float) -> float:
    """`p` clipped to 0..1 and eased at both ends."""
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def keyed(ctx: Ctx, keys: list) -> tuple:
    """The values at this frame of `[cue, seconds, *values]` keys, each reached `seconds` after its cue."""
    now = np.array(keys[0][2:], dtype=float)
    for cue, seconds, *values in keys[1:]:
        p = ease((ctx.f - ctx.cue(cue)) / max(1.0, seconds * ctx.fps))
        now += (np.array(values, dtype=float) - now) * p
    return tuple(now)


def words(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, size: int, fill: tuple = INK, face: str = BLACK, card: tuple | None = None) -> None:
    """Text centered on a point, on a card or haloed so that it reads over the map."""
    font = ImageFont.truetype(face, size)
    if card:
        box = draw.textbbox((x, y), text, font=font, anchor="mm")
        draw.rounded_rectangle((box[0] - 20, box[1] - 14, box[2] + 20, box[3] + 14), 12, fill=card, outline=INK, width=4)
        draw.text((x, y), text, font=font, fill=fill, anchor="mm")
    else:
        draw.text((x, y), text, font=font, fill=fill, anchor="mm", stroke_width=7, stroke_fill=SHEET)


def stroke(image: np.ndarray, points: np.ndarray, color: tuple, width: int, edge: int = 8) -> None:
    """A line with a pale edge through screen points."""
    if len(points) < 2:
        return
    pts = [np.round(points * 16).astype(np.int32)]
    if edge:
        cv2.polylines(image, pts, False, SHEET, width + edge * 2, cv2.LINE_AA, 4)
    cv2.polylines(image, pts, False, color, width, cv2.LINE_AA, 4)


def basis(center: float, roll: float) -> tuple:
    """The right, up, and toward-the-viewer directions of a globe view centered `center` km along the line.

    `roll` in degrees turns it from the line's heading standing up the screen (0) to the line running left to right
    with north above it (90).
    """
    c = along(center)
    ahead = heading(center)
    north = np.cross(c, ahead)
    up = ahead * np.cos(np.radians(roll)) + north * np.sin(np.radians(roll))
    return np.cross(up, c), up, c


def globe_art(right: np.ndarray, up: np.ndarray, c: np.ndarray, radius: float, cy: float) -> np.ndarray:
    """The shaded globe in its sky."""
    cx = 500.0
    art, _ = sheet()
    ys, xs = np.mgrid[0:1920, 0:1080].astype(np.float32)
    u, v = (xs - cx) / radius, (cy - ys) / radius
    r2 = u * u + v * v
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    world = u[..., None] * right + v[..., None] * up + z[..., None] * c
    lon, lat = lonlat(world)
    face = cv2.remap(art, ((lon + 180) * PER_DEGREE).astype(np.float32), ((90 - lat) * PER_DEGREE).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    face *= (0.66 + 0.34 * z ** 0.6)[..., None]
    alpha = np.clip((1 - np.sqrt(r2)) * radius, 0, 1)[..., None]
    sky = np.zeros_like(face) + np.array(NAVY, np.float32)
    halo = np.clip(1 - (np.sqrt(r2) - 1) * radius / 46, 0, 1)[..., None]
    sky += (np.array((110, 140, 175), np.float32) - sky) * halo ** 2
    return np.clip(sky + (face - sky) * alpha, 0, 255).astype(np.uint8).copy()


@kind(arrive="cut", sound="none", moves=True)
def globe(ctx: Ctx, el: Element) -> None:
    """The turning globe under the line. Fields: `keys`, a list of `[cue, seconds, head_km, center_km, radius,
    screen_y, roll]`; `tags`, a list of `[cue, lon, lat, text, size, until]` standing on the world (`until` may be
    null); `stroll`, `[km, km_per_second]` for a walker on the line."""
    head, center, radius, cy, roll = keyed(ctx, el.get("keys"))
    head = max(0.0, min(head, LENGTH))
    cx = 500.0
    right, up, c = basis(center, roll)
    panel = globe_art(right, up, c, radius, cy)

    def place(points: np.ndarray) -> tuple:
        """Screen points in the panel of unit vectors, and whether each faces the viewer."""
        return np.stack([cx + points @ right * radius, cy - points @ up * radius], -1), points @ c > 0.02

    whole = along(np.linspace(0, LENGTH, 900))
    path, seen = place(whole)
    for i in range(0, len(path) - 8, 16):
        if seen[i] and seen[i + 8]:
            cv2.line(panel, tuple(path[i].astype(int)), tuple(path[i + 8].astype(int)), SHEET, 7, cv2.LINE_AA)
    if head > 1:
        part = along(np.linspace(0, head, 700))
        spot, _ = place(part)
        stroke(panel, spot[part @ c > 0], RED, 14)
    ends, seen = place(np.stack([START, END]))
    for i, reached in enumerate((True, head >= LENGTH - 20)):
        if reached and seen[i]:
            cv2.circle(panel, tuple(np.round(ends[i]).astype(int)), 22, SHEET, -1, cv2.LINE_AA)
            cv2.circle(panel, tuple(np.round(ends[i]).astype(int)), 15, RED, -1, cv2.LINE_AA)
    stroll = el.get("stroll")
    if 1 < head < LENGTH - 20 and not stroll:
        tip, _ = place(along(head))
        x, y = np.round(tip).astype(int)
        pulse = 26 + 7 * np.sin(ctx.t * 9)
        cv2.circle(panel, (x, y), int(pulse), SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, (x, y), int(pulse) - 8, RED, -1, cv2.LINE_AA)
    foot = None
    if stroll:
        km = stroll[0] + stroll[1] * (ctx.f - el.at) / ctx.fps
        foot, _ = place(along(km))
        walker(panel, foot, ctx.t)
    image = Image.fromarray(panel)
    draw = ImageDraw.Draw(image)
    for cue, tlon, tlat, text, size, until in el.get("tags", []):
        start = ctx.cue(cue)
        if ctx.f < start or (until is not None and ctx.f >= ctx.cue(until)):
            continue
        at, front = place(vector(tlon, tlat))
        if not front or not (0 <= at[0] <= 1080 and 0 <= at[1] <= 1920):
            continue
        grow = 0.6 + 0.4 * ease((ctx.f - start) / 7)
        wide = ImageFont.truetype(BLACK, size).getlength(text) / 2
        x = at[0]
        if abs(x - cx) < wide + 40:
            x = cx + wide + 56 if cx + 2 * wide + 76 <= 930 else cx - wide - 56
        x = min(max(x, wide + 40), 930 - wide - 20)
        words(draw, x, min(max(at[1], 570), 1520), text, int(size * grow), card=SHEET)
    ctx.canvas[:] = np.asarray(image, np.float32)


def walker(panel: np.ndarray, foot: np.ndarray, t: float) -> None:
    """A hiker with a pack and a staff, seen from the side, striding to the right with their soles on the line."""
    x, y = float(foot[0]), float(foot[1]) - 6
    phase = t * 5.4
    bob = 9 * abs(np.cos(phase))

    def p(dx: float, dy: float) -> tuple:
        return (int(x + 1.7 * dx), int(y + 1.7 * dy))

    hip, neck = (0, -82 - bob), (10, -150 - bob)
    legs = []
    for side in (0.0, np.pi):
        swing = np.sin(phase + side)
        lift = max(0.0, np.cos(phase + side)) * 22
        toe = (40 * swing, -lift)
        knee = ((hip[0] + toe[0]) / 2 + 12, (hip[1] + toe[1]) / 2)
        legs.append((hip, knee, toe))
    hand = (44 + 8 * np.sin(phase), -108 - bob)
    for color, more in ((SHEET, 14), (INK, 0)):
        for h, knee, toe in legs:
            cv2.line(panel, p(*h), p(*knee), color, 20 + more, cv2.LINE_AA)
            cv2.line(panel, p(*knee), p(*toe), color, 18 + more, cv2.LINE_AA)
            cv2.line(panel, p(*toe), p(toe[0] + 17, toe[1]), color, 14 + more, cv2.LINE_AA)
        cv2.line(panel, p(hand[0] - 2, hand[1] - 24), p(hand[0] + 16 + 14 * np.sin(phase), -4), color, 7 + more // 2, cv2.LINE_AA)
        cv2.line(panel, p(*hip), p(*neck), color, 40 + more, cv2.LINE_AA)
        cv2.circle(panel, p(14, -192 - bob), 34 + more // 2, color, -1, cv2.LINE_AA)
    cv2.ellipse(panel, p(-30, -122 - bob), (33, 48), 8, 0, 360, SHEET, -1, cv2.LINE_AA)
    cv2.ellipse(panel, p(-30, -122 - bob), (27, 42), 8, 0, 360, RED, -1, cv2.LINE_AA)
    cv2.line(panel, p(8, -138 - bob), p(*hand), INK, 16, cv2.LINE_AA)
    cv2.ellipse(panel, p(14, -212 - bob), (46, 30), 0, 180, 360, RED, -1, cv2.LINE_AA)
    cv2.line(panel, p(-22, -212 - bob), p(62, -212 - bob), RED, 10, cv2.LINE_AA)
    cv2.circle(panel, p(29, -194 - bob), 6, SHEET, -1, cv2.LINE_AA)


def merc(lat: np.ndarray) -> np.ndarray:
    """The Mercator y of a latitude, in degrees."""
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def mercator(lon: np.ndarray, lat: np.ndarray, view: tuple) -> np.ndarray:
    """Screen points on the flat map; `view` is pixels per degree and the lon and Mercator y at its middle."""
    scale, lon0, y0 = view
    return np.stack([FLAT_X + (lon - lon0) * scale, FLAT_Y - (merc(lat) - y0) * scale], -1)


def flat_sheet(view: tuple) -> tuple:
    """The flat map's picture, and the mask of its land."""
    art, mask = sheet()
    scale, lon0, y0 = view
    ys, xs = np.mgrid[0:1920, 0:1080].astype(np.float32)
    lon = (xs - FLAT_X) / scale + lon0
    y = (FLAT_Y - ys) / scale + y0
    lat = np.degrees(2 * np.arctan(np.exp(np.radians(y))) - np.pi / 2)
    mx, my = ((lon + 180) * PER_DEGREE).astype(np.float32), ((90 - lat) * PER_DEGREE).astype(np.float32)
    return tuple(cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for a in (art, mask))


def ends_and_names(panel: np.ndarray, a: np.ndarray, b: np.ndarray, show: float) -> Image.Image:
    """The two ends of the line, named on cards that are as opaque as `show`.

    A name fades out as its point leaves the picture: held at the edge, it would come to stand over another country.
    """
    for p in (a, b):
        cv2.circle(panel, tuple(p.astype(int)), 20, SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, tuple(p.astype(int)), 13, RED, -1, cv2.LINE_AA)
    image = Image.fromarray(panel)
    if show > 0:
        for p, name in ((a, "Portugal"), (b, "China")):
            inside = ease(min(p[0], 1080 - p[0], p[1], 1920 - p[1]) / 80)
            if inside <= 0:
                continue
            named = image.copy()
            words(ImageDraw.Draw(named), min(max(p[0], 140), 820), p[1] + 70, name, 40, card=SHEET)
            image = Image.blend(image, named, show * inside)
    return image


@kind(arrive="cut", sound="none", moves=True)
def flat(ctx: Ctx, el: Element) -> None:
    """The same line on a flat map, and a straight segment ruled between its ends. Fields: `rule`, the cue the
    segment is ruled from; `splash`, the cue its wet stretches are called on and the map closes in on them."""
    close = ease((ctx.f - ctx.cue(el.get("splash"))) / (0.7 * ctx.fps))
    near = (13.0, 26.0, 40.0)
    scale = WIDE[0] * (near[0] / WIDE[0]) ** close
    mix = (1 - WIDE[0] / scale) / (1 - WIDE[0] / near[0])
    view = (scale, WIDE[1] + (near[1] - WIDE[1]) * mix, WIDE[2] + (near[2] - WIDE[2]) * mix)
    art, mask = flat_sheet(view)
    panel = art.copy()
    curve = mercator(*lonlat(along(np.linspace(0, LENGTH, 900))), view)
    stroke(panel, curve, RED, 16)
    a, b = curve[0], curve[-1]
    done = ease((ctx.f - ctx.cue(el.get("rule"))) / (0.9 * ctx.fps))
    if done > 0:
        ruled = a + (b - a) * np.linspace(0, done, 1400)[:, None]
        cv2.line(panel, tuple(a.astype(int)), tuple(ruled[-1].astype(int)), SHEET, 24, cv2.LINE_AA)
        for i in range(0, len(ruled) - 1, 40):
            cv2.line(panel, tuple(ruled[i].astype(int)), tuple(ruled[min(i + 26, len(ruled) - 1)].astype(int)), INK, 10, cv2.LINE_AA)
        if ctx.f >= ctx.cue(el.get("splash")):
            x = np.clip(ruled[:, 0].astype(int), 0, 1079)
            y = np.clip(ruled[:, 1].astype(int), 0, mask.shape[0] - 1)
            wet = mask[y, x] < 128
            since = (ctx.f - ctx.cue(el.get("splash"))) / ctx.fps
            for i in range(0, len(ruled) - 6, 6):
                if wet[i] and wet[i + 6]:
                    cv2.line(panel, tuple(ruled[i].astype(int)), tuple(ruled[i + 6].astype(int)), WET, 30, cv2.LINE_AA)
            edges = np.flatnonzero(np.diff(np.r_[0, wet.astype(int), 0]))
            runs = sorted(zip(edges[::2], edges[1::2]), key=lambda r: r[0] - r[1])[:3]
            for k, (s, e) in enumerate(runs):
                mid = ruled[(s + e - 1) // 2]
                if 0 <= mid[0] < 930:
                    for ring in range(2):
                        p = (since * 1.4 + ring / 2 + k * 0.17) % 1
                        cv2.circle(panel, tuple(mid.astype(int)), int(20 + 90 * p), WET, max(1, int(11 * (1 - p))), cv2.LINE_AA)
    image = ends_and_names(panel, a, b, 1.0)
    ctx.canvas[:] = np.asarray(image, np.float32)


@lru_cache(maxsize=1)
def specks() -> tuple:
    """The world as a cloud of colored points for folding: longitudes, latitudes, unit vectors, and colors."""
    step = 0.15
    lon = np.arange(WIDE[1] - 180, WIDE[1] + 180, step, dtype=np.float32)
    lat = np.arange(POLAR, -80, -step, dtype=np.float32)
    lon, lat = (g.ravel() for g in np.meshgrid(lon, lat))
    art, _ = sheet()
    small = cv2.resize(art, (int(360 / step), int(180 / step)), interpolation=cv2.INTER_AREA)
    color = small[((90 - lat) / step).astype(int), (((lon + 180) % 360) / step).astype(int) % small.shape[1]]
    return lon, lat, vector(lon, lat).astype(np.float32), color


def between(lon: np.ndarray, lat: np.ndarray, v: np.ndarray, s: float) -> tuple:
    """Screen points `s` of the way from the flat map to the north-up globe, and their depth on the globe."""
    right, up, c = (axis.astype(v.dtype) for axis in basis(LENGTH / 2, 90))
    ball = np.stack([500 + v @ right * FOLD_RADIUS, FOLD_Y - v @ up * FOLD_RADIUS], -1)
    sheet_at = mercator(lon, lat, WIDE)
    return sheet_at + (ball - sheet_at) * s, v @ c


def folded(s: float) -> np.ndarray:
    """The world `s` of the way from the flat map to the globe, far side painted first."""
    lon, lat, v, color = specks()
    at, z = between(lon, lat, v, s)
    x, y = np.round(at[:, 0]).astype(np.int32), np.round(at[:, 1]).astype(np.int32)
    inside = (x >= 0) & (x < 1079) & (y >= 0) & (y < 1919)
    sky = np.array(SEA, np.float32) + (np.array(NAVY, np.float32) - np.array(SEA, np.float32)) * ease((s - 0.05) / 0.6)
    image = np.zeros((1920, 1080, 3), np.uint8)
    image[:] = sky.astype(np.uint8)
    around = np.linspace(WIDE[1] - 180, WIDE[1] + 180, 240)
    rim, pole = (between(around, np.full(240, deg), vector(around, np.full(240, deg)), s)[0] for deg in (POLAR - 0.3, 89.9))
    ice = tuple(int(part * (1 - 0.3 * s)) for part in SEA)
    cv2.fillPoly(image, [np.round(np.concatenate([rim, pole[::-1]])).astype(np.int32)], ice, cv2.LINE_AA)
    hit = np.zeros((1920, 1080), np.uint8)
    shade = 1 + (0.66 + 0.34 * np.clip(z, 0, 1) ** 0.6 - 1) * s
    for layer in (z < -0.35, (z >= -0.35) & (z < 0), (z >= 0) & (z < 0.5), z >= 0.5):
        pick = inside & layer
        if s > 0.97:
            pick = pick & (z > 0)
        px, py = x[pick], y[pick]
        value = (color[pick] * shade[pick, None]).astype(np.uint8)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            image[py + dy, px + dx] = value
            hit[py + dy, px + dx] = 255
    for _ in range(3):
        near = cv2.dilate(hit, np.ones((3, 3), np.uint8))
        grown = cv2.dilate(image * (hit[..., None] > 0), np.ones((3, 3), np.uint8))
        gap = (near > 0) & (hit == 0) & (cv2.erode(cv2.dilate(hit, np.ones((7, 7), np.uint8)), np.ones((7, 7), np.uint8)) > 0)
        image[gap] = grown[gap]
        hit[gap] = 255
    disk = np.zeros((1920, 1080), np.uint8)
    cv2.circle(disk, (500, int(FOLD_Y)), int(FOLD_RADIUS + 1600 * (1 - s) ** 2) - 2, 255, -1)
    image[disk == 0] = sky.astype(np.uint8)
    return image


def circles(panel: np.ndarray, s: float, grow: float) -> None:
    """Rings of one true size on the world, at three latitudes on two meridians."""
    for lon0 in (32.0, 88.0):
        for row, lat0 in enumerate((2.0, 31.0, 59.0)):
            size = np.radians(8.5) * ease(grow * 1.6 - row * 0.3)
            if size <= 0:
                continue
            c = vector(lon0, lat0)
            east = np.cross((0.0, 0.0, 1.0), c)
            east /= np.linalg.norm(east)
            north = np.cross(c, east)
            turn = np.linspace(0, 2 * np.pi, 90)[:, None]
            ring = c * np.cos(size) + (east * np.cos(turn) + north * np.sin(turn)) * np.sin(size)
            at, _ = between(*lonlat(ring), ring, s)
            pts = [np.round(at).astype(np.int32)]
            over = panel.copy()
            cv2.fillPoly(over, pts, (112, 60, 150), cv2.LINE_AA)
            cv2.addWeighted(over, 0.45, panel, 0.55, 0, panel)
            cv2.polylines(panel, pts, True, (82, 34, 122), 6, cv2.LINE_AA)


@kind(arrive="cut", sound="none", moves=True)
def fold(ctx: Ctx, el: Element) -> None:
    """The flat map folding into the globe or back. Fields: `keys`, a list of `[cue, seconds, fold, rings]`, where
    `fold` runs from 0 (flat) to 1 (globe) and `rings` from 0 (none) to 1 (full size)."""
    s, grow = keyed(ctx, el.get("keys"))
    if s < 0.002:
        panel = flat_sheet(WIDE)[0].copy()
    else:
        panel = folded(s)
    if s > 0.9:
        solid = globe_art(*basis(LENGTH / 2, 90), FOLD_RADIUS, FOLD_Y)
        weight = ease((s - 0.9) / 0.1)
        panel = cv2.addWeighted(solid, weight, panel, 1 - weight, 0)
    if grow > 0:
        circles(panel, s, grow)
    km = np.linspace(0, LENGTH, 900)
    v = along(km)
    curve, _ = between(*lonlat(v), v, s)
    stroke(panel, curve, RED, 18)
    if s < 0.01:
        spot = tuple(curve[int((0.12 + ctx.t * 0.42) % 1 * (len(curve) - 1))].astype(int))
        cv2.circle(panel, spot, 27, SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, spot, 17, INK, -1, cv2.LINE_AA)
    image = ends_and_names(panel, curve[0], curve[-1], 1.0)
    ctx.canvas[:] = np.asarray(image, np.float32)


@kind(arrive="cut", sound="slap", leave="cut", text=True)
def headline(ctx: Ctx, el: Element) -> None:
    """The line over the panel, on a strip of paper of one size. Fields: `tag`, `lines` (one or two strings)."""

    def make() -> np.ndarray:
        w, h = 870, 250
        art = Image.new("RGB", (w, h), SHEET)
        d = ImageDraw.Draw(art)
        d.rectangle((3, 3, w - 4, h - 4), outline=INK, width=5)
        small = ImageFont.truetype(BLACK, 30)
        d.text((w / 2, 38), el["tag"], font=small, fill=RED, anchor="mm")
        size = 92
        while size > 40 and max(ImageFont.truetype(FELL, size).getlength(line) for line in el["lines"]) > w - 50:
            size -= 2
        font = ImageFont.truetype(FELL, size)
        step = size * 1.02
        for i, line in enumerate(el["lines"]):
            d.text((w / 2, 150 + (i - (len(el["lines"]) - 1) / 2) * step), line, font=font, fill=INK, anchor="mm")
        return np.asarray(art, np.float32)

    art = ctx.piece(("headline", el.id), make)
    age = ctx.f - el.at
    lift = 0 if el.at == 0 else int(round(26 * (1 - ease(age / 6))))
    y, x = 268 + lift, 70
    h, w = art.shape[:2]
    ctx.canvas[y : y + h, x : x + w] = art
    ctx.mark(el, Box(x + 30, y + 20, x + w - 30, y + h - 20), True)


KINDS = {"globe": globe, "fold": fold, "flat": flat, "headline": headline}
