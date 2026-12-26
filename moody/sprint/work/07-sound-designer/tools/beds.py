# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Three beds a narrated story can sit on: warm, curious, and tense, each a seamless loop that leaves a voice room.

    /opt/moody-tools/bin/python beds.py

Writes `media/bed-<name>.flac` and `.json`. Every sound wraps over the loop's end into its start, and the reverb
and the filters run over three turns of which the middle one is kept, so a bed repeats without a click or a gap.
The bass stays under a voice and the figure is dipped where words are understood (around 1.5 kHz). Each is at
-20 LUFS; a mix brings the whole to its target and holds the music under the voice (`mix.py --track`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import measure
from pedalboard import HighpassFilter, PeakFilter
from synth import RATE, hz
from tracks import growl


@dataclass(frozen=True)
class Bed:
    """One bed: its tempo, a chord a bar from the bass up, the eighths of a bar that are played, and their voice."""

    bpm: int
    chords: tuple[tuple[str, str, str, str], ...]
    figure: tuple[int, ...]
    mood: str


BEDS = {
    "warm": Bed(84, (("F2", "A3", "C4", "E4"), ("C2", "G3", "C4", "E4"), ("D2", "A3", "C4", "F4"),
                     ("Bb1", "F3", "A3", "D4")), (0, 2, 3, 4, 6), "soft plucked chords and a pad, unhurried"),
    "curious": Bed(100, (("D2", "A3", "D4", "F4"), ("G2", "B3", "D4", "G4"), ("C2", "G3", "C4", "E4"),
                         ("A1", "A3", "C#4", "E4")), (0, 1, 3, 4, 6, 7), "a light syncopated figure that asks a question"),
    "tense": Bed(92, (("A1", "A3", "C4", "E4"), ("A1", "A3", "C4", "F4"), ("A1", "A3", "D4", "F4"),
                      ("E2", "G#3", "B3", "E4")), (0, 1, 2, 3, 4, 5, 6, 7), "a low steady pulse over a held bass"),
}


def make(name: str, bed: Bed) -> tuple[np.ndarray, float]:
    """One turn of the loop, eight bars, and its length in seconds."""
    beat = 60 / bed.bpm
    length = 32 * beat
    bus = np.zeros((round(length * RATE), 2))
    low = np.zeros_like(bus)

    def put(into: np.ndarray, sound: np.ndarray, at: float, gain: float) -> None:
        np.add.at(into, (round(at * RATE) + np.arange(len(sound))) % len(into), gain * sound)

    for bar in range(8):
        start = bar * 4 * beat
        root, *notes = bed.chords[bar % 4]
        put(low, synth.sub(hz(root), 4 * beat, 0.05, 0.3), start, 0.1 if name == "tense" else 0.22)
        for step in bed.figure:
            note = notes[(0, 1, 2, 1, 2, 0, 1, 2)[step] % 3]
            if name == "tense":
                put(bus, synth.pluck(hz(note) / 2, 0.45, 0.2 * (-1) ** step, 500 + step), start + step * beat / 2,
                    0.34 if step % 2 == 0 else 0.2)
                # The same pulse where a phone speaker plays it.
                put(bus, synth.pluck(hz(note) * 2, 0.3, -0.3 * (-1) ** step, 540 + step), start + step * beat / 2,
                    0.55 if step % 2 == 0 else 0.34)
                put(bus, growl(hz(root) * 2, beat * 0.4), start + step * beat / 2, 0.14 if step % 2 == 0 else 0.08)
            elif name == "curious":
                put(bus, synth.bell(hz(note) * 2, 0.9, 0.35 * (-1) ** step), start + step * beat / 2, 0.22)
            else:
                put(bus, synth.pluck(hz(note), 1.6, 0.3 * (-1) ** step, 500 + step), start + step * beat / 2, 0.4)
        for note in notes:
            put(bus, synth.pad(hz(note), 4 * beat + 0.5, 0.5, 0.6, 1100), start, 0.09 if name == "warm" else 0.05)
        for step in range(4):
            if name == "tense":
                put(low, synth.kick(0.3), start + step * beat, 0.08 if step % 2 == 0 else 0.035)
            else:
                put(bus, synth.hat(0.015, 80 + step), start + step * beat + beat / 2, 0.14)
    turns = synth.room(np.tile(bus, (3, 1)), 0.55, 0.14)
    turns = synth.filtered(turns, HighpassFilter(90), PeakFilter(cutoff_frequency_hz=1500, gain_db=-7, q=0.7))
    return turns[len(bus) : 2 * len(bus)] + low, length


def main() -> None:
    """Write the three beds and what is true of each."""
    media = Path(__file__).resolve().parent.parent / "media"
    for name, bed in BEDS.items():
        sound, length = make(name, bed)
        out = media / f"bed-{name}.flac"
        soundfile.write(out, sound / np.abs(sound).max() * 0.5, RATE, subtype="PCM_16")
        gain = -20.0 - measure(out)[0]
        soundfile.write(out, sound / np.abs(sound).max() * 0.5 * 10 ** (gain / 20), RATE, subtype="PCM_16")
        lufs, peak = measure(out)
        kept = soundfile.read(out, always_2d=True)[0].mean(axis=1)
        power = np.abs(np.fft.rfft(kept)) ** 2
        freq = np.fft.rfftfreq(len(kept), 1 / RATE)
        share = float(power[(freq >= 300) & (freq < 3000)].sum() / power.sum())
        above = float(power[freq >= 200].sum() / power.sum())
        record = {"bed": name, "mood": bed.mood, "bpm": bed.bpm, "seconds": round(length, 3), "loops": True,
                  "lufs": lufs, "true_peak_dbtp": peak, "share_300_to_3000_hz": round(share, 2), "share_above_200_hz": round(above, 2),
                  "credits": ["Synthesized for this sprint by the Sound designer (tools/beds.py)"],
                  "use": f"mix.py --video draft.mp4 --track media/bed-{name}.flac --voice voice.wav --out final.mp4; "
                         "repeat the file end to end for a film longer than the loop"}
        (media / f"bed-{name}.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        seam = float(np.abs(kept[0] - kept[-1]))
        print(f"{name}: {length:.2f} s, {lufs} LUFS, {peak} dBTP, {share:.0%} in 300-3000 Hz, {above:.0%} above 200 Hz, seam step {seam:.4f}, "
              f"largest step {np.abs(np.diff(kept)).max():.4f}")


if __name__ == "__main__":
    main()
