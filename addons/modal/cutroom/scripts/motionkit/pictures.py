# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A person's picture made a cut-out piece a scene can place: its backdrop taken away, then one of three looks.

The subject is found one of two ways. A picture whose alpha already marks it
(a PNG with transparency covering part of its edge) keeps that alpha. Any
other picture needs a plain backdrop: the median color of its outermost
pixels is the backdrop, every pixel near enough that color (in CIELAB, the
threshold widened by how much the edge itself varies) and connected to the
edge is taken away, which leaves a white shirt on a white wall alone where
the two do not touch. Specks are opened away, the subject's holes filled,
parts smaller than a fiftieth of the largest dropped, and the edge pulled in
a pixel and feathered so no rim of the backdrop survives. A picture whose
edge is busy (a street, a room) is refused with what to do instead, rather
than cut badly.

The looks:

- `halftone`: newsprint, a 45-degree dot screen over the grays, cut out with
  scissors in a white edge with a soft shadow;
- `paper`: flat colored paper, the picture's colors reduced to six by
  k-means in CIELAB and laid as paper of those colors, on a cream backing
  with a torn edge and a fiber rim;
- `silhouette`: one dark flat shape with a slightly rough edge.

Everything is seeded by the picture's own bytes, so a piece is made the same
way every time.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from . import core
from .spec import confined, written

LOOKS = ("halftone", "paper", "silhouette")
EDGE_WIDTH = 4
PLAIN_SPREAD = 14.0
COLORS = 6
SILHOUETTE = (28.0, 26.0, 25.0)
BACKING = (248.0, 244.0, 234.0)


class PictureError(ValueError):
    """A picture that cannot be made a piece, with what to do about it."""


def load(path: str | Path) -> np.ndarray:
    """A picture file as `uint8` RGBA, turned upright by its EXIF orientation."""
    try:
        with Image.open(path) as im:
            return np.array(ImageOps.exif_transpose(im).convert("RGBA"))
    except (OSError, ValueError) as e:
        raise PictureError(f"cannot read {path}: {e}") from e


def has_cutout(piece: np.ndarray) -> bool:
    """Whether a picture's alpha already marks its subject: a tenth or more of its edge transparent."""
    a = piece[..., 3]
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    return bool((edge < 32).mean() >= 0.1)


def _edge_pixels(lab: np.ndarray, width: int = EDGE_WIDTH) -> np.ndarray:
    return np.concatenate(
        [lab[:width].reshape(-1, 3), lab[-width:].reshape(-1, 3), lab[:, :width].reshape(-1, 3), lab[:, -width:].reshape(-1, 3)]
    )


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    """A mask with every region it encloses filled."""
    h, w = mask.shape
    flood = cv2.copyMakeBorder(mask, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    seeds = np.zeros((h + 4, w + 4), np.uint8)
    cv2.floodFill(flood, seeds, (0, 0), 255)
    outside = flood[1:-1, 1:-1]
    return mask | (255 - outside)


def _largest_parts(mask: np.ndarray, share: float = 0.02) -> np.ndarray:
    """A mask with only its parts at least `share` of the largest one's area."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if count <= 1:
        return mask
    areas = stats[1:, cv2.CC_STAT_AREA]
    keep = np.zeros(count, bool)
    keep[1:] = areas >= areas.max() * share
    return (keep[labels] * 255).astype(np.uint8)


def subject_mask(rgb: np.ndarray) -> np.ndarray:
    """The subject of a picture on a plain backdrop as a `uint8` mask, 255 inside.

    Raises `PictureError` when the picture's edge is not one plain color, or
    nothing is left once the backdrop is taken away.
    """
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    edge = _edge_pixels(lab)
    backdrop = np.median(edge, axis=0)
    spread = float(np.median(np.linalg.norm(edge - backdrop, axis=1)))
    near_share = float((np.linalg.norm(edge - backdrop, axis=1) < max(10.0, spread * 3)).mean())
    if spread > PLAIN_SPREAD or near_share < 0.6:
        raise PictureError(
            "the picture's backdrop is not plain enough to cut out: give a PNG with a transparent background, "
            "or a photo of the subject in front of a plain wall or sheet"
        )
    dist = np.linalg.norm(lab - backdrop, axis=2)
    threshold = max(12.0, spread * 3.0 + 6.0)
    near = (dist < threshold).astype(np.uint8)
    count, labels = cv2.connectedComponents(near, connectivity=4)
    touching = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    background = np.isin(labels, touching[touching > 0]) & (near > 0)
    mask = (~background).astype(np.uint8) * 255
    size = max(mask.shape)
    k = max(3, size // 300) | 1
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    mask = _largest_parts(_fill_holes(mask))
    if mask.mean() < 255 * 0.003:
        raise PictureError("nothing was left once the backdrop was taken away; the subject may be the backdrop's own color")
    return mask


def feathered(mask: np.ndarray) -> np.ndarray:
    """A hard mask pulled in a pixel and softened, so no rim of the backdrop shows."""
    inner = cv2.erode(mask, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(inner, (0, 0), 0.9)


def cut(picture: str | Path | np.ndarray) -> np.ndarray:
    """A picture's subject as an RGBA piece cropped to it: its own alpha where it has one, else its plain backdrop taken away."""
    piece = load(picture) if not isinstance(picture, np.ndarray) else picture
    if piece.shape[2] == 3:
        piece = np.dstack([piece, np.full(piece.shape[:2], 255, np.uint8)])
    if not has_cutout(piece):
        piece = piece.copy()
        piece[..., 3] = feathered(subject_mask(np.ascontiguousarray(piece[..., :3])))
    ys, xs = np.nonzero(piece[..., 3] > 8)
    if len(xs) == 0:
        raise PictureError("the picture is fully transparent")
    return piece[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1].copy()


def fit(piece: np.ndarray, size: int | None) -> np.ndarray:
    """A piece scaled so its longer side is `size` px (unchanged for `None`), alpha-weighted so edges do not darken."""
    if not size:
        return piece
    h, w = piece.shape[:2]
    s = size / max(h, w)
    if abs(s - 1) < 1e-3:
        return piece
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    method = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    pre = core.premultiplied(piece).astype(np.float32)
    small = cv2.resize(pre, (nw, nh), interpolation=method)
    a = np.clip(small[..., 3:4], 0, 255)
    rgb = np.where(a > 0, small[..., :3] * 255 / np.maximum(a, 1e-3), 0)
    return np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)


def bled(piece: np.ndarray) -> np.ndarray:
    """A piece's colors carried out past its edge: every pixel under half alpha takes the color of the nearest one over it.

    The edge pixels of a cut-out are a blend of subject and backdrop; a
    filter or a color count that reads them would draw a rim of the backdrop
    round the subject.
    """
    outside = (piece[..., 3] <= 128).astype(np.uint8)
    if not outside.any() or outside.all():
        return piece[..., :3].copy()
    _, labels = cv2.distanceTransformWithLabels(outside, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    inside = outside.reshape(-1) == 0
    nearest = np.zeros(int(labels.max()) + 1, np.int64)
    nearest[labels.reshape(-1)[inside]] = np.flatnonzero(inside)
    return piece[..., :3].reshape(-1, 3)[nearest[labels.reshape(-1)]].reshape(piece.shape[:2] + (3,))


def posterized(piece: np.ndarray, colors: int = COLORS, seed: int = 0) -> np.ndarray:
    """A piece's colors reduced to `colors` flat ones by k-means in CIELAB, the regions smoothed into shapes paper could be cut in."""
    smooth = cv2.bilateralFilter(np.ascontiguousarray(bled(piece)), 9, 40, 9)
    lab = cv2.cvtColor(smooth, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    inside = piece[..., 3].reshape(-1) > 128
    sample = lab[inside]
    if len(sample) < colors:
        return piece.copy()
    pick = np.random.default_rng(seed).choice(len(sample), min(len(sample), 40000), replace=False)
    cv2.setRNGSeed(seed & 0x7FFFFFFF)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, _, centers = cv2.kmeans(sample[pick], colors, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    d = ((lab[:, None, :] - centers[None, :, :]) ** 2).sum(2)
    labels = d.argmin(1).astype(np.uint8).reshape(piece.shape[:2])
    labels = cv2.medianBlur(labels, 7 if max(piece.shape[:2]) > 600 else 5)
    flat = cv2.cvtColor(centers.astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0][labels]
    return np.dstack([flat, piece[..., 3]])


def _torn_backing(alpha: np.ndarray, edge: int, seed: int) -> np.ndarray:
    """A cream backing round a shape, its outline torn: ragged in short steps, with a lighter fiber rim."""
    solid = (alpha > 110).astype(np.uint8) * 255
    k = 2 * edge + 1
    grown = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    contours, _ = cv2.findContours(grown, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mask = np.zeros_like(grown)
    for i, contour in enumerate(contours):
        if cv2.contourArea(contour) < 20:
            continue
        outline = cv2.approxPolyDP(contour, 1.5, True).reshape(-1, 2).astype(np.float64)
        torn = core.rough_polygon(outline, (seed, "torn", i), amount=max(1.2, edge * 0.35), step=max(3.0, edge * 0.8))
        mask = np.maximum(mask, core.polygon_mask(torn, mask.shape[1], mask.shape[0]))
    tex = core.noise_field(mask.shape[1], mask.shape[0], (seed, "backing"), 7.0)
    base = np.array(BACKING, np.float32)[None, None, :] * (0.96 + 0.06 * tex[..., None])
    inner = cv2.erode(mask, np.ones((5, 5), np.uint8))
    fiber = ((mask.astype(np.float32) - inner) / 255.0)[..., None]
    base = base * (1 - 0.7 * fiber) + 255 * 0.7 * fiber
    return np.dstack([np.clip(base, 0, 255).astype(np.uint8), mask])


def paper_look(piece: np.ndarray, seed: int = 0) -> np.ndarray:
    """A piece made of flat colored paper on a torn cream backing, with a soft shadow."""
    size = max(piece.shape[:2])
    edge = max(4, size // 90)
    flat = posterized(piece, COLORS, seed)
    tex = core.noise_field(flat.shape[1], flat.shape[0], (seed, "paper"), 5.0)
    rgb = flat[..., :3].astype(np.float32) * (0.95 + 0.08 * tex[..., None])
    flat = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), flat[..., 3]])
    margin = edge * 2 + 6
    p = core.pad(flat, margin)
    out = core.over(_torn_backing(p[..., 3], edge, seed), p)
    return core.with_shadow(out, offset=(3.0, 5.0), blur=max(4.0, size / 140), strength=0.3)


def silhouette_look(piece: np.ndarray, seed: int = 0, color: core.Color = SILHOUETTE) -> np.ndarray:
    """A piece as one flat dark shape, its edge a little rough as if cut by hand."""
    size = max(piece.shape[:2])
    margin = 6
    p = core.pad(piece, margin)
    solid = (p[..., 3] > 120).astype(np.uint8) * 255
    contours, hierarchy = cv2.findContours(solid, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    mask = np.zeros_like(solid)
    amount = max(0.6, size / 900)
    for i, contour in enumerate(contours):
        if cv2.contourArea(contour) < 12:
            continue
        outline = cv2.approxPolyDP(contour, 1.0, True).reshape(-1, 2).astype(np.float64)
        shape = core.rough_polygon(outline, (seed, "silhouette", i), amount=amount, step=6.0)
        hole = hierarchy is not None and hierarchy[0][i][3] >= 0
        layer = core.polygon_mask(shape, mask.shape[1], mask.shape[0])
        mask = np.minimum(mask, 255 - layer) if hole else np.maximum(mask, layer)
    return core.rgba(mask, color)


def halftone_look(piece: np.ndarray, seed: int = 0) -> np.ndarray:
    """A piece as newsprint dots cut out in a white scissor edge, with a soft shadow."""
    size = max(piece.shape[:2])
    cell = float(np.clip(size / 150, 4.0, 9.0))
    dots = core.halftone_piece(piece, cell=cell, amount=0.65, contrast=1.25)
    return core.cutout(dots, edge=max(5, size // 80), seed=seed)


def picture_piece(picture: str | Path | np.ndarray, look: str = "halftone", size: int | None = None) -> np.ndarray:
    """A picture made a piece in one of `LOOKS`, its longer side `size` px before the look's edge and shadow."""
    if look not in LOOKS:
        raise PictureError(f"no look {look!r}; the looks are {', '.join(LOOKS)}")
    try:
        data = Path(picture).read_bytes() if not isinstance(picture, np.ndarray) else picture.tobytes()
    except OSError as e:
        raise PictureError(f"cannot read {picture}: {e.strerror}") from None
    seed = int.from_bytes(hashlib.sha1(data).digest()[:4], "big")
    piece = fit(cut(picture), size)
    if look == "halftone":
        return halftone_look(piece, seed)
    if look == "paper":
        return paper_look(piece, seed)
    return silhouette_look(piece, seed)


def make_piece(picture: str | Path, look: str, out: str | Path, size: int | None = None) -> Path:
    """Write a picture as a piece in one of `LOOKS` to a PNG, and return its path."""
    confined(out)
    piece = picture_piece(confined(picture), look, size)
    return written(out, lambda temp: Image.fromarray(piece, "RGBA").save(temp))

