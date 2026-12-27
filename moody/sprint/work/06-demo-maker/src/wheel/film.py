# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes what V115's picture and sound are made from: `python3 film.py <work folder>`.

`times.json` is the picture's clock, frame by frame: how far the wheel has truly turned (`angle`, degrees
clockwise), how far it turned since the picture before (`step`), how far the road has passed (`road`, pixels, the
same turn rolled out), and `red.txt` the angles the painted spoke is rendered at. The wheel has twelve spokes, 30
degrees apart, and the film 30 pictures a second, so a step of 27 is seen as 3 backward, 30 as standing, and 33 as
3 forward; nothing else fakes it. In the slow part each picture is held for `HOLD` frames. `music.wav` is a banjo
and tuba trot (`band.py`), `effects.wav` the clicks and bells, and `film.json` is `assemble.py`'s description.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE, FPS, HOLD, RADIUS = 48000, 30, 24, 370
T = {"lean": 2.7, "us": 4.4, "upright": 6.6, "slow": 8.8, "back": 12.4, "full": 14.8, "paint": 14.8, "faster": 19.2,
     "still": 20.2, "go": 21.4, "forward": 22.4, "invite": 23.0, "tip": 26.9, "end": 29.6}
CTA = "Think your wheels can fool us too? Dare a chat to film them as a cartoon."
LINES = [
    (0.10, "He races forward. His wheel turns backward.", "he races forward.|his wheel turns *backward*", {}),
    (3.10, "Which is lying: the road, or the wheel?", "which is lying:|the *road* or the *wheel?*", {}),
    (5.90, "Neither. A film is one picture after another.", "neither. a film is|one *picture* after another", {}),
    (9.00, "Each spoke falls just short of the next one's place,", "each spoke falls just short|of the *next one's place*", {"size": 50, "y": 1400}),
    (12.20, "so it looks as if it went back.", "so it looks as if|it went *back*", {"y": 1400}),
    (15.20, "Paint one red. It always goes the right way.", "paint one *red*: it always|goes the right way", {"size": 52}),
    (18.80, "Now go faster. The dark spokes stop, then run forward.", "now go faster: the dark spokes|*stop*, then run *forward*", {"size": 48}),
    (23.00, CTA, "think your wheels can|fool us too? dare a chat|to film them as a *cartoon*", {"size": 46, "until": 27.1}),
    (27.45, "moody dot tools.", "*moody.tools*", {"size": 76, "until": T["end"]}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def ease(t: float, start: float, end: float) -> float:
    """0 before `start`, 1 after `end`, smooth between."""
    x = min(1.0, max(0.0, (t - start) / (end - start)))
    return x * x * (3 - 2 * x)


def clock(folder: Path) -> None:
    """The wheel's true turn at every frame."""
    angle, road, steps, angles, roads, held = 0.0, 0.0, [], [], [], 0
    for n in range(round(T["end"] * FPS)):
        t = n / FPS
        step = 27 + 3 * ease(t, T["faster"], T["still"]) + 3 * ease(t, T["go"], T["forward"])
        slow = T["slow"] <= t < T["full"]
        if slow:
            step = 27.0 if held and held % HOLD == 0 else 0.0
            held += 1
        if n:
            angle += step
            road += math.radians(step) * RADIUS
        steps.append(round(step, 2))
        angles.append(round(angle) % 360)
        roads.append(round(road, 1))
    (folder / "times.json").write_text(json.dumps({"T": T, "hold": HOLD, "step": steps, "angle": angles, "road": roads}))
    red = sorted({a for n, a in enumerate(angles) if n / FPS >= T["paint"]})
    (folder / "red.txt").write_text(",".join(map(str, red)))


def music(folder: Path) -> None:
    """A trot in G on banjo and tuba, which stops while the film is looked at picture by picture."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 120
    band = Band(bpm=bpm, seed=115)
    chords = [("G2", "D2", ["B3", "D4", "G4"]), ("C2", "G2", ["C4", "E4", "G4"]), ("D2", "A2", ["C4", "F#4", "A4"]), ("G2", "D2", ["B3", "D4", "G4"])]
    bass, banjo, tune, low = [], [], [], []
    melody = ["D5", "B4", "G4", "B4", "E5", "G5", "E5", "C5", "D5", "F#5", "A5", "F#5", "G5", "D5", "B4", "G4"]
    for bar in range(int(T["end"] * bpm / 60 / 2) + 1):
        one, two, chord = chords[bar % 4]
        at = bar * 2
        second = at * 60 / bpm
        if T["slow"] - 0.3 <= second < T["full"] - 0.2:
            low.append((at, 1.9, one, 0.35))
            continue
        if second > T["end"] - 1.4:
            continue
        bass += [(at, 0.45, one, 0.6), (at + 1, 0.45, two, 0.5)]
        banjo += [(at + 0.5, 0.3, chord, 0.34), (at + 1.5, 0.3, chord, 0.3)]
        if second < 2.0 or T["full"] <= second < T["invite"]:
            tune += [(at + i * 0.5, 0.45, melody[(bar % 4) * 4 + i], 0.45) for i in range(4)]
    band.play("tuba", bass, gain=-2)
    band.play("banjo", banjo, gain=-4, pan=0.3)
    band.play("clarinet", tune, gain=-6, pan=-0.25)
    band.play("cello", low, gain=-8)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """A wooden click for each held picture, a bell for the paint, the standstill, and the cap."""
    sound = np.zeros(round(T["end"] * RATE))
    t = np.arange(RATE) / RATE

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def ring(pitch: float, gain: float, fall: float = 6.0) -> np.ndarray:
        return (np.sin(2 * np.pi * pitch * t) + 0.3 * np.sin(2 * np.pi * pitch * 2.76 * t)) * np.exp(-t * fall) * np.minimum(t * 500, 1) * gain

    for i in range(int((T["full"] - T["slow"]) * FPS / HOLD)):
        place(T["slow"] + i * HOLD / FPS, ring(1250, 0.16, 45))
    for at, pitch in ((T["back"], 440), (T["paint"], 990), (T["still"], 660), (T["forward"], 880), (25.75, 520), (T["tip"] + 0.2, 1320)):
        place(at, ring(pitch, 0.09))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    clock(folder)
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.1,
        "music_under": 12, "cover_at": 0.7, "caption": {"font": "Archivo Black", "size": 56, "y": 258},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
