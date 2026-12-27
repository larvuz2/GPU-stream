# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Recorded drums as single strikes, to stand where a maker's score took an electronic sample.

A strike comes back as `band.hit` gives an object, peaking at 0 dBFS with no silence before it, so that the gain and
the second a maker wrote for the sample it replaces still hold. `band` is whichever copy of the factory's `band.py`
the maker's score imports, passed in by the caller.
"""

from __future__ import annotations

from types import ModuleType

import numpy as np


def strike(band: ModuleType, drum: str, pitch: float = 1.0, seconds: float = 0.4) -> np.ndarray:
    """One hit of a drum of the soundfont's kit, `pitch` times as fast and `seconds` long."""
    kit = band.Band(bpm=60, seed=7, room=0.2, loose=0.0)
    kit.drums([(0.0, drum, 0.8)], lay=0)
    sound = kit.render(1.5)
    sound = sound[np.argmax(np.abs(sound).max(1) > 0.02 * np.abs(sound).max()) :]
    places = np.arange(0, len(sound) - 1, pitch)
    sound = np.stack([np.interp(places, np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)
    sound = sound[: round(seconds * band.RATE)].copy()
    tail = min(len(sound), band.RATE // 20)
    sound[-tail:] *= np.linspace(1, 0, tail)[:, None]
    return sound / np.abs(sound).max()
