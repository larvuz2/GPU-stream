# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A control track drawn as one picture for the agent to look at: everything over the same time, left to right.

From the top: the sections, the level with its peaks, the spectrum, the six
bands, the slow shape channels, and the hits of each kind, the taller the
stronger. Every row runs from 0 to 1, marked in the margin with a faint line at
0.5, so a mapping's `low` and `high` are read off it. Bars are the faint lines through all of it and cues the dark ones,
with their names at the top. It is drawn with Pillow in the Cut Room's type
where that is installed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from moody_sound.control import BANDS, EVENTS, Control
from moody_sound.story import bars_of, clock, sections, tempo_line

WIDTH, LEFT, RIGHT, TOP = 1600, 120, 24, 84
SURFACE, INK, SOFT, GRID = (255, 255, 255), (25, 25, 25), (102, 102, 102), (232, 232, 232)
SERIES, PALE = (37, 125, 224), (178, 208, 245)
"""The one hue the channels are drawn in, and its pale step."""
FONTS = ("/usr/share/fonts/opentype/inter/Inter-Medium.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """The sheet's type at a size."""
    for path in FONTS:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def columns(row: np.ndarray, width: int, how: str = "max") -> np.ndarray:
    """A row of frames as one value a pixel: the largest of its frames, or their mean."""
    cuts = np.linspace(0, len(row), width + 1)
    return np.array([getattr(row[int(low) : max(int(low) + 1, int(high))], how)() for low, high in zip(cuts, cuts[1:], strict=False)])


class Sheet:
    """The picture being drawn, top to bottom."""

    def __init__(self, control: Control, height: int) -> None:
        """A blank sheet with its title."""
        self.control, self.width = control, WIDTH - LEFT - RIGHT
        self.image = Image.new("RGB", (WIDTH, height), SURFACE)
        self.pen = ImageDraw.Draw(self.image)
        self.y = TOP
        self.pen.text((LEFT, 14), control.title or "untitled", INK, font(22))
        self.pen.text((LEFT, 44), tempo_line(control), SOFT, font(14))

    def x(self, second: float) -> float:
        """Where a second is, left to right."""
        return LEFT + second / max(self.control.seconds, 1e-6) * self.width

    def label(self, text: str, height: int) -> None:
        """A row's name in the margin."""
        self.pen.text((LEFT - 12, self.y + height / 2), text, SOFT, font(13), anchor="rm")

    def scale(self, name: str, height: int) -> None:
        """A row's name and what its height counts: 0 at the bottom, 0.5, and 1 at the top."""
        middle, bottom = self.y + height / 2, self.y + height
        self.pen.line([(LEFT, middle), (LEFT + self.width, middle)], GRID)
        self.pen.line([(LEFT, bottom), (LEFT + self.width, bottom)], GRID)
        for at, text, anchor in ((self.y - 1, "1", "rt"), (middle, "0.5", "rm"), (bottom + 1, "0", "rb")):
            self.pen.text((LEFT - 8, at), text, SOFT, font(10), anchor=anchor)
        for at in (self.y, middle, bottom):
            self.pen.line([(LEFT - 5, at), (LEFT - 1, at)], SOFT)
        self.pen.text((LEFT - 34, middle), name, SOFT, font(13), anchor="rm")

    def area(self, name: str, row: np.ndarray, height: int, over: np.ndarray | None = None) -> None:
        """A channel from 0 at the bottom of its row to 1 at the top, its peaks in the pale step behind it."""
        bottom = self.y + height
        for values, color in ((over, PALE), (row, SERIES)):
            if values is None:
                continue
            tall = columns(values, self.width) * height
            points = [(LEFT + index, bottom - value) for index, value in enumerate(tall)]
            self.pen.polygon([(LEFT, bottom), *points, (LEFT + self.width - 1, bottom)], fill=color)
        self.scale(name, height)
        self.y += height + 8

    def heat(self, levels: np.ndarray, height: int) -> None:
        """The spectrum, low at the bottom, white where it is silent and dark blue where it is full."""
        cuts = np.linspace(0, len(levels), self.width + 1)
        rows = np.stack([levels[int(low) : max(int(low) + 1, int(high))].max(axis=0) for low, high in zip(cuts, cuts[1:], strict=False)], axis=1)
        steps = np.array([SURFACE, PALE, SERIES, (13, 48, 92)], float)
        at = np.clip(rows[::-1], 0, 1) * (len(steps) - 1)
        color = np.stack([np.interp(at, np.arange(len(steps)), steps[:, channel]) for channel in range(3)], axis=-1)
        made = Image.fromarray(color.astype(np.uint8)).resize((self.width, height), Image.Resampling.NEAREST)
        self.image.paste(made, (LEFT, self.y))
        self.pen.text((LEFT - 12, self.y), "16 kHz", SOFT, font(12), anchor="ra")
        self.label("spectrum", height)
        self.pen.text((LEFT - 12, self.y + height), "40 Hz", SOFT, font(12), anchor="rs")
        self.y += height + 8

    def ticks(self, name: str, hits: list[tuple[float, float]], height: int) -> None:
        """One kind of hit, a stroke each."""
        bottom = self.y + height
        for at, strength in hits:
            x = self.x(at)
            self.pen.line([(x, bottom), (x, bottom - max(2, strength * height))], SERIES, 2)
        self.scale(name, height)
        self.y += height + 8


def draw(control: Control, path: str | Path) -> None:
    """Draws the sheet and writes it."""
    shape = ("bright", "noise", "width", "flux")
    height = TOP + 30 + 118 + (168 if control.spectrum else 0) + 46 * len(BANDS) + 38 * len(shape) + 42 * len(EVENTS) + 46
    sheet = Sheet(control, height)
    top, channels = sheet.y, control.mix.channels
    bars = bars_of(control)
    if len(bars) and len(bars) <= sheet.width / 6:
        for at in bars:
            sheet.pen.line([(sheet.x(at), top + 24), (sheet.x(at), height - 40)], GRID)
    for index, part in enumerate(sections(control)):
        x, end = sheet.x(part.start), sheet.x(part.end)
        sheet.pen.rectangle([x, sheet.y, end - 2, sheet.y + 20], (241, 241, 241))
        if end - x > 60:
            sheet.pen.text((x + 6, sheet.y + 10), f"{index + 1}  {clock(part.start)}", SOFT, font(12), anchor="lm")
    sheet.label("sections", 20)
    sheet.y += 30
    nothing = np.zeros(max(control.frames, 1))
    sheet.area("level, peak", channels.get("level", nothing), 110, channels.get("peak"))
    if control.spectrum:
        sheet.heat(control.spectrum.levels, 160)
    for name, tall in [*((name, 38) for name in BANDS), *((name, 30) for name in shape)]:
        sheet.area(name, channels.get(name, nothing), tall)
    for name in EVENTS:
        sheet.ticks(name, control.mix.events.get(name, []), 34)
    step = next((step for step in (0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300) if control.seconds / step <= 14), 600)
    for index in range(int(control.seconds / step + 1e-9) + 1):
        x = sheet.x(index * step)
        sheet.pen.line([(x, sheet.y), (x, sheet.y + 5)], SOFT)
        sheet.pen.text((x, sheet.y + 8), clock(index * step), SOFT, font(12), anchor="ma")
    edge = -1.0
    for at, name in control.cues:
        x = sheet.x(at)
        sheet.pen.line([(x, top - 12), (x, sheet.y)], INK, 1)
        if x > edge:
            sheet.pen.text((x + 4, top - 18), name, INK, font(13))
            edge = x + 10 + sheet.pen.textlength(name, font(13))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.image.save(path)
