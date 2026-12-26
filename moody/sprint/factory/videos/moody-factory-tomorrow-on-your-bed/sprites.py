# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw everything in the film that a pencil or a pen wrote, as one file of grayscale sprites for `bed.cpp`.

The file holds, for each sprite, its width and height as 32-bit integers and then its coverage, one byte a pixel.
The order of the calls at the end is the order of the `Sprite` names in `bed.cpp`.
"""

from __future__ import annotations

import math
import random
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BIG = 2
"""How many times larger a sprite is drawn before it is reduced."""


def font(name: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    """An installed font, at `weight` where it is variable."""
    face = ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout, size)
    if weight:
        face.set_variation_by_axes([weight])
    return face


class Pad:
    """A sheet that is drawn on with a wobbling pencil, in units of its final pixels."""

    def __init__(self, wide: int, high: int) -> None:
        self.size = (wide, high)
        self.image = Image.new("L", (wide * BIG, high * BIG), 0)
        self.draw = ImageDraw.Draw(self.image)
        self.dice = random.Random(wide * 7 + high)

    def line(self, points: list[tuple[float, float]], width: float = 11, tone: int = 255, closed: bool = False) -> None:
        """A stroke through `points`, smoothed and drawn as overlapping dots."""
        if closed:
            points = [*points, points[0]]
        phase = self.dice.uniform(0, 6)
        for (ax, ay), (bx, by) in zip(points, points[1:], strict=False):
            steps = max(2, int(math.hypot(bx - ax, by - ay) / 1.5))
            for step in range(steps + 1):
                k = step / steps
                x, y = ax + (bx - ax) * k, ay + (by - ay) * k
                x += 1.3 * math.sin(y * 0.05 + phase)
                y += 1.3 * math.sin(x * 0.06 + phase * 2)
                r = width / 2 * (0.85 + 0.2 * math.sin((x + y) * 0.04 + phase))
                self.draw.ellipse(((x - r) * BIG, (y - r) * BIG, (x + r) * BIG, (y + r) * BIG), fill=tone)

    def arc(self, x: float, y: float, rx: float, ry: float, start: float, end: float, width: float = 11, tone: int = 255) -> None:
        """Part of an ellipse, in degrees clockwise from the right."""
        self.line([(x + rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in np.linspace(start, end, 40)], width, tone)

    def fill(self, points: list[tuple[float, float]], tone: int) -> None:
        """A flat area."""
        self.draw.polygon([(x * BIG, y * BIG) for x, y in points], fill=tone)

    def text(self, words: str, face: str, size: int, y: float, weight: int | None = None, x: float | None = None) -> None:
        """Words, centered unless `x` is given."""
        letters = font(face, size * BIG, weight)
        left = (self.size[0] * BIG - self.draw.textlength(words, font=letters)) / 2 if x is None else x * BIG
        self.draw.text((left, y * BIG), words, font=letters, fill=255)

    def done(self, grain: float = 0.35) -> bytes:
        """The sprite with the tooth of the paper in it, ready for the file."""
        noise = np.random.default_rng(self.size[0]).random((self.size[1], self.size[0]))
        rough = np.asarray(Image.fromarray((noise * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.1)), float) / 255
        rough = np.clip((rough - 0.5) * 4 + 0.5, 0, 1)
        data = np.asarray(self.image.resize(self.size, Image.Resampling.LANCZOS), float) * (1 - grain * rough)
        return struct.pack("<ii", *self.size) + data.clip(0, 255).astype("uint8").tobytes()


def eyes(pad: Pad, x: float, y: float, gap: float, asleep: bool) -> None:
    """Two dots, or two closed lids with lashes."""
    for side in (-1, 1):
        cx = x + side * gap
        if asleep:
            pad.arc(cx, y - 6, 21, 15, 15, 165, 8)
        else:
            pad.arc(cx, y, 9, 11, 0, 360, 13)


def tooth(asleep: bool) -> bytes:
    """The dentist's tooth with its mirror."""
    pad = Pad(400, 400)
    shape = [(200, 78), (150, 52), (98, 62), (72, 112), (76, 180), (98, 240), (112, 320), (132, 362), (160, 340), (176, 280), (200, 262),
             (224, 280), (240, 340), (268, 362), (288, 320), (302, 240), (324, 180), (328, 112), (302, 62), (250, 52)]
    smooth = []
    for i in range(len(shape)):
        p, a, b, n = (shape[(i + k) % len(shape)] for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, 9)[:-1]:
            smooth.append(tuple(0.5 * (2 * a[k] + (b[k] - p[k]) * t + (2 * p[k] - 5 * a[k] + 4 * b[k] - n[k]) * t * t + (3 * a[k] - p[k] - 3 * b[k] + n[k]) * t**3) for k in (0, 1)))
    pad.line(smooth, 10, closed=True)
    pad.arc(200, 52, 30, 30, 0, 360, 9)
    pad.arc(200, 52, 13, 13, 200, 320, 6)
    eyes(pad, 200, 148, 48, asleep)
    if asleep:
        pad.arc(200, 184, 22, 14, 20, 160, 8)
    else:
        pad.arc(200, 172, 62, 48, 10, 170, 9)
        pad.line([(140, 182), (260, 182)], 8)
    return pad.done()


def bill(asleep: bool) -> bytes:
    """The rent, on thin legs."""
    pad = Pad(400, 400)
    pad.line([(110, 30), (290, 30), (282, 100), (294, 170), (282, 240), (290, 300), (110, 300), (118, 240), (106, 170), (118, 100)], 10, closed=True)
    pad.line([(150, 300), (146, 362), (118, 368)], 9)
    pad.line([(250, 300), (254, 362), (282, 368)], 9)
    pad.text("RENT", "Caveat Brush", 62, 34)
    eyes(pad, 200, 140, 42, asleep)
    if asleep:
        pad.arc(200, 172, 20, 13, 20, 160, 8)
    else:
        pad.line([(136, 112), (176, 124)], 8)
        pad.line([(264, 112), (224, 124)], 8)
        pad.line([(172, 188), (228, 184)], 9)
    for y in (222, 250):
        pad.line([(140, y), (260, y)], 6, 190)
    return pad.done()


def cake(asleep: bool) -> bytes:
    """The promised cake with its candles; the flame is painted by the renderer."""
    pad = Pad(400, 400)
    pad.line([(74, 214), (100, 358), (300, 358), (326, 214)], 10)
    pad.line([(60, 212), (340, 212)], 10)
    pad.arc(200, 212, 126, 62, 180, 360, 10)
    for x, low in ((112, 262), (262, 250), (300, 278)):
        pad.arc(x, low, 12, 16, 0, 180, 8)
        pad.line([(x - 12, 214), (x - 12, low)], 8)
        pad.line([(x + 12, 214), (x + 12, low)], 8)
    for x, tilt in ((138, -10), (200, 0), (262, 10)):
        top = 92 if x != 200 else 74
        pad.line([(x - 9, 166), (x - 9 + tilt, top), (x + 9 + tilt, top), (x + 9, 166)], 8)
        pad.line([(x + tilt, top), (x + tilt + 2, top - 18)], 6)
    eyes(pad, 194, 292, 40, asleep)
    pad.arc(194, 316, 18, 12, 20, 160, 8)
    return pad.done()


def plain(words: str, face: str, size: int, wide: int, high: int, weight: int | None = None, x: float | None = None) -> bytes:
    """One line of writing."""
    pad = Pad(wide, high)
    pad.text(words, face, size, high * 0.5 - size * 0.62, weight, x)
    return pad.done(0.25)


def chart(heading: str, ticked: bool) -> bytes:
    """A sheet on a clipboard: a heading and a list, its boxes empty or ticked."""
    pad = Pad(480, 600)
    pad.text(heading, "Archivo Black", 66 if ticked else 58, 60)
    for row in range(5):
        y = 220 + row * 74
        pad.line([(52, y - 20), (92, y - 20), (92, y + 20), (52, y + 20)], 7, closed=True)
        if ticked:
            pad.line([(56, y - 6), (72, y + 14), (110, y - 38)], 12)
        x, end = 126, 126 + (250, 300, 200, 280, 230)[row]
        pad.line([(k, y + 9 * math.sin(k * 0.19 + row) * (0.6 + 0.4 * math.sin(k * 0.05 + row))) for k in range(x, end, 5)], 7)
    return pad.done(0.1)


def main() -> None:
    """Write every sprite to the file named on the command line."""
    sheets = [plain("dentist, 9:40", "Caveat", 150, 760, 200, 700, 6), plain("the rent", "Caveat", 150, 480, 200, 700, 6),
              plain("bake the cake", "Caveat", 150, 760, 200, 700, 6), tooth(False), tooth(True), bill(False), bill(True), cake(False), cake(True),
              chart("TOMORROW", False), chart("DONE", True), plain("RENT", "Archivo Black", 120, 420, 170)]
    Path(sys.argv[1]).write_bytes(struct.pack("<i", len(sheets)) + b"".join(sheets))


if __name__ == "__main__":
    main()
