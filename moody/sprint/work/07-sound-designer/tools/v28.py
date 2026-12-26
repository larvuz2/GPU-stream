# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V28's final sound: every knock from the maker's simulation, over a marimba figure in C.

    /opt/moody-tools/bin/python v28.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `v28/run.py` and `v28/make.py`. The marble run is simulated again (no render, a few
seconds), and `make.events` reads the impacts and the rolling from it as the picture's own script does. A marble
on wood knocks, one on a side wall's brass chimes, one in the jar clinks, each at the pitch of its height and
panned to where it is on screen. The music thins while the marbles cross and ends on a chord as the gold one
stops on the title.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 22.0
SCALE = ("C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6")


def knock(note: float, seed: int) -> np.ndarray:
    """A marble on a wooden plank: two short partials under a click."""
    t = synth.seconds(0.3)
    click = np.random.default_rng(seed).uniform(-0.5, 0.5, len(t)) * np.exp(-t * 220)
    body = np.sin(2 * np.pi * note * t) * np.exp(-t * 26) + 0.45 * np.sin(2 * np.pi * note * 3.93 * t) * np.exp(-t * 60)
    return (body + click) * np.minimum(1, t / 0.001)


def main() -> None:
    """Simulate, place the sounds, and master them onto the draft's picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    sys.path.insert(0, str(folder))
    import make
    import run

    tracks, _ = run.simulate(run.build())
    frames = [{"marbles": [list(track[f].translation) for track in tracks]} for f in range(run.FRAMES)]
    hits, roll = make.events(frames)
    effects, music = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))
    for i, (at, _, strength, x, z) in enumerate(hits):
        gain = min(1.0, strength / 4)
        note = hz(SCALE[int(np.clip(z - 0.4, 0, 10))])
        pan = float(np.clip(x / 3, -0.8, 0.8))
        if z < 1.9:
            synth.place(effects, synth.bell(note * 4, 0.5, pan), at, 0.3 * gain + 0.08)
        elif abs(x) > 2.2:
            synth.place(effects, synth.bell(note * 2, 1.6, pan), at, 0.55 * gain + 0.2)
        else:
            synth.place(effects, synth.stereo(knock(note, i), pan), at, 0.3 * gain + 0.1)
    t = synth.seconds(LENGTH)
    level = np.interp(t, np.arange(run.FRAMES) / run.FPS, np.minimum(roll, 8))
    rumble = synth.filtered(np.random.default_rng(28).standard_normal(len(t)), HighpassFilter(180), LowpassFilter(1100))
    effects += synth.stereo(rumble * level * 0.025)
    beat = 0.5
    chords = (("C2", "C4", "E4", "G4"), ("A1", "A3", "C4", "E4"), ("F2", "A3", "C4", "F4"), ("G2", "B3", "D4", "G4"))
    stop = 18.5
    for step in range(int(stop / (beat / 2))):
        start = step * beat / 2
        chord = chords[int(start / 2) % 4]
        if step % 8 == 0:
            synth.place(music, synth.sub(hz(chord[0]), 1.6, 0.02, 0.4), start, 0.35)
        # Full at the ends, on the beat only while the marbles are the thing to hear.
        if step % 2 == 0 or not 4 < start < 17:
            synth.place(music, synth.pluck(hz(chord[(1, 2, 3, 2)[step % 4]]), 0.8, 0.3 * (-1) ** step, 100 + step % 5),
                        start, 0.22)
    for i, note in enumerate(("C3", "G3", "C4", "E4", "G4", "C5")):
        synth.place(music, synth.pad(hz(note), LENGTH - stop, 0.05, 1.2, 2200), stop, 0.09)
        synth.place(effects, synth.bell(hz(note) * 2, 3.0), stop + 0.1 + i * 0.11, 0.3)
    mixed = synth.room(effects, 0.4, 0.15) + synth.room(music, 0.5, 0.1) * 0.7
    fade = round(0.15 * RATE)
    mixed[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with tempfile.TemporaryDirectory() as work:
        premix = Path(work) / "premix.wav"
        soundfile.write(premix, mixed, RATE, subtype="FLOAT")
        lufs, peak = master(premix, out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], video)
    print(f"{out}: {len(hits)} impacts, {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
