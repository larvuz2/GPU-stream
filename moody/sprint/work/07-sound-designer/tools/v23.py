# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V23's final sound: a fox who sells a sack of wind, and the real wind that pays the girl back.

    /opt/moody-tools/bin/python v23.py VOICE.wav VOICE.motion.json DRAFT.mp4 OUT.mp4

The voice is the draft's, spoken again from the maker's script, so its word times are the ones the picture moves
on; every effect here takes its time from the same words and frame offsets as `motion/V23/layout.py`. A thin
breeze blows until the sack is untied and stops dead there, so that the single puff is small in silence; the real
wind then arrives as the only loud thing in the film, carries the kite, and falls away before the moral. The
music is a paper theater's barrel tune: plucked, in three, sly for the fox and open once the wind comes.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from synth import RATE, hz
from v55 import flap, noise, swept
from v67bed import squeak

LENGTH = 18.6


def main() -> None:
    """Build the bed and the effects on the voice's words, and put them on the picture."""
    voice, words, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    said = json.loads(words.read_text(encoding="utf-8"))

    def cue(word: str, off: int = 0, nth: int = 0) -> float:
        """The maker's cue: `off` frames from the `nth` time `word` is said."""
        starts = [w["s"] for w in said if w["w"].strip(".,!?").lower() == word]
        return (round(starts[nth] * 30) + off) / 30

    size = round(LENGTH * RATE)
    spoken, music, sounds = (np.zeros((size, 2)) for _ in range(3))
    synth.place(spoken, synth.filtered(load(voice), synth.HighpassFilter(75)), 0)
    spoken *= 0.6 / np.abs(spoken).max()
    t = synth.seconds(LENGTH)
    untied, came, never = cue("opened", 4), cue("came", -18), cue("never")

    # The tune: a fox's sly steps, a hush while the sack is empty, then the wind's waltz.
    sly = ("D4", "F4", "A4", "G#4", "A4", "F4")
    for i, at in enumerate(np.arange(0.0, untied - 0.2, 0.33)):
        synth.place(music, synth.pluck(hz(sly[i % 6]), 0.6, -0.25, 500 + i % 6), float(at), 0.34)
        if i % 3 == 0:
            synth.place(music, synth.pluck(hz("D2") * 2, 1.0, 0.0, 510), float(at), 0.34)
    for note, at in (("A3", cue("all")), ("F3", cue("fell")), ("D3", cue("ran", 8))):
        synth.place(music, synth.pluck(hz(note), 1.2, 0.0, 520), at, 0.45)
    waltz = (("G2", "B4", "D5"), ("C3", "C5", "E5"), ("G2", "D5", "G5"), ("D3", "F#5", "A5"))
    for i, at in enumerate(np.arange(came + 0.6, never - 0.2, 0.33)):
        root, low, high = waltz[(i // 3) % 4]
        if i % 3 == 0:
            synth.place(music, synth.pluck(hz(root), 1.1, 0.0, 530), float(at), 0.45)
        else:
            synth.place(music, synth.pluck(hz(low if i % 3 == 1 else high), 0.7, 0.3 * (-1) ** i, 540 + i % 8), float(at), 0.3)
    for i, note in enumerate(("G3", "D4", "B4")):
        synth.place(music, synth.pluck(hz(note), 2.2, -0.2 + 0.2 * i, 550 + i), never + 0.05 * i, 0.4)
    for i, note in enumerate(("G4", "B4", "D5", "G5")):
        synth.place(music, synth.bell(hz(note), 2.4, -0.3 + 0.2 * i), cue("open", -2) + 0.12 * i, 0.28)
    for note in ("G2", "D3", "B3"):
        synth.place(music, synth.pad(hz(note), LENGTH - cue("open", -2), 0.3, 0.8, 1500), cue("open", -2), 0.13)

    # The breeze that stops when the sack is untied, and the real wind.
    breeze = np.interp(t, [0, 0.05, untied - 0.15, untied, LENGTH], [1, 1, 1, 0, 0])
    sounds += noise(LENGTH, 300, 1400, 560) * (breeze * (0.8 + 0.2 * np.sin(2.3 * t)))[:, None] * 0.09
    lifted = cue("lifted", -6)
    gale = np.interp(t, [0, came, came + 0.5, lifted, lifted + 1.0, never - 1.0, never + 0.3, LENGTH],
                     [0, 0, 0.7, 0.8, 1, 0.55, 0.12, 0.08])
    sounds += noise(LENGTH, 200, 2500, 561) * (gale * (0.75 + 0.25 * np.sin(5.1 * t) * np.sin(1.9 * t)))[:, None] * 0.22
    synth.place(sounds, swept(300, 620, 1.1, -0.2), came + 0.2, 0.06)
    synth.place(sounds, synth.whoosh(1.0, 562), lifted, 0.6)

    # What is on screen.
    for at in (0.05, cue("sold")):
        synth.place(sounds, swept(260, 520, 0.18, 0.4), at, 0.2)
    synth.place(sounds, synth.bell(hz("B5"), 0.6, -0.2), cue("paid", -4), 0.3)
    synth.place(sounds, synth.bell(hz("E6"), 0.8, 0.3), cue("opened", -12), 0.3)
    synth.place(sounds, synth.whoosh(0.5, 563), cue("fly", -4), 0.35)
    synth.place(sounds, noise(0.12, 500, 3000, 564) * np.exp(-synth.seconds(0.12) / 0.03)[:, None], untied, 0.5)
    puff = synth.seconds(0.45)
    synth.place(sounds, noise(0.45, 600, 3500, 565) * (np.sin(np.pi * puff / 0.45) ** 2)[:, None], cue("puff", -2), 0.4)
    synth.place(sounds, swept(700, 380, 0.3), cue("puff", 6), 0.12)
    synth.place(sounds, swept(900, 250, 0.55, -0.25), cue("all", 6), 0.16)
    synth.place(sounds, synth.boom(120, 0.25, 566), cue("all", 6) + 0.55, 0.25)
    for i in range(7):
        synth.place(sounds, synth.tick(567 + i), cue("ran", -8) + 0.1 * i, 0.7 - 0.06 * i)
    for i, at in enumerate(np.arange(lifted + 0.2, never - 0.4, 0.22)):
        synth.place(sounds, flap(580 + i), float(at), 0.55)
    lost = cue("blew", -2)
    synth.place(sounds, swept(1400, 2200, 1.0, 0.0), lost + 0.1, 0.05)
    landed = lost + 34 / 30
    for delay, gain in ((0.0, 0.6), (0.16, 0.3), (0.27, 0.15)):
        synth.place(sounds, synth.bell(hz("E7"), 0.5, -0.3), landed + delay, gain)
    synth.place(sounds, swept(400, 800, 0.2, -0.3), cue("back"), 0.18)
    # The mill turns from the wind's line to the end, a dry creak on every turn, and the fox pads back on.
    for i, at in enumerate(np.arange(cue("then", 6), LENGTH - 0.3, 0.72)):
        synth.place(sounds, squeak(150 + 12 * (i % 2), 105, 0.22), float(at), 0.07)
    for i in range(4):
        synth.place(sounds, synth.tick(590 + i), cue("never", -4) + 0.13 * i, 0.45)
    synth.place(sounds, synth.whoosh(0.7, 594), cue("back"), 0.25)

    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        synth.write(work / "key.wav", spoken)
        rest = under(duck(synth.room(music, 0.4, 0.14), work / "key.wav", work, 0.025, 3), spoken, 13)
        rest = rest + under(duck(synth.room(sounds, 0.35, 0.08), work / "key.wav", work, 0.05, 1.8), spoken, 10)
    finish(video, out, spoken, rest, fade=0.3)


if __name__ == "__main__":
    main()
