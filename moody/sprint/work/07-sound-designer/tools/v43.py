# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V43's bed and cue sheet, both timed by the voice's words, as the picture is.

    /opt/moody-tools/bin/python v43.py voice.motion.json FOLDER

A light walking figure in G over one chord per part of the story, and a sound for what each drawing does: the
house's door sliding across the border and back, a pop for each of the twenty-two pieces and each hole, a tap
for each land parcel, the border drawing itself through the street and its four badges, the door lifted and set
down, the two house numbers, and the door swinging open. The times inside a drawing are those of the maker's
`motion/styles/baarle.py`, counted from the word their `scene.json` anchors it to. Writes `bed.flac` and
`cues.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 27.433333
FPS = 30
PIECES = 22
# The bar of the figure, in seconds.
STEP = 0.3
# Each part's first word, its occurrence, and its chord from the bass up; "" is the first frame.
SECTIONS = (("", 0, ("G2", "B3", "D4", "G4")), ("this", 1, ("C2", "C4", "E4", "G4")),
            ("twenty-two", 0, ("E2", "B3", "E4", "G4")), ("it", 0, ("A1", "A3", "C4", "E4")),
            ("today", 0, ("C2", "C4", "E4", "A4")), ("so", 0, ("D2", "A3", "D4", "F#4")),
            ("and", 2, ("E2", "B3", "E4", "G4")), ("make", 0, ("G2", "B3", "D4", "G4", "B4")))


def pop(pitch: float) -> np.ndarray:
    """A small round blip that jumps up in pitch, for something appearing."""
    t = synth.seconds(0.09)
    tone = synth.sine(pitch * (1 + 0.5 * np.minimum(1, t / 0.03)), t)
    return synth.stereo(tone * synth.envelope(0.09, 0.003, 0.02, 0.035)) * 0.5


def slide(start: float, end: float, length: float) -> np.ndarray:
    """Wood dragged on a sill: a soft rasp with a tone that follows where the door goes."""
    t = synth.seconds(length)
    raw = np.random.default_rng(int(start)).standard_normal(len(t))
    rasp = synth.filtered(raw, HighpassFilter(500), LowpassFilter(2500)) * 0.16
    tone = synth.sine(start * (end / start) ** (t / length), t) * 0.18
    return synth.stereo((rasp + tone) * np.sin(np.pi * t / length))


def main() -> None:
    """Write the bed and the cue sheet into the folder named on the command line."""
    said: dict[str, list[float]] = {}
    for word in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
        said.setdefault(word["w"].lower().strip(".,?!:;"), []).append(word["s"])
    folder = Path(sys.argv[2])

    def cue(word: str, nth: int, frames: int) -> float:
        return max(0.0, said[word][nth] + frames / FPS) if word else 0.0

    music = np.zeros((round(LENGTH * RATE), 2))
    starts = [cue(word, nth, -3) for word, nth, _ in SECTIONS]
    for (_, _, chord), start, end in zip(SECTIONS, starts, [*starts[1:], LENGTH]):
        synth.place(music, synth.sub(hz(chord[0]), end - start, 0.03, 0.3), start, 0.3)
        for note in chord[1:]:
            synth.place(music, synth.pad(hz(note), end - start + 0.4, 0.05 if start == 0 else 0.25, 0.5, 1500), start, 0.13)
        for i in range(int((end - start) / STEP)):
            synth.place(music, synth.pluck(hz(chord[1 + (0, 2, 1, 2)[i % 4]]) * 2, 0.6, 0.3 * (-1) ** i, 430 + i % 4),
                        start + i * STEP, 0.3 if i % 2 == 0 else 0.18)
    bed = synth.room(music, 0.4, 0.1)
    soundfile.write(folder / "bed.flac", bed / np.abs(bed).max() * 0.5, RATE, subtype="PCM_16")

    cues: list[dict] = []
    made = 0

    def add(sound: np.ndarray, at: float, gain: float) -> None:
        nonlocal made
        name = f"e{made}.wav"
        made += 1
        synth.write(folder / name, sound)
        cues.append({"file": name, "at": round(at, 3), "gain": gain})

    # The house: the door goes over and comes back, and the house changes color as it crosses.
    for at, start, end, crossed in ((0.15, 220, 330, 0.55), (1.55, 330, 220, 1.95)):
        add(slide(start, end, 0.8), at, -4)
        add(pop(end * 2), crossed, -6)
    # The map: the cut to it, the two countries, and the town's pin.
    add(synth.whoosh(0.6, 41), cue("this", 1, -3) - 0.3, -10)
    add(synth.whoosh(0.5, 42), cue("this", 1, 2), -16)
    add(synth.whoosh(0.5, 43), cue("baarle", 0, 4), -16)
    add(pop(520), cue("baarle", 0, -2), -3)
    # The twenty-two pieces, climbing as they are counted, then the holes inside the largest.
    born, by, dive = cue("twenty-two", 0, -3), cue("netherlands", 1, -4), cue("some", 0, -2)
    scale = ("G4", "A4", "B4", "D5", "E5", "G5", "A5", "B5")
    for i in range(PIECES):
        add(pop(hz(scale[i % len(scale)])), born + (by - born) * i / PIECES + 0.05, -8)
    add(synth.whoosh(1.0, 44), dive - 0.15, -14)
    for i, note in enumerate(("D6", "B5", "G5")):
        add(pop(hz(note)), dive + (12 + i * 9) / FPS, -4)
    # The land deals: a tap as each of the thirty parcels lands.
    deals = cue("it", 0, -4)
    for n in range(30):
        add(synth.tick(500 + n), deals + 0.55 + n * 0.075, -9)
    # The street: the border draws itself, then the four badges.
    street = cue("today", 0, -4)
    scratch = np.random.default_rng(45).standard_normal(round(1.7 * RATE))
    scratch = synth.filtered(scratch, HighpassFilter(1500), LowpassFilter(5000)) * synth.envelope(1.7, 0.05, 0.15)
    add(synth.stereo(scratch * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * synth.seconds(1.7))) * 0.15), street + 0.05, -3)
    for at, note in zip((0.5, 0.7, 1.2, 1.5), ("G5", "B5", "A5", "D6")):
        add(pop(hz(note)), street + at + 0.1, -6)
    # The door is carried across and set down.
    carry = cue("so", 0, -4)
    add(synth.whoosh(1.3, 46), carry + 0.5, -8)
    add(synth.boom(110, 0.3, 47), carry + 1.8, -6)
    # The close view of the door on the line, its two numbers, and the door opening.
    add(synth.whoosh(0.5, 48), cue("and", 2, -3) - 0.25, -12)
    for word, note in (("two", "D5"), ("numbers", "G5")):
        add(synth.bell(hz(note), 1.4), cue(word, 0, -3) + 0.05, -9)
    add(slide(170, 260, 1.2), cue("make", 0, 4), -6)
    for i, note in enumerate(("G5", "B5", "D6")):
        add(synth.bell(hz(note), 1.8), cue("make", 0, 4) + 1.2 + i * 0.14, -12)
    (folder / "cues.json").write_text(json.dumps(cues), encoding="utf-8")


if __name__ == "__main__":
    main()
