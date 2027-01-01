# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Waveforms and spectra drawn to be looked at, several sounds on one picture.

Each sound is its two sides as one waveform over its spectrogram, from 30 Hz
to 18 kHz on a scale of octaves and over 75 dB, with a line where it lands and
its measures above it. What to look for: an empty middle, a line that never
moves, a top that is a flat haze, a comb of bright lines in a tail, and an end
that stops.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

from moody_sound.cinema.quality import RATE, spectra
from moody_sound.sheet import font

GROUND, INK, SOFT, LINE = (8, 8, 8), (242, 240, 232), (150, 148, 142), (214, 250, 114)
RAMP = np.array([(8, 8, 8), (38, 34, 66), (98, 84, 156), (198, 192, 245), (242, 240, 232), (214, 250, 114)], dtype=np.float32)
"""The colors of a spectrogram from nothing to its loudest."""
WIDE, WAVE, TALL, GAP, HEAD = 620, 60, 190, 20, 44
LOW, HIGH, RANGE = 30.0, 18000.0, 75.0
MARKS = (60, 150, 500, 2000, 6000)


@dataclass(frozen=True)
class Shown:
    """One sound on a sheet."""

    title: str
    sound: np.ndarray
    lands: float | None = None
    said: str = ""
    faults: Sequence[str] = field(default_factory=tuple)


def spectrogram(sound: np.ndarray, width: int = WIDE, height: int = TALL) -> np.ndarray:
    """A sound's spectrogram as a picture's bytes, low notes at the bottom."""
    hop = max(64, sound.shape[1] // (width * 2))
    power, f = spectra(sound, 4096, hop)
    rows = np.geomspace(HIGH, LOW, height + 1)
    lows, highs = rows[1:], rows[:-1]
    made = np.empty((height, len(power)), np.float32)
    running = np.concatenate([np.zeros((len(power), 1)), np.cumsum(power, axis=1)], axis=1)
    step = f[1]
    for row, (low, high) in enumerate(zip(lows, highs, strict=True)):
        first, last = low / step, high / step
        at = [np.interp(place, np.arange(running.shape[1]), np.arange(running.shape[1])) for place in (first, last)]
        below = [running[:, int(place)] * (1 - place % 1) + running[:, min(int(place) + 1, running.shape[1] - 1)] * (place % 1) for place in at]
        made[row] = (below[1] - below[0]) / max(last - first, 1e-9) * (high + low) / 2
    shown = 10 * np.log10(made + 1e-12)
    shown = np.clip(1 + (shown - shown.max()) / RANGE, 0, 1)
    columns = np.linspace(0, shown.shape[1] - 1, width).astype(int)
    place = shown[:, columns] * (len(RAMP) - 1)
    under = np.minimum(place.astype(int), len(RAMP) - 2)
    part = (place - under)[..., None]
    return (RAMP[under] * (1 - part) + RAMP[under + 1] * part).astype(np.uint8)


def draw(rows: Sequence[Shown], across: int = 2) -> Image.Image:
    """The sheet of some sounds, `across` of them side by side."""
    across = min(across, len(rows))
    tall = HEAD + WAVE + TALL + GAP
    down = -(-len(rows) // across)
    image = Image.new("RGB", (GAP + across * (WIDE + GAP), GAP + down * tall), GROUND)
    pen = ImageDraw.Draw(image)
    for number, shown in enumerate(rows):
        x, y = GAP + number % across * (WIDE + GAP), GAP + number // across * tall
        pen.text((x, y), shown.title, INK, font(16))
        pen.text((x, y + 21), shown.said, SOFT, font(11))
        if shown.faults:
            pen.text((x + WIDE, y), f"{len(shown.faults)} faults", (255, 120, 90), font(13), anchor="ra")
        y += HEAD
        cuts = np.linspace(0, shown.sound.shape[1], WIDE + 1).astype(int)
        for column in range(WIDE):
            piece = shown.sound[:, cuts[column] : max(cuts[column] + 1, cuts[column + 1])]
            pen.line([(x + column, y + WAVE / 2 - float(piece.max()) * WAVE / 2), (x + column, y + WAVE / 2 - float(piece.min()) * WAVE / 2)], (198, 192, 245))
        image.paste(Image.fromarray(spectrogram(shown.sound)), (x, y + WAVE))
        for mark in MARKS:
            level = y + WAVE + TALL * (1 - np.log(mark / LOW) / np.log(HIGH / LOW))
            pen.line([(x, level), (x + 5, level)], SOFT)
            pen.text((x + 7, level - 6), f"{mark / 1000:g}k" if mark >= 1000 else str(mark), SOFT, font(10))
        if shown.lands is not None:
            place = x + shown.lands * RATE / shown.sound.shape[1] * WIDE
            pen.line([(place, y), (place, y + WAVE + TALL)], LINE)
        pen.text((x + WIDE, y + WAVE + TALL + 2), f"{shown.sound.shape[1] / RATE:.1f} s", SOFT, font(10), anchor="ra")
    return image
