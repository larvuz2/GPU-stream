# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes what V103's picture and sound are made from: `python3 film.py <work folder>`.

`hills.json` holds, for each frame, the level across 0 to 5000 Hz of the take before the cut and of SoundCraft's
bounce after it, as the ear weighs them (A-weighting). `song.wav` is what is heard: the take until the cut, the bounce
from then on. `effects.wav` is the snip and the flutter, and `film.json` is `assemble.py`'s description.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import gaussian_filter1d

from sing import RATE, WHINE

T = {"cut": 11.5, "window": 15.0, "cta": 18.6, "url": 23.0, "end": 25.6}
LEAD = 0.5
LINES = [
    (0.1, "Who invited the mosquito?", "who invited|the *mosquito?*"),
    (2.2, "These hills are a voice. They move.", "these hills are a voice.|they *move*"),
    (5.2, "This needle is a whistle. It never does.", "this needle is a whistle.|it *never* does"),
    (8.4, "It sits in one place. So cut just there.", "it sits in *one place.*|so cut just there"),
    (12.6, "Same voice. No whistle.", "same voice.|*no whistle*"),
    (15.2, "That cut was made in SoundCraft.", "that cut was made|in *SoundCraft*"),
    (18.8, "Which noise spoils your recording? Ask a chat to film it as a creature.",
     "which noise spoils|your recording? ask a chat|to film it as a *creature*"),
    (23.2, "moody dot tools.", "*moody.tools*"),
]
"""Each line's second, what is said, and what is shown."""
PLACES = {18.8: {"y": 1225, "until": T["end"]}, 23.2: {"y": 1472, "until": T["end"]}}
"""The invitation stands to the last frame, and `moody.tools` comes on close under it."""


def hills(sound: np.ndarray) -> list[list[float]]:
    """Each frame's level at 240 pitches up to 5000 Hz, in decibels, softened so that a harmonic is a hill."""
    size = 4096
    window = np.hanning(size)
    f = np.fft.rfftfreq(size, 1 / RATE)
    square = np.maximum(f, 1) ** 2
    weight = (12194 ** 2 * square ** 2) / ((square + 20.6 ** 2) * np.sqrt((square + 107.7 ** 2) * (square + 737.9 ** 2)) * (square + 12194 ** 2))
    at = np.linspace(0, 5000, 240)
    padded = np.concatenate([np.zeros(size // 2), sound, np.zeros(size)])
    frames = []
    for n in range(round(T["end"] * 30)):
        start = round(n / 30 * RATE)
        power = (2 * np.abs(np.fft.rfft(padded[start: start + size] * window)) / window.sum() * weight * 1.2589) ** 2
        power = gaussian_filter1d(power, 5.5)
        level = np.interp(at, f, 10 * np.log10(power + 1e-12))
        if frames:  # a hill sinks by no more than 2 dB a frame, as a meter's needle does, so a breath is no blank
            level = np.maximum(level, np.array(frames[-1]) - 2.0)
        frames.append([round(float(v), 1) for v in level])
    return frames


def effects(folder: Path, count: int) -> None:
    """A snip at the cut, two splashes as the mosquito falls in and bursts out, and its flutter."""
    noise = np.random.default_rng(5)
    sound = np.zeros(count)
    for at, seconds, gain in ((T["cut"] - 0.35, 0.3, 0.12), (T["cut"], 0.05, 0.6), (T["cut"] + 0.09, 0.04, 0.4)):
        n = round(seconds * RATE)
        air = np.diff(noise.standard_normal(n + 1))
        sound[round(at * RATE):][:n] += air * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain * 0.5
    for at, seconds, gain in ((T["cut"] + 1.5, 0.55, 0.16), (T["cut"] + 3.0, 0.35, 0.09)):
        n = round(seconds * RATE)
        water = gaussian_filter1d(noise.standard_normal(n), 7) * np.exp(-np.arange(n) / RATE / (seconds / 4))
        sound[round(at * RATE):][:n] += water * np.minimum(1, np.arange(n) / 200) * gain * 2
    for at, seconds, gain in ((T["cut"] + 0.95, 0.5, 0.035), (T["cut"] + 3.05, 1.8, 0.025), (T["cta"], 0.8, 0.025), (T["url"], 0.9, 0.02)):
        clock = np.arange(round(seconds * RATE)) / RATE
        buzz = np.sign(np.sin(2 * np.pi * 410 * clock + 3 * np.sin(2 * np.pi * 7 * clock))) * np.sin(np.pi * clock / seconds) ** 2
        sound[round(at * RATE):][:len(clock)] += gaussian_filter1d(buzz, 6) * gain
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the hills, the song, the effects, and the film's description."""
    before = soundfile.read(folder / "take.wav")[0]
    after = soundfile.read(folder / "cut.wav", always_2d=True)[0][:, 0] * 2 ** 0.5  # SoundCraft's center pan, undone
    count = round(T["end"] * RATE)
    lead = round(LEAD * RATE)  # the take starts inside its first note, so that the first frame has hills
    before, after = before[lead:][:count], after[lead:][:count]
    mix = np.clip((np.arange(count) / RATE - T["cut"]) / 0.04, 0, 1)
    song = before * (1 - mix) + after * mix
    soundfile.write(folder / "song.wav", np.repeat(song[:, None], 2, axis=1), RATE, subtype="FLOAT")
    (folder / "hills.json").write_text(json.dumps({"T": T, "whine": WHINE, "before": hills(before), "after": hills(after)}))
    effects(folder, count)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "song.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "music_under": 11, "cover_at": 0.7, "caption": {"font": "Archivo Black", "size": 58, "y": 1390},
        "lines": [{"at": at, "say": say, "show": show, **PLACES.get(at, {})} for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
