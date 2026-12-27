# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The soundfont's recorded surf, for where a maker's sea is filtered noise and no park recording can be fetched."""

from __future__ import annotations

from types import ModuleType

import numpy as np


def surf(band: ModuleType, seconds: float, seed: int = 110) -> np.ndarray:
    """`seconds` of the soundfont's shore, waves overlapping every 4.3 s, at an RMS of 1."""
    band.INSTRUMENTS["seashore"] = 122
    shore = band.Band(bpm=60, seed=seed, loose=0.0)
    shore.play("seashore", [(at, 4.6, "C4", 0.5) for at in np.arange(0.0, seconds - 0.5, 4.3)])
    sound = shore.render(seconds)[: round(seconds * band.RATE)]
    sound = np.pad(sound, ((0, round(seconds * band.RATE) - len(sound)), (0, 0)))
    return sound / np.sqrt(np.mean(sound ** 2))
