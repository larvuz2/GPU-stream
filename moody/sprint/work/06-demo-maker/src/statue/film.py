# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes V130's cue times, its music and effects, and the film's description for `assemble.py`.

    /opt/moody-tools/bin/python film.py <work folder>

`times.json` is what `render.ts` and `cut.py` read: each cue is the second its shot starts, `dx` and `dy` are how
far out of register the morning's picture starts, and `steps` how many composites PhotoCraft saves on the way in.
The music is a tiptoeing tune for bassoon and pizzicato, silent while the pictures slide and until they click.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
T = {"laugh": 2.3, "photos": 4.0, "second": 5.6, "lay": 7.4, "slide": 8.6, "click": 11.9, "found": 12.6,
     "window": 15.6, "nest": 17.3, "sweep": 19.6, "cta": 22.6, "url": 27.5, "end": 29.8,
     "dx": 170, "dy": 64, "steps": 90}
LINES = [
    (0.1, "The statue moved. He swears it.", "the statue *moved*.|he swears it."),
    (2.4, "The whole square laughs.", "the whole square|*laughs*."),
    (4.1, "But he took a photo last evening,", "but he took a photo|*last evening*,"),
    (5.9, "and one this morning.", "and one|*this morning*."),
    (7.5, "He lays one over the other.", "he lays one|*over* the other."),
    (9.2, "In PhotoCraft, what stayed the same goes black.", "in PhotoCraft,|what stayed the same|goes *black*."),
    (12.8, "What's left is one arm, in two places.", "what's left is *one arm*,|in two places."),
    (15.7, "Same spot, same light.", "same spot,|*same light*."),
    (17.6, "He was guarding a nest.", "he was guarding|a *nest*."),
    (19.8, "So the sweeper sweeps around him, very quietly.", "so the sweeper sweeps|around him,|*very quietly*."),
    (22.8, "What moved while you slept? Type your guess in a chat, get a cartoon.",
     "what moved while you slept?|type your guess in a chat,|get a *cartoon*."),
    (27.6, "moody dot tools.", "*moody.tools*"),
]
"""Each line's second, what is said, and what is shown."""


def music(folder: Path) -> None:
    """A tiptoe in D minor for bassoon, pizzicato, and a few bells at the nest."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 108
    band = Band(bpm=bpm, seed=130)
    beat = 60 / bpm
    bass, pluck, lead, pad, bells = [], [], [], [], []
    chords = [("D2", ["F4", "A4"]), ("A2", ["E4", "A4"]), ("A#2", ["F4", "A#4"]), ("A2", ["E4", "C#5"])]
    tune = ["D3", "F3", "A3", "G#3", "E3", "A3", "A#2", "D3", "F3", "E3", "C#3", "A2"]
    for bar in range(int(T["end"] / beat / 3) + 1):
        at = bar * 3
        second = at * beat
        if second > T["end"] - 1.8 or T["lay"] + 0.4 < second < T["found"] - 0.2:
            continue
        low, chord = chords[bar % 4]
        bass.append((at, 0.4, low, 0.62))
        pluck += [(at + 1, 0.3, chord, 0.32), (at + 2, 0.3, chord, 0.28)]
        if second < T["nest"] - 0.5 or second >= T["sweep"]:
            lead += [(at + i, 0.55, tune[(bar % 4) * 3 + i], 0.42) for i in range(3)]
        if second >= T["found"]:
            pad.append((at, 3, chord, 0.26))
    for i, note in enumerate(["D5", "F5", "A5", "D6"]):
        bells.append(((T["nest"] + 0.6) / beat + i * 0.6, 1.5, note, 0.4))
    band.play("pizzicato", bass, gain=-3)
    band.play("pizzicato", pluck, gain=-7, pan=0.3)
    band.play("bassoon", lead, gain=-7, pan=-0.25)
    band.play("slow strings", pad, gain=-13)
    band.play("celesta", bells, gain=-9, pan=0.2)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """Night air, the scrape of the slide, a stone knock at the click, chicks, and the broom."""
    noise = np.random.default_rng(130)
    sound = np.zeros(round(T["end"] * RATE))
    sound += np.convolve(noise.standard_normal(len(sound)), np.ones(120) / 120, mode="same") * 0.05

    def air(at: float, seconds: float, gain: float, soft: int) -> None:
        count = round(seconds * RATE)
        hiss = np.convolve(noise.standard_normal(count), np.ones(soft) / soft, mode="same")
        sound[round(at * RATE):][:count] += hiss * np.sin(np.linspace(0, np.pi, count)) ** 2 * gain

    def tone(at: float, pitch: float, to: float, seconds: float, decay: float, gain: float) -> None:
        clock = np.arange(round(seconds * RATE)) / RATE
        phase = 2 * np.pi * np.cumsum(np.linspace(pitch, to, len(clock))) / RATE
        sound[round(at * RATE):][:len(clock)] += np.sin(phase) * np.exp(-clock * decay) * gain

    air(T["photos"], 0.45, 0.35, 12)
    air(T["second"], 0.45, 0.35, 12)
    air(T["lay"], 1.3, 0.3, 20)
    air(T["slide"], T["click"] - T["slide"], 0.22, 6)
    tone(T["click"], 120, 60, 0.6, 9, 0.8)
    air(T["click"], 0.12, 0.6, 3)
    for at in (T["found"] + 0.3, T["found"] + 1.2):
        tone(at, 520, 700, 0.14, 18, 0.2)
    for i, at in enumerate((0.55, 0.8, 1.6, 1.75, 2.1)):
        tone(T["nest"] + at, 2900 + i * 160, 3700 + i * 90, 0.09, 30, 0.09)
    for i in range(9):
        air(T["sweep"] + 1.0 + i * 0.52, 0.3, 0.3, 4)
    for i in range(6):
        air(T["cta"] + 0.2 + i * 1.04, 0.3, 0.16, 4)
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the cue times, the music, the effects, and the film's description."""
    (folder / "times.json").write_text(json.dumps(T))
    music(folder)
    effects(folder)
    lines = [{"at": at, "say": say, "show": show} for at, say, show in LINES]
    for line in lines:
        if line["say"].startswith("What moved"):
            # The invitation stays to the last frame, above the address.
            line.update({"y": 270, "size": 52, "until": T["end"]})
    for line, y in zip(lines[1:4], (330, 1200, 1200)):
        line["y"] = y
    lines[5]["y"] = 1240
    lines[9]["y"] = 330
    lines[-1].update({"y": 480, "size": 56, "until": T["end"]})
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "caption": {"font": "Archivo Black", "size": 60, "y": 1390}, "lines": lines,
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
