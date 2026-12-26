# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V01's final sound: the film's own voice and ticks on their own times, over a bed that falls with the clock.

    /opt/moody-tools/bin/python v01.py REPOSITORY MAKE.py DRAFT.mp4 OUT.mp4

The ticks are the film's measurement, so their times, pitches, and lengths come from the maker's own `arrival`,
and the voice from the maker's own `speak`; `MAKE.py` is that script, read from the maker's branch. New here is
what lies under them: a held D, and one high note whose pitch is divided by the square root of the stretch
`1 + z` the picture shows, so it sinks as the light reddens. It opens into a major chord on the end card.
"""

from __future__ import annotations

import importlib.util
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, under
from synth import RATE, hz


def main() -> None:
    """Rebuild the voice and ticks, write the bed, and mix them onto the draft's picture."""
    repository, script, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    spec = importlib.util.spec_from_file_location("v01_make", script)
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    film.ROOT = repository
    length, end = film.SECONDS, film.END
    bus = np.zeros((round(length * RATE), 2))
    spoken, ticks, bed = bus.copy(), bus.copy(), bus.copy()
    noise = np.random.default_rng(1).standard_normal(RATE)
    for n in range(1, film.TICKS + 1):
        at, stretch = film.arrival(n)
        if at >= length - 0.2:
            continue
        size = min(0.09 * math.sqrt(stretch), 0.9)
        t = synth.seconds(size)
        click = np.sin(2 * np.pi * max(1900 / math.sqrt(stretch), 160) * t) * np.exp(-t / (size / 5))
        click += 0.5 * noise[: len(t)] * np.exp(-t / 0.004)
        synth.place(ticks, synth.stereo(click * 0.4), at)
    t = synth.seconds(end)
    stretch = np.array([1 + film.fall(second)[1] for second in np.arange(0, end + 0.05, 0.05)])
    pitch = np.interp(t, np.arange(len(stretch)) * 0.05, hz("A4") / np.sqrt(stretch))
    falling = synth.sine(pitch, t) + 0.3 * synth.sine(pitch * 1.5, t)
    synth.place(bed, synth.stereo(falling * synth.envelope(end, 1.5, 1.5) * 0.12), 0)
    for note, level in (("D2", 0.3), ("A2", 0.22), ("D3", 0.12), ("F3", 0.09)):
        synth.place(bed, synth.pad(hz(note), end + 0.6, 0.05, 1.2, 700), 0, level)
    synth.place(bed, synth.sub(hz("D1") * 2, end, 0.05, 1.0), 0, 0.25)
    synth.place(bed, synth.boom(48, 2.5), end, 0.5)
    for note in ("D3", "A3", "F#4", "A4", "E5"):
        synth.place(bed, synth.pad(hz(note), length - end, 0.05, 1.0, 2400), end, 0.16)
    synth.place(bed, synth.bell(hz("D5"), 3.0), end, 0.4)
    bed = synth.room(bed, 0.8, 0.15)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice = film.speak(work)[0]
        synth.place(spoken, synth.filtered(synth.stereo(voice), synth.HighpassFilter(75)), 0)
        spoken *= 0.6 / np.abs(spoken).max()
        key = work / "key.wav"
        synth.write(key, spoken)
        rest = under(duck(bed, key, work, 0.025, 4), spoken, 15) + under(duck(ticks, key, work, 0.05, 1.8), spoken, 13)
    finish(video, out, spoken, rest)


if __name__ == "__main__":
    main()
