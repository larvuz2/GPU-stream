# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A first project style measured from reference pictures: a screenshot, a frame, a brand sheet.

What a picture says plainly is measured; what it does not is left to the
agent, who looks at the picture and sets it (`cutroom motion style from`
prints both lists):

- The palette: the pictures' pixels in CIELAB are clustered (`clusters`, a
  k-means seeded from the farthest points, so the same pictures give the
  same palette on every run) and the clusters given roles by area and
  contrast. `paper` is the field, the cluster that covers most of the
  picture and its border; `ink`, of the clusters that read on it at 4.5:1,
  the one whose area times contrast is largest (so neither a small
  overprint nor a large colored shape wins), else the one that contrasts most, pushed toward black or white
  until it reaches 4.5:1 (`readable`);
  `accent` the most colorful cluster that stands off the field, lifted
  toward black or white to `ACCENT_CONTRAST` where it reads less (and the
  report says so, with every role's contrast on the field); `sheet`
  the field's lightest companion (a card, a panel); `second` and `muted`
  the next most colorful and the quietest of what is left. `on-sheet` is
  filled in as the palette is loaded (`project.completed`).
- Light or dark field: the field's luminance.
- Grain: the spread of the fine residual (the picture less a blur of
  itself) where the picture is flat, so edges and texture do not count.
- Flat graphics, drawn by hand, or photographic: how much of the change
  across strong edges happens within a pixel (`_hardness`), how much of
  the picture is flat color (within `FLAT_LAB` of its cluster), and how
  much of it is a smooth tonal ramp once grain is blurred away (`_ramps`;
  a gray photograph is nearly all "flat" by its clusters, which lie on one
  line, but full of ramps). Hard edges read as clean graphics and
  continuous tone with soft edges (little flat color, or many ramps) as a
  photograph, a render, or a wash, all drawn on every frame with no boil;
  only soft edges on flat color read as handmade (a little boil, motion on
  twos).
- Vignette: how much darker the corners are than the middle.
- Type weight, a guess, and only where lettering is found (`_has_type`, a
  run of glyph-sized marks of one height): the median stroke width of the
  ink, from its distance transform; thick strokes guess the heavy faces,
  thin ones the type faces. A picture with no lettering sets no fonts.
  Fonts themselves cannot be measured.

Composition, motion, and the font are not measured. Every picture passes
`spec.confined` before it is read.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np
from PIL import Image

from . import core
from .core import contrast, luminance
from .spec import confined

SAMPLE_SIDE = 360
# Edges and grain are read near the pictures' own resolution: shrinking a picture softens its edges
DETAIL_SIDE = 2400
# The smallest side a reference may have: grain and edges are read over a few pixels' neighborhood
SMALLEST = 16
# An accent reads on the field at this ratio or is lifted to it (WCAG 2's ratio for large type and graphics)
ACCENT_CONTRAST = 3.0
# A pixel within this many CIELAB units of its cluster's center is flat color
FLAT_LAB = 12.0
# Under this share of flat-color pixels a reference is photographic: continuous tone, not drawn
PHOTO_FLAT = 0.45
# Over this share of smooth tonal ramps a soft-edged reference is continuous tone (photographs and renders measure 0.4 to 0.5, flat and grainy prints 0.05 to 0.25)
TONE_RAMPS = 0.35
# The blur that takes grain and print texture out before ramps are read, px
RAMP_BLUR = 3.0
CLUSTERS = 8
# Screenshots and flat graphics measure 0.745 and up (a cut edge is 1); paintings, renders, and photographs 0.57 to 0.71
HARD = 0.73
# The blur the fine residual is measured against, px: wide enough to catch printed and filmed grain
GRAIN_BLUR = 2.0


def load_rgb(path: str | Path, side: int) -> np.ndarray:
    """A picture inside the workspace as `uint8` RGB, its longer side made `side` px at most; transparency laid on white.

    It is shrunk while it is decoded (`Image.draft`, which JPEG decodes at a
    fraction of its size) and again before anything is converted, so an
    80-megapixel photograph costs what its small copy does. Raises
    `ValueError` with a sentence for a file that is no picture, one too
    large to read (`core.picture_problem`), or one under `SMALLEST` px a
    side, which has too few pixels to measure.
    """
    path = confined(path)
    problem = core.picture_problem(path, SMALLEST)
    if problem:
        raise ValueError(problem)
    with Image.open(path) as img:
        img.draft("RGB", (side, side))
        img.thumbnail((side, side), Image.Resampling.LANCZOS, reducing_gap=3.0)
        rgba = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb = rgba[..., :3] * (rgba[..., 3:] / 255) + 255 * (1 - rgba[..., 3:] / 255)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8)


def clusters(
    lab: np.ndarray, k: int = CLUSTERS, rounds: int = 12
) -> tuple[np.ndarray, np.ndarray]:
    """Lab pixels (`N x 3`) clustered into at most `k` colors: the centers and each one's share of the pixels, largest first.

    The first center is the mean; each next one the pixel farthest from the
    centers so far, so the seeding needs no randomness. Clusters whose
    centers fall within 6 Lab units of each other are merged.
    """
    centers = [lab.mean(axis=0)]
    for _ in range(k - 1):
        d = np.min(np.stack([np.sum((lab - c) ** 2, axis=1) for c in centers]), axis=0)
        centers.append(lab[int(np.argmax(d))])
    c = np.stack(centers)
    for _ in range(rounds):
        label = np.argmin(((lab[:, None, :] - c[None]) ** 2).sum(axis=2), axis=1)
        c = np.stack(
            [
                lab[label == i].mean(axis=0) if np.any(label == i) else c[i]
                for i in range(len(c))
            ]
        )
    share = np.bincount(label, minlength=len(c)) / len(lab)
    merged: list[tuple[np.ndarray, float]] = []
    for i in np.argsort(-share):
        for j, (mc, ms) in enumerate(merged):
            if np.linalg.norm(mc - c[i]) < 6:
                merged[j] = (
                    (mc * ms + c[i] * share[i]) / (ms + share[i]),
                    ms + share[i],
                )
                break
        else:
            if share[i] > 0:
                merged.append((c[i], float(share[i])))
    return np.stack([m for m, _ in merged]), np.array([s for _, s in merged])


def lab_to_rgb(lab: np.ndarray) -> core.Color:
    """One OpenCV 8-bit Lab color as RGB."""
    px = np.clip(np.round(lab), 0, 255).astype(np.uint8).reshape(1, 1, 3)
    r, g, b = cv2.cvtColor(px, cv2.COLOR_LAB2RGB)[0, 0]
    return float(r), float(g), float(b)


def chroma(lab: np.ndarray) -> float:
    """How colorful an OpenCV 8-bit Lab color is: its distance from gray."""
    return float(math.hypot(lab[1] - 128, lab[2] - 128))


def readable(color: core.Color, field: core.Color, ratio: float = 4.5) -> core.Color:
    """A color moved toward black or white (whichever the field is farther from) until it contrasts with the field by `ratio`."""
    target = (0.0, 0.0, 0.0) if luminance(field) > 0.4 else (255.0, 255.0, 255.0)
    for step in range(21):
        moved = core.mix(color, target, step / 20)
        if contrast(moved, field) >= ratio:
            return moved
    return target


def hex_of(color: core.Color) -> str:
    """A color as `#RRGGBB`."""
    return "#" + "".join(f"{int(round(v)):02X}" for v in color)


def measure(pictures: Sequence[str | Path]) -> dict[str, Any]:
    """What the pictures say about a style: roles, field, grain, edges, vignette, and a guessed type weight (see the module docstring)."""
    small = [load_rgb(p, SAMPLE_SIDE) for p in pictures]
    lab = np.concatenate(
        [cv2.cvtColor(img, cv2.COLOR_RGB2LAB).reshape(-1, 3) for img in small]
    ).astype(np.float64)
    step = max(1, len(lab) // 60000)
    centers, share = clusters(lab[::step])
    border = np.concatenate(
        [_border(cv2.cvtColor(img, cv2.COLOR_RGB2LAB)) for img in small]
    ).astype(np.float64)
    near = np.argmin(((border[:, None, :] - centers[None]) ** 2).sum(axis=2), axis=1)
    border_share = np.bincount(near, minlength=len(centers)) / max(1, len(border))
    paper_i = int(np.argmax(share + border_share))
    rgb = [lab_to_rgb(c) for c in centers]
    paper = rgb[paper_i]
    rest = [i for i in range(len(centers)) if i != paper_i and share[i] >= 0.004]
    readable_ones = [i for i in rest if contrast(rgb[i], paper) >= 4.5]
    ink_i = (
        max(
            readable_ones,
            key=lambda i: share[i] * contrast(rgb[i], paper),
            default=None,
        )
        if readable_ones
        else max(rest, key=lambda i: contrast(rgb[i], paper), default=None)
    )
    ink = readable(rgb[ink_i] if ink_i is not None else (0.0, 0.0, 0.0), paper)
    rest = [i for i in rest if i != ink_i]
    colorful = sorted(
        rest,
        key=lambda i: (
            -chroma(centers[i]) * min(3.0, contrast(rgb[i], paper)) * share[i] ** 0.2
        ),
    )
    accent_i = colorful[0] if colorful else None
    accent_raw = rgb[accent_i] if accent_i is not None else ink
    accent = readable(accent_raw, paper, ACCENT_CONTRAST)
    rest = [i for i in rest if i != accent_i]
    dark = luminance(paper) < 0.2
    light = (
        [i for i in rest if luminance(rgb[i]) > luminance(paper)]
        if not dark
        else [i for i in rest if luminance(rgb[i]) > 0.5]
    )
    sheet_i = max(light, key=lambda i: share[i], default=None)
    sheet = (
        rgb[sheet_i]
        if sheet_i is not None
        else (
            core.mix(paper, (255.0, 255.0, 255.0), 0.6)
            if not dark
            else core.mix(ink, paper, 0.08)
        )
    )
    rest = [i for i in rest if i != sheet_i]
    palette = {
        "paper": hex_of(paper),
        "ink": hex_of(ink),
        "accent": hex_of(accent),
        "sheet": hex_of(sheet),
    }
    second_i = colorful[1] if len(colorful) > 1 and colorful[1] in rest else None
    if second_i is not None:
        palette["second"] = hex_of(readable(rgb[second_i], paper, 2.2))
    quiet = min(
        (i for i in rest if i != second_i),
        key=lambda i: chroma(centers[i]),
        default=None,
    )
    palette["muted"] = hex_of(
        rgb[quiet] if quiet is not None else core.mix(paper, ink, 0.45)
    )
    detail = [load_rgb(p, DETAIL_SIDE) for p in pictures]
    grain = float(np.mean([_grain(img) for img in detail]))
    hard = float(np.mean([_hardness(img) for img in detail]))
    ramps = float(np.mean([_ramps(img) for img in detail]))
    vignette = float(np.mean([_vignette(img) for img in small]))
    stroke = _stroke(small, ink)
    sampled = lab[::step]
    nearest = np.min(((sampled[:, None, :] - centers[None]) ** 2).sum(axis=2), axis=1)
    flat = float(np.mean(nearest < FLAT_LAB**2))
    return {
        "flat": flat,
        "ramps": ramps,
        "photo": hard < HARD and (flat < PHOTO_FLAT or ramps >= TONE_RAMPS),
        "type": any(_has_type(img) for img in detail),
        "lifted": (hex_of(accent_raw), contrast(accent_raw, paper))
        if hex_of(accent_raw) != hex_of(accent)
        else None,
        "palette": palette,
        "dark": dark,
        "grain": grain,
        "hard": hard,
        "vignette": vignette,
        "stroke": stroke,
        "shares": {
            role: round(float(share[i]), 3)
            for role, i in (
                ("paper", paper_i),
                ("ink", ink_i),
                ("accent", accent_i),
                ("sheet", sheet_i),
            )
            if i is not None
        },
    }


def _border(lab: np.ndarray) -> np.ndarray:
    """The pixels of a picture's outer twentieth on every side."""
    h, w = lab.shape[:2]
    b = max(1, min(h, w) // 20)
    return np.concatenate(
        [
            lab[:b].reshape(-1, 3),
            lab[-b:].reshape(-1, 3),
            lab[:, :b].reshape(-1, 3),
            lab[:, -b:].reshape(-1, 3),
        ]
    )


def _grain(img: np.ndarray) -> float:
    """The spread, in 8-bit levels, of the fine residual where the picture is flat."""
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    smooth = cv2.GaussianBlur(gray, (0, 0), 2.0)
    edges = cv2.magnitude(
        cv2.Sobel(smooth, cv2.CV_32F, 1, 0), cv2.Sobel(smooth, cv2.CV_32F, 0, 1)
    )
    flat = edges < np.percentile(edges, 50)
    residual = (gray - cv2.GaussianBlur(gray, (0, 0), GRAIN_BLUR))[flat]
    return float(residual.std()) if residual.size else 0.0


def _ramps(img: np.ndarray) -> float:
    """The share of a picture that is a smooth tonal ramp: a gentle, even slope once a `RAMP_BLUR` blur has taken out grain and print texture.

    A slope between 0.3 and 4 levels a pixel with almost no curvature is
    shading (a cheek, a lit wall, a sky); flat color has no slope, an edge
    or a texture too much or too uneven a one.
    """
    gray = cv2.GaussianBlur(
        cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), RAMP_BLUR
    )
    slope = (
        np.hypot(
            cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3),
            cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3),
        )
        / 8
    )
    bend = np.abs(cv2.Laplacian(gray, cv2.CV_32F))
    return float(np.mean((slope > 0.3) & (slope < 4) & (bend < 0.6)))


def _hardness(img: np.ndarray) -> float:
    """How much of the change across a picture's strongest edges happens in its steepest pixel, 0 to 1: `HARD` and up for clean graphics.

    Across every three pixels whose ends differ most (the top 2%), the
    largest one-pixel step is compared with the whole change: a cut edge
    makes it in one step (1), an antialiased one in about two (0.5 to 0.7),
    a brushed or blurred one over all three (near 1/3).
    """
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    steps = np.abs(np.diff(gray, axis=1))
    one = np.maximum(np.maximum(steps[:, :-2], steps[:, 1:-1]), steps[:, 2:])
    three = np.abs(gray[:, 3:] - gray[:, :-3])
    strong = three > np.percentile(three, 98)
    if not np.any(strong):
        return 1.0
    return float(np.mean(np.clip(one[strong] / np.maximum(three[strong], 1e-3), 0, 1)))


def _vignette(img: np.ndarray) -> float:
    """How much darker a picture's corners are than its middle, 0 for none."""
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    h, w = gray.shape
    c = max(2, min(h, w) // 8)
    middle = gray[h // 2 - c : h // 2 + c, w // 2 - c : w // 2 + c].mean()
    corners = np.mean(
        [
            gray[:c, :c].mean(),
            gray[:c, -c:].mean(),
            gray[-c:, :c].mean(),
            gray[-c:, -c:].mean(),
        ]
    )
    return float(max(0.0, (middle - corners) / max(1.0, middle)))


def _has_type(img: np.ndarray) -> bool:
    """Whether a picture seems to carry lettering: a run of glyph-sized marks of one height, in any color.

    Marks are what stands out from its neighborhood, darker or lighter (a
    local threshold, both ways, so light type on a dark screen counts as
    dark type on paper does); lettering gives a dozen or more marks of a
    glyph's size whose heights agree (their spread under half their
    median), where a photograph's patches and an illustration's shapes do
    not.
    """
    scale = min(1.0, 1200 / max(img.shape[:2]))
    work = (
        cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        if scale < 1
        else img
    )
    gray = cv2.cvtColor(work, cv2.COLOR_RGB2GRAY).astype(np.float32)
    local = cv2.blur(gray, (31, 31))
    side = min(work.shape[:2])
    for mask in (gray < local - 40, gray > local + 40):
        n, _, stats, _ = cv2.connectedComponentsWithStats(
            mask.astype(np.uint8), connectivity=8
        )
        heights = [
            h
            for _, _, w, h, area in stats[1:n]
            if side * 0.008 <= h <= side * 0.08
            and 0.1 <= w / max(1, h) <= 2.5
            and area >= 10
        ]
        if len(heights) >= 12:
            q1, med, q3 = np.percentile(heights, [25, 50, 75])
            if (q3 - q1) < 0.5 * med:
                return True
    return False


def _stroke(images: Sequence[np.ndarray], ink: core.Color) -> float:
    """The median stroke width of the ink, as a fraction of the pictures' short side (0 where no ink is found)."""
    widths = []
    for img in images:
        d = np.sqrt(
            ((img.astype(np.float32) - np.array(ink, np.float32)) ** 2).sum(axis=2)
        )
        mask = (d < 60).astype(np.uint8)
        if mask.mean() < 0.002:
            continue
        dist = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
        ridge = dist[(dist > 0) & (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8)))]
        if ridge.size:
            widths.append(2 * float(np.median(ridge)) / min(img.shape[:2]))
    return float(np.median(widths)) if widths else 0.0


def style_data(
    name: str, pictures: Sequence[str | Path], found: dict[str, Any], base: str | None
) -> dict[str, Any]:
    """The JSON of a first style from a measurement: its palette, grain, motion settings, background, and guessed fonts."""
    hard = found["hard"] >= HARD
    drawn_by_hand = not hard and not found["photo"]
    heavy = found["stroke"] >= 0.012
    # Screenshots measure 0 to 1 level, printed and filmed pictures 2 to 11; the grain multiplies by 1 plus amount times unit noise
    amount = round(min(0.1, max(0.0, (found["grain"] - 1.0) / 50)), 3)
    amount = amount if amount >= 0.01 else 0.0
    data: dict[str, Any] = {
        "_measured_from": [str(p) for p in pictures],
        "_not_measured": "composition and motion, and fonts unless lettering was found (then only guessed from its stroke): set them after looking at the pictures",
        "title": name.replace("-", " ").replace("_", " ").title(),
        "summary": f"Measured from {', '.join(Path(p).name for p in pictures)}.",
    }
    if base:
        data["base"] = base
    data["palette"] = found["palette"]
    if found["type"]:
        data["fonts"] = (
            {"title": "heavy", "label": "display", "body": "heavy"}
            if heavy
            else {"title": "display", "label": "type-bold", "body": "type"}
        )
    data["grain"] = (
        {
            "amount": amount,
            "specks": 120 if amount >= 0.03 else 0,
            "dark": found["dark"],
        }
        if amount > 0
        else False
    )
    data["twos"] = drawn_by_hand
    data["boil"] = [1.2, 0.35] if drawn_by_hand else [0, 0]
    if not base:
        data["background"] = (
            {"color": "paper", "vignette": round(min(0.5, found["vignette"]), 2)}
            if found["vignette"] >= 0.06
            else "paper"
        )
    return data


def report(found: dict[str, Any], data: dict[str, Any]) -> list[str]:
    """What was measured and what was not, a line each, for the agent to read."""
    shares = found["shares"]
    lines = ["measured:"]
    paper = core.hex_rgb(found["palette"]["paper"])
    for role, value in found["palette"].items():
        share = f", {shares[role] * 100:.0f}% of the picture" if role in shares else ""
        reads = (
            ""
            if role == "paper"
            else f"{contrast(core.hex_rgb(value), paper):.1f}:1 on paper"
        )
        lines.append(f"  {role:7} {value}  ({reads}{share})".replace("(, ", "("))
    if found["lifted"]:
        was, ratio = found["lifted"]
        lines.append(
            f"  accent  lifted from {was}, which reads at {ratio:.1f}:1 on paper, to {found['palette']['accent']} ({ACCENT_CONTRAST:g}:1)"
        )
    lines.append(f"  field   {'dark' if found['dark'] else 'light'}")
    lines.append(
        f"  grain   {found['grain']:.1f} levels -> {data['grain'] if data['grain'] else 'none'}"
    )
    kind = (
        "continuous tone (a photograph, render, or wash)"
        if found["photo"]
        else ("flat graphics" if found["hard"] >= HARD else "drawn by hand")
    )
    lines.append(
        f"  look    {kind} (edges {found['hard']:.2f}, flat color {found['flat'] * 100:.0f}%, ramps {found['ramps'] * 100:.0f}%) -> twos {data['twos']}, boil {data['boil']}"
    )
    lines.append(f"  corners {found['vignette'] * 100:.0f}% darker than the middle")
    if found["type"]:
        lines.append(
            f"  type    lettering found, stroke {found['stroke'] * 100:.1f}% of the short side -> guessed {'heavy' if found['stroke'] >= 0.012 else 'light'} faces: {data['fonts']}"
        )
    else:
        lines.append("  type    no lettering found; fonts left to you")
    lines.append(
        "not measured: the font itself, composition, and motion; look at the pictures and set fonts, kinds, and background"
    )
    return lines
