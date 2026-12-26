# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map story on a globe: one great circle from Sagres to Quanzhou, and the same line on a flat map.

The `globe` is an orthographic view whose center is a point of the line and whose up direction is the line's heading
there, so the line stands straight up the screen while the world turns under it. That is the claim made visible: a
great circle through the center of this view projects to a straight segment. The `flat` map is the Mercator sheet of
the same stretch, where the same points make a curve and a ruled segment between the two ends runs through the sea,
its wet stretches found from the same mask the map is painted from.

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
FLAT_TOP = 540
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


@kind(arrive="cut", sound="none", moves=True)
def globe(ctx: Ctx, el: Element) -> None:
    """The turning globe under the line. Fields: `keys`, a list of `[cue, seconds, head_km, center_km, radius,
    screen_y]`; `tags`, a list of `[cue, lon, lat, text, size, until]` standing on the world (`until` may be null)."""
    head, center, radius, cy = keyed(ctx, el.get("keys"))
    head = max(0.0, min(head, LENGTH))
    cx = 500.0
    c = along(center)
    up = heading(center)
    right = np.cross(up, c)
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
    panel = np.clip(sky + (face - sky) * alpha, 0, 255).astype(np.uint8).copy()

    def place(points: np.ndarray) -> tuple:
        """Screen points in the panel of unit vectors, and whether each faces the viewer."""
        return np.stack([cx + points @ right * radius, cy - points @ up * radius], -1), points @ c > 0.02

    spot, _ = place(along(np.linspace(0, max(1.0, head), 500)))
    front = along(np.linspace(0, max(1.0, head), 500)) @ c > 0
    stroke(panel, spot[front], RED, 14)
    ends, seen = place(np.stack([START, END]))
    for i, reached in enumerate((True, head >= LENGTH - 20)):
        if reached and seen[i]:
            cv2.circle(panel, tuple(np.round(ends[i]).astype(int)), 22, SHEET, -1, cv2.LINE_AA)
            cv2.circle(panel, tuple(np.round(ends[i]).astype(int)), 15, RED, -1, cv2.LINE_AA)
    tip, _ = place(along(head))
    if head < LENGTH - 20:
        x, y = np.round(tip).astype(int)
        pulse = 26 + 7 * np.sin(ctx.t * 9)
        cv2.circle(panel, (x, y), int(pulse), SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, (x, y), int(pulse) - 8, RED, -1, cv2.LINE_AA)
    standing = el.get("walker")
    if standing:
        walker(panel, ends[0], ctx.t)
    image = Image.fromarray(panel)
    draw = ImageDraw.Draw(image)
    if standing:
        words(draw, max(250, ends[0][0] - 190), ends[0][1] - 290, "NO KNOWN WALKER", 42, card=SHEET)
    for cue, tlon, tlat, text, size, until in el.get("tags", []):
        start = ctx.cue(cue)
        if ctx.f < start or (until is not None and ctx.f >= ctx.cue(until)):
            continue
        at, front = place(vector(tlon, tlat))
        if not front:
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
    """A walker standing at the start of the line, shifting their weight and not setting off."""
    x, y = foot[0] - 120, foot[1] + 10 * abs(np.sin(t * 3)) - 10

    def p(dx: float, dy: float) -> tuple:
        return (int(x + dx), int(y + dy))

    for color, more in ((SHEET, 14), (INK, 0)):
        cv2.line(panel, p(-30, 0), p(0, -60), color, 16 + more, cv2.LINE_AA)
        cv2.line(panel, p(30, 0), p(0, -60), color, 16 + more, cv2.LINE_AA)
        cv2.line(panel, p(0, -60), p(0, -130), color, 34 + more, cv2.LINE_AA)
        cv2.line(panel, p(0, -120), p(40, -80), color, 12 + more, cv2.LINE_AA)
        cv2.circle(panel, p(0, -168), 24 + more // 2, color, -1, cv2.LINE_AA)
    cv2.line(panel, p(-18, -128), p(-30, -80), RED, 24, cv2.LINE_AA)


def mercator(lon: np.ndarray, lat: np.ndarray, view: tuple) -> np.ndarray:
    """Screen points on the flat map's panel; `view` is pixels per degree and the lon and Mercator y at its middle."""
    scale, lon0, y0 = view
    y = np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))
    return np.stack([540 + (lon - lon0) * scale, 500 - (y - y0) * scale], -1)


def flat_sheet(view: tuple) -> tuple:
    """The flat map's picture under the headline, and the mask of its land."""
    art, mask = sheet()
    scale, lon0, y0 = view
    ys, xs = np.mgrid[0 : 1920 - FLAT_TOP, 0:1080].astype(np.float32)
    lon = (xs - 540) / scale + lon0
    y = (500 - ys) / scale + y0
    lat = np.degrees(2 * np.arctan(np.exp(np.radians(y))) - np.pi / 2)
    mx, my = ((lon + 180) * PER_DEGREE).astype(np.float32), ((90 - lat) * PER_DEGREE).astype(np.float32)
    return tuple(cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for a in (art, mask))


@kind(arrive="cut", sound="none", moves=True)
def flat(ctx: Ctx, el: Element) -> None:
    """The same line on a flat map. The line arrives straight, standing where the last view of the globe left it,
    and bends into its curve. Fields: `bend`, the cue the curve is complete on; `rule`, the cue the straight segment is ruled from; `splash`, the cue
    its wet stretches are called on and the map closes in on them."""
    close = ease((ctx.f - ctx.cue(el.get("splash"))) / (0.7 * ctx.fps))
    wide, near = (7.0, 54.0, 36.0), (17.0, 12.0, 40.0)
    scale = wide[0] * (near[0] / wide[0]) ** close
    mix = (1 - wide[0] / scale) / (1 - wide[0] / near[0])
    view = (scale, wide[1] + (near[1] - wide[1]) * mix, wide[2] + (near[2] - wide[2]) * mix)
    art, mask = flat_sheet(view)
    panel = art.copy()
    km = np.linspace(0, LENGTH, 900)
    curve = mercator(*lonlat(along(km)), view)
    bent = ease((ctx.f - ctx.cue(el.get("bend"))) / (1.0 * ctx.fps) + 1)
    if bent < 1:
        standing = np.stack([np.full(len(km), 500.0), 1060 - 520 * np.sin((km - LENGTH / 2) / EARTH_KM) - FLAT_TOP], -1)
        curve = standing + (curve - standing) * bent
    stroke(panel, curve, RED, 13)
    a, b = curve[0], curve[-1]
    since_bent = (ctx.f - ctx.cue(el.get("bend"))) / ctx.fps
    if since_bent > 0 and close == 0:
        dot = tuple(curve[int(since_bent * 0.7 % 1 * (len(curve) - 1))].astype(int))
        cv2.circle(panel, dot, 19, SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, dot, 12, INK, -1, cv2.LINE_AA)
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
                        cv2.circle(panel, tuple(mid.astype(int)), int(20 + 70 * p), WET, max(1, int(9 * (1 - p))), cv2.LINE_AA)
    for p in (a, b):
        cv2.circle(panel, tuple(p.astype(int)), 20, SHEET, -1, cv2.LINE_AA)
        cv2.circle(panel, tuple(p.astype(int)), 13, RED, -1, cv2.LINE_AA)
    image = Image.fromarray(panel)
    draw = ImageDraw.Draw(image)
    for p, name in ((a, "Portugal"), (b, "China")):
        if 0 < p[0] < 1080 and since_bent > -0.1:
            size = int(36 * (0.6 + 0.4 * ease((since_bent + 0.1) * 4)))
            words(draw, min(max(p[0], 140), 830), p[1] + 70, name, size, card=SHEET)
    words(draw, 440, 70, "THE SAME LINE", 40, fill=SHEET, card=RED)
    if done >= 1:
        words(draw, 440, 860, "RULED STRAIGHT: WET", 44, fill=SHEET, card=WET if ctx.f >= ctx.cue(el.get("splash")) else INK)
    ctx.canvas[:FLAT_TOP] = NAVY
    ctx.canvas[FLAT_TOP:1920] = np.asarray(image, np.float32)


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


KINDS = {"globe": globe, "flat": flat, "headline": headline}
