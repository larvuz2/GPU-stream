# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V29's final sound: its festival track, and an effect for each thing the paper does.

    /opt/moody-tools/bin/python v29.py DRAFT.mp4 OUT.mp4

The times are the film maker's (`v29/make.py`, listed in their handoff), in seconds: the bridges that hold the bird
snap at `SNAPS`, it bursts out at `BURST`, turns over at `TURNS`, and the flock comes from `FLOCK`. The track already blows the gusts.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 20.0
SNAPS, BURST, FLOCK = (4.0, 5.0, 6.0, 6.5, 7.0), 7.5, 13.5
TURNS = (8.55, 9.85)
# The stretch of the track the picture leaves out, as `v29/make.py` cuts it, and the crossfade over the joint.
CUT, JOIN = (11.015, 12.985), 0.03
TRACK = Path(__file__).parent.parent / "media" / "V29-track.flac"


def paper(length: float, seed: int, decay: float) -> np.ndarray:
    """A sheet's crackle: high noise that dies away."""
    t = synth.seconds(length)
    raw = np.random.default_rng(seed).standard_normal(len(t))
    wave = synth.filtered(raw, HighpassFilter(1500), LowpassFilter(8000))
    return synth.stereo(wave * np.exp(-t / decay))


def flutter(length: float, seed: int) -> np.ndarray:
    """Wing beats of paper: short rustles that come and go."""
    out = np.zeros((round(length * RATE), 2))
    rng = np.random.default_rng(seed)
    for i, at in enumerate(np.arange(0.0, length - 0.05, 0.09)):
        synth.place(out, paper(0.05, seed + i, 0.012), float(at + rng.uniform(0, 0.02)), float(np.sin(np.pi * at / length)))
    return out


def cut(track: np.ndarray) -> np.ndarray:
    """The track with the seconds of `CUT` left out, so that its bars keep to the shortened picture."""
    head, tail, join = track[: round(CUT[0] * RATE)].copy(), track[round(CUT[1] * RATE) :].copy(), round(JOIN * RATE)
    ramp = np.linspace(0, 1, join)[:, None]
    head[-join:] = head[-join:] * (1 - ramp) + tail[:join] * ramp
    return np.concatenate([head, tail[join:]])


def main() -> None:
    """Lay the effects over the track and put both on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    music, effects = np.zeros((size, 2)), np.zeros((size, 2))
    synth.place(music, cut(load(TRACK)), 0, 0.85)
    for i, at in enumerate(SNAPS):
        synth.place(effects, synth.tick(20 + i), at, 0.8)
        synth.place(effects, paper(0.18, 60 + i, 0.03), at, 0.3 + 0.05 * i)
    synth.place(effects, synth.whoosh(0.8, 29), BURST - 0.35, 0.6)
    synth.place(effects, flutter(2.2, 100), BURST, 0.4)
    for i, note in enumerate(("E5", "A5", "C6", "E6")):
        synth.place(effects, synth.bell(hz(note), 1.2), BURST + 0.07 * i, 0.12)
    synth.place(effects, flutter(0.9, 200), 0.0, 0.2)
    synth.place(effects, flutter(3.5, 300), FLOCK, 0.3)
    for i, at in enumerate(TURNS):
        synth.place(effects, paper(0.3, 400 + i, 0.07), at, 0.3)
    finish(video, out, np.zeros_like(music), music + synth.room(effects, 0.4, 0.12), 0.15)


if __name__ == "__main__":
    main()
