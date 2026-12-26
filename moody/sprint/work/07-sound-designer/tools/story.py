# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds and cue sheets for V16 (whiteboard), V17 (chart), V18 (paper theater), V19 (shadow play), and V21 (bold words), timed by the
voice's words.

    /opt/moody-tools/bin/python story.py CARD voice.motion.json FOLDER

`FOLDER/draft.mp4` gives the length. Each card's `scene.json` anchors what appears to a spoken word plus some
frames at 30 per second, counting a word's occurrences without case or punctuation, so a cue is written the same way: (effect, word, which occurrence, frames after it,
gain in dB), and a section of music the same way with its chord. Effects the shared list lacks (a marker, a
jump, a fall, a splash, crickets, the sea, a lamp's switch) are synthesized here and named by file. Writes `bed.flac` and `cues.json`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, in stereo."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)))


def scribble(length: float) -> np.ndarray:
    """A felt marker on a board: a band of noise in short uneven strokes."""
    t = synth.seconds(length)
    strokes = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * (4.5 * t + 0.35 * np.sin(2 * np.pi * 1.7 * t))))
    return noise(length, 1800, 6500, 31) * (strokes * synth.envelope(length, 0.02, 0.06))[:, None] * 0.25


def glide(start: float, end: float, length: float, level: float) -> np.ndarray:
    """A sine sliding from one pitch to another, for a jump (upward) or a fall (downward)."""
    t = synth.seconds(length)
    tone = synth.sine(start * (end / start) ** (t / length), t)
    return synth.stereo(tone * synth.envelope(length, 0.02, 0.08)) * level


def splash() -> np.ndarray:
    """Water broken by a paw: a burst of noise and a few drops."""
    t = synth.seconds(0.9)
    sound = noise(0.9, 500, 5000, 33) * (np.exp(-t / 0.14) * np.minimum(1, t * 300))[:, None] * 0.35
    for i, at in enumerate((0.12, 0.23, 0.31, 0.46)):
        synth.place(sound, glide(700 + 150 * i, 1400 + 170 * i, 0.07, 0.18), at)
    return sound


def crickets(length: float) -> np.ndarray:
    """A night in the desert: two insects chirping in threes."""
    out = np.zeros((round(length * RATE), 2))
    t = synth.seconds(0.028)
    for side, (pitch, every, first) in enumerate(((4300, 0.83, 0.1), (3900, 1.17, 0.5))):
        chirp = synth.stereo(synth.sine(pitch, t) * np.sin(np.pi * t / 0.028) ** 2, -0.7 + 1.4 * side)
        for start in np.arange(first, length - 0.3, every):
            for i in range(3):
                synth.place(out, chirp, start + 0.045 * i, 0.5)
    return out


# The card's music, a chord from the bass up on the word each section starts on; "" is the first frame.
SECTIONS = {
    "V16": [("", 0, ("C2", "E4", "G4", "C5", "E5")), ("sunlight", 0, ("F2", "F4", "A4", "C5", "E5")),
            ("so", 0, ("G2", "D4", "G4", "B4", "D5")), ("at", 0, ("A1", "C4", "E4", "A4", "C5")),
            ("the", 3, ("D2", "D4", "F4", "A4", "C5")), ("red", 2, ("F2", "C4", "F4", "A4", "C5")),
            ("same", 0, ("G2", "D4", "G4", "B4", "D5")), ("draw", 0, ("C2", "E4", "G4", "C5", "E5"))],
    "V17": [("", 0, ("E2", "B3", "E4", "G4", "B4")), ("mercury", 0, ("C2", "C4", "E4", "G4", "B4")),
            ("so", 0, ("G2", "B3", "D4", "G4", "B4")), ("venus", 1, ("D2", "A3", "D4", "F#4", "A4")),
            ("eighteen", 0, ("A1", "A3", "C4", "E4", "A4")), ("chart", 0, ("E2", "B3", "E4", "G#4", "B4"))],
    "V18": [("", 0, ("D2", "A3", "D4", "E4", "A4")), ("so", 0, ("B1", "B3", "D4", "F#4", "B4")),
            ("he", 2, ("G2", "B3", "D4", "E4", "B4")), ("and", 2, ("D2", "A3", "D4", "F#4", "A4")),
            ("he", 5, ("A1", "A3", "C#4", "E4", "A4")), ("so", 1, ("G2", "B3", "D4", "E4", "A4")),
            ("some", 0, ("D2", "A3", "D4", "F#4", "B4")), ("tell", 0, ("D2", "A3", "D4", "F#4", "A4"))],
    "V19": [("", 0, ("D2", "A3", "D4", "F4", "A4")), ("nell", 0, ("F2", "A3", "C4", "F4", "A4")),
            ("then", 0, ("A#1", "A#3", "D4", "F4", "A4")), ("so", 1, ("G1", "A#3", "D4", "G4", "A#4")),
            ("ran", 0, ("A1", "A3", "C#4", "E4", "G4")), ("never", 0, ("A#1", "A#3", "D4", "F4", "A4")),
            ("tell", 0, ("D2", "A3", "D4", "F#4", "A4"))],
    "V21": [("", 0, ("A1", "A3", "C4", "E4", "A4")), ("terrific", 0, ("F2", "A3", "C4", "F4", "A4")),
            ("egregious", 0, ("D2", "A3", "D4", "F4", "A4")), ("sophisticated", 0, ("E2", "B3", "E4", "G#4", "B4")),
            ("which", 0, ("F2", "C4", "F4", "A4", "C5")), ("make", 0, ("C2", "E4", "G4", "C5", "E5"))],
    "V48": [("", 0, ("D2", "A3", "D4", "F4", "A4")), ("it", 1, ("A#1", "A#3", "D4", "F4", "A4")),
            ("but", 0, ("G1", "A#3", "D4", "G4", "A#4")), ("so", 0, ("A1", "A3", "C#4", "E4", "A4")),
            ("and", 1, ("F2", "A3", "C4", "F4", "A4")), ("there", 1, ("A#1", "A#3", "D4", "F4", "A#4")),
            ("open", 0, ("D2", "A3", "D4", "F#4", "A4"))],
    "V45": [("", 0, ("E2", "B3", "E4", "G4", "B4")), ("nobody", 0, ("C2", "C4", "E4", "G4", "B4")),
            ("cross", 1, ("A1", "A3", "C4", "E4", "A4")), ("inside", 0, ("B1", "B3", "D4", "F#4", "B4")),
            ("so", 0, ("G2", "B3", "D4", "G4", "B4")), ("this", 0, ("E2", "B3", "E4", "G#4", "B4"))],
    "V46": [("", 0, ("D2", "A3", "D4", "F4", "A4")), ("when", 0, ("A#1", "A#3", "D4", "F4", "A4")),
            ("a", 0, ("G1", "A#3", "D4", "G4", "A#4")), ("but", 0, ("A1", "A3", "C#4", "E4", "A4")),
            ("the", 3, ("F2", "A3", "C4", "F4", "A4")), ("open", 0, ("D2", "A3", "D4", "F#4", "A4"))],
}
# Seconds between the plucked notes of each card's figure.
STEPS = {"V46": 0.29, "V16": 0.3, "V17": 0.273, "V18": 0.4, "V19": 0.55, "V21": 0.25, "V48": 0.55, "V45": 0.4}


# V19's blinks, on the words and frames of the card's `layout.py`: the lighthouse's ring, the lantern's click.
TOWER = [("empty", 0, (2,)), ("blinked", 0, (0, 11)), ("fun", 0, (4,)), ("blinked", 1, (2, 13)), ("so", 0, (0, 10, 20)),
         ("faster", 0, (-4, 6, 14)), ("faster", 1, (-4, 3, 9, 15, 21)), ("tide", 0, (0, 20)), ("ran", 0, (4, 22, 40)),
         ("lantern", 0, (-2, 16)), ("sank", 0, (4,)), ("under", 0, (8,)), ("waves", 0, (2, 20)),
         ("warning", 0, (-2, 12)), ("moody", 0, (4,))]
LANTERN = [("the", 0, (0,)), ("flashed", 0, (2,)), ("flashed", 1, (0, 11)), ("flashed", 2, (-2, 7, 16))]


def countdown(word: str) -> list[tuple]:
    """V21's "3, 2, 1" before an answer, on the frames of the card's `layout.py`, and the hit the answer lands on."""
    ticks = [("tick", word, 0, off, gain) for off, gain in ((-36, -5), (-25, -3), (-14, -1))]
    return [*ticks, ("hit", word, 0, -3, -9), ("bell", word, 0, -3, -14)]


def draws(word: str, nth: int, first: int, count: int, apart: int, gain: float = -12) -> list[tuple]:
    """A marker stroke for each of a run of lines or arrows."""
    return [("stroke", word, nth, first + i * apart, gain) for i in range(count)]


CUES = {
    # V46: the phone's playback, a pop at the ear, a stroke for each way in, the eraser, and two matching tones.
    "V46": [("playback", "recorded", 0, 0, -9), ("pop", "two", 0, 0, -8), ("stroke", "air", 0, -2, -9),
            ("stroke", "bones", 0, -2, -9), ("whoosh", "microphone", 0, -6, -12), ("stroke", "only", 0, 0, -9),
            ("write", "depth", 0, -4, -8), ("whoosh", "friends", 0, -8, -11), ("tick", "heard", 0, -4, -2),
            ("playback", "strange", 1, -4, -13), ("tone", "close", 0, -2, -10), ("tone", "close", 0, 8, -10),
            ("bell", "moody", 0, -3, -11)],
    # V45: a pin for each find, a string for each line drawn to it, the locker, the note, and the train.
    "V45": [("stamp", "ticket", 0, -4, -9), ("stamp", "key", 0, -4, -9), ("stamp", "map", 0, -4, -9),
            ("whoosh", "nobody", 0, -3, -11), ("p0", "nobody", 0, 2, -12), ("p1", "drops", 0, 0, -12),
            ("p2", "accident", 0, 0, -12), ("stamp", "wall", 0, -6, -11), ("switch", "opens", 0, -2, -3),
            ("hit", "opens", 0, 0, -12), ("stamp", "note", 0, -4, -10), ("shimmer", "whales", 0, -6, -12),
            ("switch", "saturday", 0, -2, -4), ("splash", "train", 1, 10, -12), ("water", "train", 1, 14, -3),
            ("bell", "moody", 0, -3, -11)],
    # V48: the giant's weight, the candle, and three steps down from heavy to tiny before the mouse.
    "V48": [("rumble", "giant", 0, 8, -15), ("hit", "ears", 0, -4, -12), ("whoosh", "raised", 0, 4, -12),
            ("hit", "raised", 0, 14, -8), ("switch", "pulled", 0, -2, -6), ("rumble", "only", 0, -3, -10),
            ("grow", "only", 0, -3, -8), ("whoosh", "lifted", 0, 6, -11), ("bell", "lifted", 0, 14, -12),
            ("shrink", "shrink", 0, -6, -10), ("hit", "door", 0, 0, -9), ("hit", "bed", 0, 0, -15),
            ("tick", "otto", 1, 10, -2), ("squeak", "mouse", 0, 2, -9), ("squeak", "washing", 0, 6, -15),
            ("bell", "goodnight", 0, -3, -13), ("bell", "moody", 0, -3, -11)],
    "V16": [("write", "why", 0, 0, -8), ("write", "but", 0, 8, -8), ("tick", "sunset", 0, 4, -2), ("tick", "red", 0, 6, -2),
            ("bell", "sunlight", 0, 0, -12), ("tick", "sunlight", 0, 0, 0), *draws("every", 0, -4, 3, 6),
            ("write", "air", 0, -2, -12), *draws("scatters", 0, -2, 5, 6, -13), ("stroke", "red", 1, -4, -10),
            ("shimmer", "reaches", 0, -6, -14), *draws("reaches", 0, -4, 4, 7, -13), ("write", "all", 0, -6, -10),
            ("whoosh", "sunset", 1, -4, -9), ("tick", "sunset", 1, 16, 0), ("stroke", "light", 0, 0, -10),
            ("write", "much", 0, -2, -12), *draws("blue", 3, -4, 5, 7, -13), ("stroke", "red", 2, -4, -10),
            ("shimmer", "red", 2, 6, -14), ("whoosh", "same", 0, -6, -10), ("write", "same", 0, 4, -8),
            ("write", "longer", 0, -2, -9), ("write", "draw", 0, -2, -10), ("write", "moody", 0, -10, -8),
            ("stroke", "tools", 0, 4, -8), ("bell", "tools", 0, 6, -12)],
    "V17": [("hit", "on", 0, 0, -12), ("whoosh", "mercury", 0, -8, -12), ("p0", "mercury", 0, 0, -8),
            ("p1", "venus", 0, 0, -8), ("p2", "earth", 0, 0, -8), ("p3", "mars", 0, 0, -8),
            ("tick", "mercury", 0, 14, -4), ("tick", "venus", 0, 14, -4), ("tick", "earth", 0, 14, -4),
            ("tick", "mars", 0, 14, -4), ("whoosh", "so", 0, -6, -11), ("p1", "venus", 1, 0, -8),
            ("whoosh", "turn", 0, -4, -14), ("p0", "takes", 0, 0, -9), ("hit", "eighteen", 0, -6, -12),
            ("p3", "eighteen", 0, 8, -8), ("whoosh", "chart", 0, -6, -12), ("bell", "chart", 0, -2, -12),
            ("tick", "dot", 0, 0, 0)],
    "V18": [("jump", "wanted", 0, 0, -10), ("jump", "jumped", 0, 0, -10), ("whoosh", "so", 0, -8, -12),
            ("jump", "climbed", 0, -4, -10), ("jump", "jumped", 1, -2, -9), ("fall", "fell", 0, -6, -9), ("whoosh", "fell", 0, 8, -14),
            ("hit", "fell", 0, 18, -12), ("whoosh", "he", 4, -14, -12), ("jump", "landed", 0, 0, -12),
            ("bell", "there", 0, 0, -14), ("splash", "broke", 0, 0, -5), ("shimmer", "came", 0, -4, -9),
            ("bell", "some", 0, 0, -14), ("bell", "tell", 0, -2, -12), ("tick", "dot", 0, 0, 0)],
    "V19": [*[("blink", word, nth, f, -16 if word == "faster" else -13) for word, nth, frames in TOWER for f in frames],
            *[("switch", word, nth, f, -8) for word, nth, frames in LANTERN for f in frames],
            ("hit", "stopped", 0, 0, -14), ("whoosh", "turned", 0, -3, -12), ("hit", "closing", 0, 0, -10),
            ("splash", "ran", 0, -3, -12), ("splash", "sank", 0, 0, -6), ("hit", "warning", 0, 0, -9)],
    "V21": [("hit", "these", 0, 0, -12), ("hit", "these", 0, 7, -12), ("hit", "these", 0, 14, -10),
            ("whoosh", "opposite", 0, -3, -10), *[("hit", w, 0, -4, -13) for w in ("terrific", "egregious", "sophisticated")],
            *countdown("terrifying"), *countdown("outstanding"), *countdown("impure"), ("whoosh", "which", 0, -4, -10),
            *[("p%d" % i, "which", 0, 4 + i * 5, -12) for i in range(3)], ("hit", "make", 0, -4, -11),
            ("bell", "moody", 0, -3, -11)],
}


def extras() -> dict[str, np.ndarray]:
    """The cards' own effects by name; `p0` to `p3` are four rising bells for bars that arrive in turn."""
    shimmer = np.zeros((round(2.2 * RATE), 2))
    for i, note in enumerate(("D5", "F#5", "A5", "D6")):
        synth.place(shimmer, synth.bell(hz(note), 1.8), 0.11 * i, 0.5)
    sounds = {"stroke": scribble(0.3), "write": scribble(1.0), "jump": glide(260, 620, 0.28, 0.3),
              "fall": glide(900, 190, 0.65, 0.3), "splash": splash(), "shimmer": shimmer}
    tap = synth.seconds(0.05)
    click = noise(0.05, 1500, 5000, 35) * np.exp(-tap / 0.006)[:, None] * 0.5
    sounds |= {"blink": synth.bell(hz("A5"), 0.5), "switch": click}
    growl = synth.seconds(3.2)
    swell = np.sin(np.pi * np.minimum(growl / 3.2, 1)) ** 2
    rumble = (noise(3.2, 30, 160, 38) + synth.stereo(synth.sine(46 + 5 * growl, growl)) * 0.6) * swell[:, None]
    sounds |= {"rumble": rumble, "grow": glide(70, 150, 1.4, 0.3), "shrink": glide(260, 1100, 2.6, 0.25),
               "squeak": np.concatenate([glide(2100, 2900, 0.09, 0.3), glide(2400, 3200, 0.11, 0.3)])}
    phone = np.concatenate([glide(880, 880, 0.09, 0.25), glide(1320, 1320, 0.12, 0.25)])
    run = synth.seconds(2.3)
    water = noise(2.3, 250, 3000, 39) * (np.exp(-run / 2.2) * np.minimum(1, run * 6) * np.minimum(1, (2.3 - run) * 3))[:, None] * 0.6
    drops = np.random.default_rng(40)
    for i, start in enumerate(np.arange(0.35, 2.1, 0.16)):
        synth.place(water, glide(600 + 90 * (i % 4), 1300 + 110 * (i % 3), 0.05, 0.1), float(start + drops.uniform(0, 0.07)))
    sounds |= {"playback": phone, "pop": glide(520, 180, 0.07, 0.45), "tone": synth.bell(hz("E5"), 0.9), "water": water}
    sounds |= {f"p{i}": synth.bell(hz(note), 1.2) for i, note in enumerate(("E5", "G5", "B5", "D6"))}
    return sounds


def bed(card: str, length: float, at) -> np.ndarray:
    """The music: a plucked figure that starts again, on its chord, with each section, over a soft bass."""
    plucks, low, beat = (np.zeros((round(length * RATE), 2)) for _ in range(3))
    step = STEPS[card]
    starts = [at(word, nth) if word else 0.0 for word, nth, _ in SECTIONS[card]]
    for number, ((_, _, chord), start, end) in enumerate(zip(SECTIONS[card], starts, [*starts[1:], length - 1.0])):
        synth.place(low, synth.sub(hz(chord[0]), min(end - start, 2.6), 0.01, 0.4), start, 0.35)
        order = (1, 3, 2, 4, 3, 2)
        for i in range(int((end - start - 0.05) / step) + 1):
            synth.place(plucks, synth.pluck(hz(chord[order[i % 6]]), 1.1, 0.25 * (-1) ** i, 200 + i % 6),
                        start + i * step, 0.55 if i == 0 else 0.34)
            if card in ("V17", "V21"):
                synth.place(beat, synth.hat(0.018, 60 + number), start + i * step, 0.2 if i % 2 else 0.1)
        if card in ("V18", "V19", "V48"):
            for note in chord[1:4]:
                synth.place(plucks, synth.pad(hz(note), end - start + 0.5, 0.4, 0.6, 1400), start, 0.07)
    for i, note in enumerate(SECTIONS[card][-1][2]):
        synth.place(plucks, synth.pluck(hz(note), 2.0, 0.0, 300 + i), length - 1.0 + 0.02 * i, 0.4)
        # Held to the last frame, so a looping player does not run a silence into the first word.
        synth.place(plucks, synth.pad(hz(note), 1.0, 0.1, 0.1, 1800), length - 1.0, 0.14)
    music = synth.room(plucks, 0.45, 0.12) + low + beat
    if card == "V18":
        music += crickets(length) * 0.12
    if card == "V19":
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * synth.seconds(length) / 5.5) ** 2
        music += noise(length, 120, 1400, 37) * swell[:, None] * 0.06
    return music


def main() -> None:
    """Write the bed, the effects, and the cue sheet into the folder named on the command line."""
    card, folder = sys.argv[1], Path(sys.argv[3])
    said: dict[str, list[float]] = {}
    for word in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")):
        said.setdefault(word["w"].lower().strip(".,?!:;"), []).append(word["s"])
    length = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                   "-of", "csv=p=0", str(folder / "draft.mp4")],
                                  capture_output=True, text=True, check=True).stdout)

    def at(word: str, nth: int) -> float:
        return said[word][nth]

    music = bed(card, length, at)
    own = extras()
    cues = []
    if card == "V45":
        # The whale rises with no words: the music leaves it to the water.
        t = synth.seconds(length)
        out, back = at("train", 1) + 2 / 30, at("this", 0) - 0.15
        music *= (1 - np.clip((t - out + 0.3) / 0.3, 0, 1) * np.clip((back - t) / 0.3 + 1, 0, 1))[: len(music), None]
    if card == "V46":
        # The low hum of the bone path grows until the eraser takes it.
        start, stop = at("bones", 1), at("depth", 0) - 4 / 30
        t = synth.seconds(stop - start)
        level = (t / t[-1]) ** 0.7 * np.minimum(1, (t[-1] - t) / 0.08)
        own["hum"] = synth.stereo((synth.sine(98.0, t) + 0.5 * synth.sine(196.0, t)) * level) * 0.3
        cues.append({"file": "hum.wav", "at": round(start, 3), "gain": -6})
    soundfile.write(folder / "bed.flac", music / np.abs(music).max() * 0.5, RATE, subtype="PCM_16")
    for name, sound in own.items():
        synth.write(folder / f"{name}.wav", sound)
    for effect, word, nth, frames, gain in CUES[card]:
        cue = {"file": f"{effect}.wav"} if effect in own else {"effect": effect}
        lead = synth.EFFECTS[effect][1] if effect in synth.EFFECTS else 0.0
        cues.append(cue | {"at": round(max(lead, at(word, nth) + frames / 30), 3), "gain": gain})
    (folder / "cues.json").write_text(json.dumps(cues), encoding="utf-8")


if __name__ == "__main__":
    main()
