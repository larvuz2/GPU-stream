# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The trial's two sound tracks for V28's marble run, from the places its simulation recorded.

    pair.py PLACES.json OUT_DIR

Both use the same three sounds, chosen by where the marble is. `even` puts each
on the frame where it lands, all as loud; `read` takes time and loudness from
the movement (`contacts.py`).
"""

import json
import sys
import wave
from pathlib import Path

import numpy as np
from contacts import contacts

RATE, FPS, FIRST, LAST = 48000, 30, 5.0, 16.0
RELEASES = [9, 33, 57, 81, 117]
SCALE = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]


def ring(freq: float, length: float, decay: float) -> np.ndarray:
    """A struck bar."""
    t = np.arange(int(length * RATE)) / RATE
    tone = sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * decay * d) for m, a, d in ((1, 1, 1), (2.76, 0.4, 2.2), (5.4, 0.18, 4)))
    return tone * np.minimum(1, t / 0.002)


def main() -> None:
    """Write `even.wav` and `read.wav`."""
    places = json.loads(Path(sys.argv[1]).read_text())["P"]
    hits = []
    for track, release in zip(places, RELEASES):
        for at, strength in contacts(track[release:], FPS):
            if at > 0.1:
                x, _, z = track[min(len(track) - 1, release + int(at * FPS) + 1)]
                hits.append((at + release / FPS, strength, x, z))
    for name in ("even", "read"):
        mix = np.zeros(int((LAST - FIRST + 2) * RATE))
        for at, strength, x, z in hits:
            when, gain = (np.ceil(at * FPS) / FPS, 0.5) if name == "even" else (at, min(1.0, strength / 5) ** 1.2)
            if not FIRST <= when < LAST:
                continue
            note = SCALE[int(np.clip(z - 0.4, 0, 10))]
            tone = ring(note * 4, 0.5, 14) * 0.6 if z < 1.9 else ring(note * 2, 1.2, 5) if abs(x) > 2.2 else ring(note, 0.25, 22)
            start = int((when - FIRST) * RATE)
            mix[start : start + len(tone)] += tone * gain
        mix = mix[: int((LAST - FIRST) * RATE)]
        mix *= 0.7 / np.abs(mix).max()
        with wave.open(str(Path(sys.argv[2]) / f"{name}.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((mix * 32767).astype(np.int16).tobytes())
    print(len([h for h in hits if FIRST <= h[0] < LAST]), "hits, strengths", sorted(round(h[1], 1) for h in hits if FIRST <= h[0] < LAST))


if __name__ == "__main__":
    main()
