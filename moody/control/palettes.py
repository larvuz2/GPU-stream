# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The colors and the light of a picture as numbers, so two pictures can be told alike by measure and not by a model's word.

Three things read a picture this way: the look library, whose frames are
searched by the colors they hold (`looks.py`); the check that a scene's new
frame keeps the light its look was fixed on (the same module); and `cutroom
study`, which turns the films a person points at into a style written in
numbers. The last runs on the workspace, whose image carries this file beside
its scripts as it carries `guide_plan.py`, so the three agree on what a
palette is. It is plain Python for the same reason: the control plane has
neither NumPy nor an image library, and ffmpeg is on both.

**The picture** comes as raw RGB, already small: `SAMPLE_FILTER` is the ffmpeg
filter that averages it down to `SAMPLE` pixels on its long side, which is
plenty for color and light and keeps a reading to a few hundredths of a
second.

**The palette** is found by k-means in CIELAB, where a distance is close to
what an eye calls one. The pixels are first gathered into bins of nearly the
same color, so the clustering runs over hundreds of points and not thousands.
The starting colors are spread out (`_starts`): each is the bin farthest from
those chosen, weighed by the square root of how much of the picture it covers,
which is what lets a red coat of three percent keep a swatch of its own where
plain k-means would dissolve it in the gray around it. Swatches an eye would
call one color are merged (`SAME`), so a flat picture has one and not five.

**The light** is what a cinematographer would meter: how bright the frame is
(`key`), how many stops lie between its shadows and its lights (`contrast`),
how much of it is in deep shadow or near white, how warm it is, and whether
its lights are warmer than its shadows (`split`), which is what "teal and
orange" measures as.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

# The long side a picture is averaged down to before it is read, and the ffmpeg filter that does it
SAMPLE = 96
SAMPLE_FILTER = f"scale={SAMPLE}:{SAMPLE}:force_original_aspect_ratio=decrease:flags=area,format=rgb24"
# How many colors a palette has at most
SWATCHES = 5
# Two colors closer than this in CIELAB are one swatch
SAME = 9.0
# How many times the clustering settles its colors at most
ROUNDS = 16
# A swatch of this share or more holds its color wholly; a smaller one counts as farther from it (`holds`)
HELD_SHARE = 0.15
HELD_PENALTY = 25.0
# Lightness (CIELAB's L, 0 to 100) under which a pixel is in deep shadow and over which it is near white
SHADOW, HIGHLIGHT = 20.0, 85.0
# The lens flare of the eye and of a screen, so black against black is not an endless ratio
FLARE = 0.004
HEX = re.compile(r"#?([0-9a-fA-F]{6})")

Lab = tuple[float, float, float]


@dataclass(frozen=True)
class Swatch:
    """One color of a palette and how much of the picture it covers, from 0 to 1."""

    hex: str
    share: float

    @property
    def lab(self) -> Lab:
        """The color in CIELAB."""
        return lab_of(self.hex)


@dataclass(frozen=True)
class Reading:
    """A picture's palette, the widest swatch first, and its light."""

    palette: tuple[Swatch, ...]
    # Mean lightness, 0 (black) to 100 (white)
    key: float
    # Stops of light between the tenth and the ninetieth percentile of its pixels
    contrast: float
    # Shares of the picture in deep shadow and near white
    shadows: float
    highlights: float
    # Mean of CIELAB's b: above zero is warm, below is cool
    warmth: float
    # How much warmer the brighter half is than the darker half
    split: float
    # Mean colorfulness, 0 for a gray picture
    chroma: float

    def as_data(self) -> dict[str, Any]:
        """The reading as JSON."""
        return {
            "palette": [{"hex": swatch.hex, "share": swatch.share} for swatch in self.palette],
            "key": self.key, "contrast": self.contrast, "shadows": self.shadows, "highlights": self.highlights,
            "warmth": self.warmth, "split": self.split, "chroma": self.chroma,
        }

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> Reading:
        """A reading as `as_data` wrote it."""
        numbers = {name: float(data[name]) for name in ("key", "contrast", "shadows", "highlights", "warmth", "split", "chroma")}
        return cls(tuple(Swatch(str(item["hex"]), float(item["share"])) for item in data["palette"]), **numbers)


def rgb_of(color: str) -> tuple[int, int, int]:
    """A color written `#rrggbb`, as its three channels.

    Raises:
        ValueError: The text is not a color written so.
    """
    match = HEX.fullmatch(color.strip())
    if match is None:
        raise ValueError(f"{color!r} is not a color written like #1a2b3c.")
    value = int(match.group(1), 16)
    return value >> 16, value >> 8 & 255, value & 255


def _linear(channel: float) -> float:
    """A channel of 0 to 255 as the light it stands for, 0 to 1."""
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _cube(value: float) -> float:
    """CIELAB's own cube root, straight near black."""
    return value ** (1 / 3) if value > 216 / 24389 else (24389 / 27 * value + 16) / 116


def _light_and_lab(red: float, green: float, blue: float) -> tuple[float, Lab]:
    """A color's luminance, 0 to 1, and its place in CIELAB under daylight (D65)."""
    r, g, b = _linear(red), _linear(green), _linear(blue)
    luminance = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    x = _cube((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047)
    y = _cube(luminance)
    z = _cube((0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883)
    return luminance, (116 * y - 16, 500 * (x - y), 200 * (y - z))


def lab_of(color: str) -> Lab:
    """A color written `#rrggbb` in CIELAB.

    Raises:
        ValueError: as `rgb_of` does.
    """
    return _light_and_lab(*rgb_of(color))[1]


def distance(one: Lab, other: Lab) -> float:
    """How far two colors are apart (CIE76): about 2 is the least an eye sees, 10 is plain, 50 is another color."""
    return math.dist(one, other)


def apart(one: Sequence[Swatch], other: Sequence[Swatch]) -> float:
    """How far two palettes are apart, in the units of `distance`, zero for the same one.

    It is the work of turning one palette into the other: each color's share
    is carried to the nearest color with room for it, the shortest ways first,
    and each part carried counts by how far it went. So the same colors in
    other proportions are apart, a night with one lit window from a day with
    one dark door, where measuring each color to its nearest would call them
    alike.
    """
    if not one or not other:
        return math.inf
    left, room = ([swatch.share / (sum(each.share for each in side) or 1.0) for swatch in side] for side in (one, other))
    ways = sorted((distance(a.lab, b.lab), i, j) for i, a in enumerate(one) for j, b in enumerate(other))
    work = 0.0
    for far, i, j in ways:
        carried = min(left[i], room[j])
        work += carried * far
        left[i] -= carried
        room[j] -= carried
    return work


def holds(palette: Iterable[Swatch], color: str) -> float:
    """How far a palette is from holding one color: its nearest swatch, counted as farther where it covers little.

    Raises:
        ValueError: as `rgb_of` does.
    """
    wanted = lab_of(color)
    return min(
        (distance(swatch.lab, wanted) + HELD_PENALTY * (1 - min(1.0, swatch.share / HELD_SHARE)) for swatch in palette),
        default=math.inf,
    )


@dataclass
class _Bin:
    """Pixels of nearly one color: how many, the sum of each channel, and the bin's color in CIELAB."""

    count: int
    red: int
    green: int
    blue: int
    luminance: float = 0.0
    lab: Lab = (0.0, 0.0, 0.0)


def _gathered(pixels: bytes) -> list[_Bin]:
    """The pixels gathered by the top five bits of each channel, each bin with the mean of what fell in it."""
    bins: dict[int, _Bin] = {}
    for red, green, blue in zip(pixels[0::3], pixels[1::3], pixels[2::3]):
        found = bins.get(place := (red >> 3) << 10 | (green >> 3) << 5 | blue >> 3)
        if found is None:
            bins[place] = _Bin(1, red, green, blue)
        else:
            found.count += 1
            found.red += red
            found.green += green
            found.blue += blue
    for item in bins.values():
        item.luminance, item.lab = _light_and_lab(item.red / item.count, item.green / item.count, item.blue / item.count)
    return sorted(bins.values(), key=lambda item: (-item.count, item.lab))


def _starts(bins: list[_Bin], colors: int) -> list[Lab]:
    """Spread-out starting colors: the widest bin, then each time the one farthest from those chosen for its share."""
    chosen = [bins[0].lab]
    near = [distance(item.lab, chosen[0]) for item in bins]
    while len(chosen) < min(colors, len(bins)):
        best = max(range(len(bins)), key=lambda index: math.sqrt(bins[index].count) * near[index] ** 2)
        if near[best] == 0:
            break
        chosen.append(bins[best].lab)
        near = [min(far, distance(item.lab, chosen[-1])) for item, far in zip(bins, near)]
    return chosen


def _clustered(bins: list[_Bin], colors: int) -> list[list[_Bin]]:
    """The bins by the color each is nearest to, once the colors have settled, no group empty."""
    centers = _starts(bins, colors)
    groups: list[list[_Bin]] = []
    for _ in range(ROUNDS):
        groups = [[] for _ in centers]
        for item in bins:
            groups[min(range(len(centers)), key=lambda index: distance(item.lab, centers[index]))].append(item)
        groups = [group for group in groups if group]
        settled = []
        for group in groups:
            total = sum(item.count for item in group)
            settled.append(tuple(sum(item.lab[axis] * item.count for item in group) / total for axis in range(3)))
        if settled == centers:
            break
        centers = [(one, two, three) for one, two, three in settled]
    return groups


def _swatches(groups: list[list[_Bin]], pixels: int) -> tuple[Swatch, ...]:
    """The groups as swatches, the widest first, those an eye would call one color merged."""

    def swatch(group: list[_Bin]) -> Swatch:
        count = sum(item.count for item in group)
        channels = (sum(getattr(item, name) for item in group) / count for name in ("red", "green", "blue"))
        return Swatch("#" + "".join(f"{round(channel):02x}" for channel in channels), round(count / pixels, 3))

    kept = sorted(groups, key=lambda group: -sum(item.count for item in group))
    index = 0
    while index < len(kept):
        here = swatch(kept[index]).lab
        twin = next((place for place in range(index + 1, len(kept)) if distance(here, swatch(kept[place]).lab) < SAME), None)
        if twin is None:
            index += 1
        else:
            kept[index] = kept[index] + kept.pop(twin)
            index = 0
    return tuple(sorted((swatch(group) for group in kept), key=lambda one: -one.share))


def measure(pixels: bytes, colors: int = SWATCHES) -> Reading:
    """The palette and the light of a picture given as raw RGB, three bytes a pixel (`SAMPLE_FILTER`).

    Raises:
        ValueError: There are no whole pixels to read.
    """
    if not pixels or len(pixels) % 3:
        raise ValueError("A picture is read from raw RGB, three bytes for each pixel.")
    count = len(pixels) // 3
    bins = _gathered(pixels)
    rising = sorted(bins, key=lambda item: item.luminance)

    def at(share: float) -> float:
        """The luminance under which `share` of the pixels lie."""
        passed = 0
        for item in rising:
            passed += item.count
            if passed >= share * count:
                return item.luminance
        return rising[-1].luminance

    def warm(low: float, high: float) -> float:
        """The mean of b over the pixels between two shares of the picture, from its darkest."""
        passed, total, weight = 0, 0.0, 0.0
        for item in rising:
            inside = max(0.0, min(passed + item.count, high * count) - max(passed, low * count))
            total += item.lab[2] * inside
            weight += inside
            passed += item.count
        return total / weight if weight else 0.0

    def share(test: Any) -> float:
        return round(sum(item.count for item in bins if test(item.lab[0])) / count, 3)

    return Reading(
        palette=_swatches(_clustered(bins, colors), count),
        key=round(sum(item.lab[0] * item.count for item in bins) / count, 1),
        contrast=round(math.log2((at(0.9) + FLARE) / (at(0.1) + FLARE)), 1),
        shadows=share(lambda light: light < SHADOW),
        highlights=share(lambda light: light > HIGHLIGHT),
        warmth=round(warm(0.0, 1.0), 1),
        split=round(warm(0.5, 1.0) - warm(0.0, 0.5), 1),
        chroma=round(sum(math.hypot(item.lab[1], item.lab[2]) * item.count for item in bins) / count, 1),
    )


def _word(value: float, steps: Sequence[tuple[float, str]], last: str) -> str:
    """The word of the first step a value is under, or the last."""
    return next((word for limit, word in steps if value < limit), last)


def said(reading: Reading) -> str:
    """A reading in a cinematographer's words, each with the number it stands on, for a style sheet or an agent to read."""
    tone = _word(reading.warmth, ((-6, "cool"), (6, "neutral")), "warm")
    parts = [
        f"{_word(reading.key, ((28, 'low key'), (62, 'mid key')), 'high key')} (lightness {reading.key:g} of 100)",
        f"{_word(reading.contrast, ((2.5, 'soft'), (5, 'moderate')), 'hard')} contrast, {reading.contrast:g} stops from shadow to light",
        f"{reading.shadows:.0%} in deep shadow, {reading.highlights:.0%} near white",
        f"{tone} overall",
    ]
    if abs(reading.split) >= 8:
        parts.append("warm lights over cooler shadows" if reading.split > 0 else "cool lights over warmer shadows")
    parts.append(_word(reading.chroma, ((5, "almost no color"), (16, "muted color"), (34, "natural color")), "saturated color"))
    return "; ".join(parts)
