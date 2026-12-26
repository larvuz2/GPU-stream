# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes V99's cue times, its effects, and the film's description for `assemble.py`.

    /opt/moody-tools/bin/python film.py <work folder>

`times.json` is what `render.ts` draws by; each cue is the second its spoken line starts, or a little before.
The effects are a low wind, a swish as the sheets turn and shut, and a soft knock where something lands.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
T = {"open": 2.4, "cut": 7.0, "slide": 9.3, "shut": 11.5, "app": 13.4, "swap": 15.9, "cta": 18.9, "url": 23.7, "end": 26.2}
LINES = [
    (0.1, "This word is sitting on the goat.", "this word is sitting|on the *goat*"),
    (2.6, "Look from the side.", "look from the *side*"),
    (4.6, "The picture is in there twice.", "the picture is|in there *twice*"),
    (7.0, "The front one loses its sky.", "the front one|loses its *sky*"),
    (9.3, "The word slides in between.", "the word slides|in *between*"),
    (11.7, "Shut it, and the goat is in front.", "shut it, and the goat|is *in front*"),
    (13.5, "Here it is in PhotoCraft.", "here it is|in *PhotoCraft*"),
    (16.0, "New word, same mountain.", "new word,|*same mountain*"),
    (19.0, "Send a chat your photo, get a video: your name behind the hill.",
     "send a chat your photo,|get a *video*: your name|*behind the hill*"),
    (23.8, "moody dot tools.", "*moody.tools*"),
]
"""Each line's second, what is said, and what is shown."""


def effects(folder: Path) -> None:
    """The wind, the swishes, and the knocks, mono noise and short sines."""
    noise = np.random.default_rng(3)
    sound = np.zeros(round(T["end"] * RATE))
    wind = np.convolve(noise.standard_normal(len(sound)), np.ones(90) / 90, mode="same")
    swell = 0.6 + 0.4 * np.sin(np.arange(len(sound)) / RATE * 1.1)
    sound += wind * swell * 0.11

    def swish(at: float, seconds: float, gain: float) -> None:
        count = round(seconds * RATE)
        air = np.convolve(noise.standard_normal(count), np.ones(14) / 14, mode="same")
        sound[round(at * RATE):][:count] += air * np.sin(np.linspace(0, np.pi, count)) ** 2 * gain

    def knock(at: float, pitch: float, gain: float) -> None:
        clock = np.arange(round(0.22 * RATE)) / RATE
        sound[round(at * RATE):][:len(clock)] += np.sin(2 * np.pi * pitch * clock) * np.exp(-clock * 28) * gain

    swish(0.05, 0.35, 0.35)
    knock(0.4, 95, 0.5)
    swish(T["open"], 0.5, 0.3)
    swish(T["open"] + 0.5, 1.2, 0.45)
    swish(T["cut"], 1.6, 0.35)
    swish(T["slide"], 1.1, 0.35)
    swish(T["shut"] - 0.2, 1.1, 0.45)
    for at, pitch in ((T["slide"] + 1.15, 190), (T["shut"] + 0.95, 130), (T["app"], 300), (T["app"] + 0.9, 420),
                      (T["app"] + 1.6, 520), (T["swap"], 180), (T["swap"] + 1, 220), (T["swap"] + 2, 260)):
        knock(at, pitch, 0.22)
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the cue times, the effects, and the film's description."""
    (folder / "times.json").write_text(json.dumps(T))
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "caption": {"font": "Archivo Black", "size": 60, "y": 1390},
        # The invitation takes three rows, so it starts higher to stay in the safe area.
        "lines": [{"at": at, "say": say, "show": show, **({"y": 1300} if show.count("|") > 1 else {})}
                  for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
