# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Recorded paper, water, china, coins, and the like, all CC0, from the npm package `game-sound-effects`.

The soundfonts and Sonic Pi's samples have no paper, water, china, or coin. The package's README says its sounds
are CC0: Kenney's packs, and clips of OpenGameArt and Freesound (FSD50K). The file-by-file source list it names,
`more-sounds.json`, is not in the package, so the license of a clip rests on that statement. It is fetched from the
package registry at a pinned version with `npm pack`, which runs none of its code, and only its MP3 files are read.
Nothing of it is committed.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

PACKAGE = "game-sound-effects@0.2.6"
RATE = 48000
CREDIT = "Recorded effects: CC0 recordings by Kenney and by OpenGameArt and Freesound authors, npm game-sound-effects 0.2.6"


class Foley:
    """The package's recordings, unpacked under one work folder."""

    def __init__(self, work: Path) -> None:
        """Fetch and unpack the package under `work`, once."""
        home = work / "foley"
        self.sounds = home / "package/public/sounds"
        if not self.sounds.exists():
            home.mkdir(parents=True, exist_ok=True)
            subprocess.run(["npm", "pack", PACKAGE], cwd=home, check=True, capture_output=True)
            subprocess.run(["tar", "xzf", next(home.glob("*.tgz")).name], cwd=home, check=True)

    def __call__(self, name: str, pitch: float = 1.0, seconds: float | None = None, start: float = 0.0,
                 low: float = 0.0) -> np.ndarray:
        """`name` (as `rpg-audio/bookPlace1`) as stereo at 48 kHz, peaking at 1, with no silence before it.

        It is read from `start` seconds of the trimmed file, played `pitch` times as fast, cut to `seconds` with a
        short fade, and low-passed at `low` Hz when that is given.
        """
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", self.sounds / f"{name}.mp3",
                              *(["-af", f"lowpass=f={low}"] if low else []), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
                             check=True, capture_output=True).stdout
        sound = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        loud = np.abs(sound).max(1)
        sound = sound[np.argmax(loud > 0.05 * loud.max()) + round(start * RATE) :]
        places = np.arange(0, len(sound) - 1, pitch)
        sound = np.stack([np.interp(places, np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)
        if seconds is not None:
            sound = sound[: round(seconds * RATE)].copy()
        ramp, tail = min(len(sound), RATE // 500), min(len(sound), RATE // 40)
        sound[:ramp] *= np.linspace(0, 1, ramp)[:, None]
        sound[-tail:] *= np.linspace(1, 0, tail)[:, None]
        return sound / np.abs(sound).max()
