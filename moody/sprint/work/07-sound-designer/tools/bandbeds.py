# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds on recorded instruments for V75, V87, V85, and V90, for their makers to cut to.

    /opt/moody-tools/bin/python bandbeds.py [card ...]

Every note is a sample from the MuseScore General set (MIT) played by the factory's `band.py`, and the few
knocks and swishes are Sonic Pi's samples (CC0). `factory/tools/setup.sh` puts both on a machine; `band.py` is read
from this checkout, or else from the factory's branch, so that there is one copy of it. What is under 55 Hz is cut, since no phone plays it and it takes the headroom of what one does. Field recordings are not
used: their host is outside this environment's network. The surf is the soundfont's own seashore sample.

Each card writes `media/<card>-bed.flac` and `.json`. The `turns` are the seconds a picture can cut to. V75 has
two, `-bed` at its old length and `-bed-invite` with room for the invitation. Every longer bed ends the same way: the story lands, the music thins for the line that invites the viewer (`invite`), and a chord
marks `end_line`, where moody.tools is said. The band runs at 60 beats a minute, so a beat is a second.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MEDIA = HERE.parent / "media"
FACTORY = ROOT / "moody" / "sprint" / "factory" / "tools"
if not (FACTORY / "band.py").exists():
    FACTORY = Path(tempfile.mkdtemp())
    (FACTORY / "band.py").write_bytes(subprocess.run(
        ["git", "-C", str(ROOT), "show", "origin/claude/epic-wozniak-o4tvfa:moody/sprint/factory/tools/band.py"],
        check=True, capture_output=True).stdout)
sys.path[:0] = [str(FACTORY), str(HERE)]

import band  # noqa: E402
from mix import master  # noqa: E402

band.INSTRUMENTS["seashore"] = 122

Knocks = list[tuple[np.ndarray, float, float]]
Bed = tuple[int, dict, np.ndarray, Knocks]


def players(seed: int, room: float = 0.35) -> band.Band:
    """A band whose beats are seconds."""
    return band.Band(bpm=60, seed=seed, room=room)


def run(start: float, step: float, length: float, pitches: str, strength: float, rise: float = 0.0) -> list[band.Note]:
    """Notes one after another, `step` apart, each `rise` stronger than the one before."""
    return [(start + i * step, length, pitch, strength + rise * i) for i, pitch in enumerate(pitches.split())]


def ending(b: band.Band, invite: float, end: float, seconds: float, chords: tuple[str, str]) -> None:
    """A quiet bed under the invitation and a rolled chord on the last line."""
    under, last = (c.split() for c in chords)
    b.play("strings", [(invite, end - invite, under, 0.22)], gain=-9, swell=0.2)
    b.play("piano", [(invite, 1.4, under[0], 0.35), (invite + 1.5, 1.2, under[-1], 0.25)], gain=-5)
    b.play("piano", [(end, seconds - end - 0.2, last, 0.6)], gain=-2)
    b.play("harp", [(end, seconds - end - 0.2, last, 0.45)], gain=-6, pan=0.3)
    b.play("celesta", [(end + 0.5, 1.5, last[-1], 0.35)], gain=-6, pan=-0.2)


def crabs(invitation: bool = False) -> Bed:
    """V75: a cramped crab, a bucket, one hop for each shell, each a step higher, and at last somebody smaller.

    Played small, on clarinet, pizzicato, woodblock, marimba, and a bass. The turns are those the film was asked to
    cut to, and the bed is 20 seconds. With `invitation` it is 24: the same up to the smallest shell, then room for
    the line that invites the viewer before the last one.
    """
    end, seconds = (21.0, 24) if invitation else (18.0, 20)
    turns = {"cramped": 0.0, "bucket": 3.0, "big_moves_in": 5.0, "hops": [7.5, 8.9, 10.3, 11.7, 13.1],
             "smallest_left": 14.8, "somebody_smaller": 16.0, **({"invite": 17.8} if invitation else {}), "end_line": end}
    b = players(75)
    b.play("seashore", [(0, 9, "C4", 0.5), (8.5, 9.5, "C4", 0.4), (17.5, seconds - 17.6, "C4", 0.3)], gain=-14)
    b.play("clarinet", run(0.0, 0.55, 0.3, "D4 C#4 D4 C#4 D4", 0.45), pan=-0.2)
    b.play("pizzicato", run(0.0, 0.55, 0.3, "D3 A2 D3 A2 D3", 0.45), gain=-2)
    b.play("pizzicato", [(turns["bucket"], 1.0, ["G2", "D3", "G3"], 0.95)], gain=3)
    b.play("upright bass", [(turns["bucket"], 1.2, "G1", 0.85)])
    b.drums([(turns["bucket"], "low woodblock", 0.9)], lay=0)
    b.play("pizzicato", run(3.9, 0.1, 0.1, "G3 A3 G3 A3 B3 A3 B3 C4 B3 C4", 0.3, 0.02), pan=-0.5)
    b.play("clarinet", [(turns["big_moves_in"], 0.5, "G3", 0.5), (turns["big_moves_in"] + 0.55, 1.1, "C4", 0.55)], swell=0.4)
    b.play("pizzicato", [(5.6, 1.8, ["C3", "G3", "E4"], 0.65)], pan=-0.2)
    b.play("upright bass", [(5.6, 1.4, "C2", 0.6)])
    for i, (at, note, root) in enumerate(zip(turns["hops"], "C5 D5 E5 G5 A5".split(), "C2 D2 E2 G2 A2".split())):
        pan = -0.6 + 0.3 * i
        b.drums([(at - 0.55 + 0.1 * k, "high woodblock", 0.2 + 0.03 * k) for k in range(5)], gain=-4)
        b.play("marimba", [(at, 0.8, note, 0.75)], pan=pan, gain=1)
        b.play("clarinet", [(at + 0.12, 0.55, note, 0.35)], pan=pan, gain=-5, swell=0.3)
        b.play("pizzicato", [(at + 0.7, 0.3, root.replace("2", "3"), 0.4)], pan=pan, gain=-3)
        b.play("upright bass", [(at, 0.9, root, 0.55)])
    b.play("clarinet", [(13.7, 0.55, "E4", 0.3), (14.25, 0.55, "C4", 0.3), (turns["smallest_left"], 1.0, "A3", 0.35)], swell=0.4)
    b.drums([(15.5 + 0.08 * k, "high woodblock", 0.2) for k in range(6)], gain=-6)
    b.play("marimba", [(16.3, 0.6, "C6", 0.5), (16.62, 0.8, "E6", 0.4)], pan=0.5)
    b.play("clarinet", [(17.0, end - 17.0, "G4", 0.25)], swell=0.3, gain=-6)
    if invitation:
        b.play("pizzicato", [(17.8, 1.0, ["F3", "A3"], 0.3), (19.4, 1.0, ["G3", "B3"], 0.3)], gain=-6)
    b.play("pizzicato", [(end, 1.6, ["C3", "G3", "E4", "C5"], 0.6)])
    b.play("clarinet", [(end + 0.15, seconds - end - 0.4, "E5", 0.4)], swell=0.4, gain=-4)
    b.play("upright bass", [(end, 1.6, "C2", 0.55)])
    knocks = [(band.hit("perc_impact1", 0.7, 0.6), turns["bucket"], -14),
              *((band.hit("perc_snap", 1.4 + 0.1 * i, 0.15), at - 0.03, -18) for i, at in enumerate(turns["hops"]))]
    return seconds, turns, b.render(seconds), knocks


def dragon() -> Bed:
    """V87: three breaths, each larger, a knight who comes closer, and one small breath after which nothing moves."""
    turns = {"breath_1": 0.0, "candles_1": 1.2, "knight_small": 3.2, "breath_2": 5.0, "candles_2": 6.3, "breath_3": 9.2,
             "candles_3": 10.8, "sword_down": 13.0, "visor_up": 14.3, "small_breath": 15.8, "out": 16.5,
             "invite": 19.0, "end_line": 22.0}
    b = players(87, 0.4)
    breaths = ((turns["breath_1"], 1.2, ["D3", "A3"], 0.45), (turns["breath_2"], 1.3, ["D2", "D3", "A3", "F4"], 0.65),
               (turns["breath_3"], 1.6, ["D2", "A2", "D3", "F3", "A3", "D4"], 0.9))
    for size, (at, length, chord, strength) in enumerate(breaths):
        b.play("french horn", [(at, length, chord[-2:], strength)], swell=0.6, gain=-2)
        b.play("timpani", [(at + 0.12 * i, 0.2, "D2", strength * (0.3 + 0.1 * i)) for i in range(int(length / 0.12))], gain=-7)
        if size:
            b.play("trombone", [(at, length, chord[:-2], strength)], swell=0.5, gain=-4)
        if size == 2:
            b.play("brass", [(at + 0.2, 1.4, ["D4", "F4", "A4"], 0.8)], swell=0.4, gain=-5)
            b.drums([(at + length, "crash", 0.7)], kit="orchestra", gain=-8)
    for at, pitches in ((turns["candles_1"], "D5 F5 A5"), (turns["candles_2"], "D5 F5 A5 D6"), (turns["candles_3"], "D5 F5 A5 D6 F6 A6")):
        b.play("celesta", run(at, 0.14, 0.8, pitches, 0.45, 0.04), pan=0.3)
        b.play("harp", run(at, 0.14, 1.0, pitches, 0.35, 0.04), pan=-0.3, gain=-5)
    for start in (2.4, 7.4):
        b.play("pizzicato", [(start + 0.5 * i, 0.3, n, 0.35) for i, n in enumerate("D2 F3 F3".split())], gain=-3)
    b.play("oboe", [(3.2, 0.5, "A4", 0.35), (3.75, 0.9, "D5", 0.4)], pan=0.4, gain=-4, swell=0.3)
    b.play("bassoon", [(8.0, 0.45, "F3", 0.5), (8.5, 0.6, "C#3", 0.5)], pan=-0.3)
    b.play("strings", [(11.2, 4.6, ["D3", "A3"], 0.2)], swell=0.3, gain=-8)
    b.play("flute", [(turns["sword_down"], 1.2, "A4", 0.4), (turns["visor_up"], 0.6, "B4", 0.4), (14.95, 0.8, "D5", 0.4)],
           pan=0.2, swell=0.3)
    b.play("celesta", [(turns["out"], 1.8, "A5", 0.3)], gain=-3)
    b.play("strings", [(17.0, 1.9, ["D3", "F#3", "A3"], 0.3)], swell=0.4, gain=-6)
    b.play("flute", [(17.3, 0.5, "F#5", 0.4), (17.85, 1.0, "A5", 0.35)], swell=0.3)
    ending(b, turns["invite"], turns["end_line"], 25.0, ("G3 B3 D4", "D3 A3 F#4 D5"))
    knocks = [(band.hit("perc_swash", p, 1.2), at, g) for p, at, g in
              ((0.6, turns["breath_1"], -16), (0.5, turns["breath_2"], -13), (0.4, turns["breath_3"], -10))]
    knocks += [(band.hit("perc_snap2", 1.0, 0.2), turns["visor_up"] - 0.05, -18),
               (band.hit("perc_swoosh", 1.8, 0.35), turns["small_breath"], -22)]
    return 25, turns, b.render(25), knocks


def starlings() -> Bed:
    """V85: a flock that folds over itself, one bird and the seven it watches, and a falcon."""
    turns = {"flock_folds": 0.0, "who_leads": 3.0, "one_bird": 6.0, "seven": [7.4, 7.8, 8.2, 8.6, 9.0, 9.4, 9.8],
             "they_turn": 10.6, "falcon": 12.6, "wave": 14.0, "whole_again": 16.6, "invite": 18.5, "end_line": 21.5}
    b = players(85, 0.45)
    shapes = ("A2 E3 A3 C4 E4 C4", "F2 C3 F3 A3 C4 A3", "C3 G3 C4 E4 G4 E4", "G2 D3 G3 B3 D4 B3")
    for i, at in enumerate((0.0, 1.5, 3.0, 4.5)):
        b.play("harp", run(at, 0.25, 0.9, shapes[i], 0.4, 0.02), pan=-0.4 + 0.25 * i)
    b.play("slow strings", [(0, 3, ["A3", "E4", "C5"], 0.45), (3, 3, ["G3", "E4", "B4"], 0.4)], swell=0.4)
    b.play("cello", [(0, 3, "A2", 0.45), (3, 3, "E2", 0.4)], swell=0.3, pan=-0.3)
    b.play("strings", [(6, 4.6, ["A3", "E4"], 0.18)], gain=-9)
    for i, (at, note) in enumerate(zip(turns["seven"], "A4 C5 D5 E5 G5 A5 C6".split())):
        pan = -0.6 + 0.2 * i
        b.play("kalimba", [(at, 0.9, note, 0.55)], pan=pan)
        b.play("pizzicato", [(at, 0.3, note, 0.3)], pan=pan, gain=-6)
    b.play("clarinet", [(turns["they_turn"], 0.6, "E4", 0.45), (11.2, 1.3, "A4", 0.4)], swell=0.4)
    b.play("tremolo strings", [(11.4, 2.6, ["E3", "F3"], 0.6)], swell=0.6)
    b.play("contrabass", [(turns["falcon"], 1.4, "E1", 0.7)])
    b.play("timpani", [(turns["falcon"], 1.0, "E2", 0.7)], gain=-4)
    b.play("french horn", [(turns["falcon"], 1.2, ["B3", "F4"], 0.6)], swell=0.5, gain=-3)
    wave = "A3 C4 E4 G4 A4 C5 E5 G5 A5 C6 E6".split()
    for i, note in enumerate(wave):
        b.play("harp", [(turns["wave"] + 0.2 * i, 0.9, note, 0.55)], pan=-0.8 + 0.16 * i)
        b.play("marimba", [(turns["wave"] + 0.2 * i + 0.05, 0.4, note, 0.3)], pan=-0.8 + 0.16 * i, gain=-6)
    b.play("slow strings", [(turns["whole_again"], 1.9, ["C3", "G3", "E4", "C5"], 0.45)], swell=0.4)
    ending(b, turns["invite"], turns["end_line"], 24.0, ("F3 A3 C4", "A2 E3 C#4 A4"))
    knocks = [(band.hit("perc_swoosh", 0.55, 1.6), turns["falcon"] - 0.25, -9)]
    return 24, turns, b.render(24), knocks


def alarm() -> Bed:
    """V90: a clock holds its own hand back, three jerks each another way, the ring, and it is Sunday."""
    turns = {"wrestling": 0.0, "jerks": [4.0, 7.0, 10.0], "slips": 13.0, "ring": 13.4, "one_eye": 15.6,
             "sunday": 17.2, "invite": 19.0, "end_line": 22.0}
    b = players(90)
    b.drums([(0.5 * i, "high woodblock" if i % 2 == 0 else "low woodblock", 0.3) for i in range(26)], gain=-8, lay=0)
    lullaby = ((0.0, "E5"), (1.0, "G5"), (2.0, "D5"), (3.0, "C5"), (5.0, "E5"), (6.0, "A5"), (8.0, "D5"), (9.0, "G5"),
               (11.0, "F5"), (12.0, "B4"))
    b.play("music box", [(at, 1.1, note, 0.4) for at, note in lullaby], gain=-2)
    b.play("strings", [(0, 4, ["C3", "G3"], 0.2), (4, 3, ["D3", "A3"], 0.28), (7, 3, ["E3", "B3"], 0.36),
                       (10, 3.2, ["F#3", "C4"], 0.48)], swell=0.3, gain=-6)
    first, second, third = turns["jerks"]
    b.play("pizzicato", run(first, 0.16, 0.2, "G2 C3 G3", 0.55, 0.08))
    b.play("trombone", [(second, 0.8, "B2", 0.5), (second + 0.45, 0.5, "A#2", 0.55)], swell=0.5, gain=-3)
    b.play("xylophone", run(third, 0.09, 0.15, "C5 D5 D#5 E5 F5 F#5 G5", 0.35, 0.05), pan=0.2)
    b.play("timpani", [(turns["slips"], 0.8, "G2", 0.75)], gain=-4)
    b.play("tubular bells", [(turns["ring"] + 0.11 * i, 0.12, "E5" if i % 2 else "C#5", 0.6) for i in range(17)], gain=-4)
    b.play("celesta", [(turns["ring"] + 0.11 * i, 0.1, "B5" if i % 2 else "G#5", 0.5) for i in range(17)], gain=-6)
    b.play("oboe", [(turns["one_eye"], 0.45, "G4", 0.35), (turns["one_eye"] + 0.5, 0.9, "F4", 0.3)], swell=0.3, gain=-3)
    b.play("piano", [(turns["sunday"], 1.7, ["F3", "A3", "E4"], 0.4)])
    b.play("music box", run(turns["sunday"] + 0.1, 0.45, 1.0, "A5 G5 E5", 0.35), gain=-2)
    ending(b, turns["invite"], turns["end_line"], 25.0, ("F3 A3 C4", "C3 G3 E4 C5"))
    knocks = [(band.hit("perc_snap", 0.8, 0.2), turns["slips"] - 0.02, -14)]
    return 25, turns, b.render(25), knocks


CARDS: dict[str, tuple[str, Callable[[], Bed]]] = {
    "V75": ("Everybody moves up", crabs), "V75-invite": ("Everybody moves up", lambda: crabs(invitation=True)),
    "V87": ("The dragon's birthday", dragon),
    "V85": ("Seven neighbors", starlings), "V90": ("One minute to seven", alarm),
}


def main() -> None:
    """Write the beds named on the command line, or all of them."""
    for card in sys.argv[1:] or CARDS:
        title, make = CARDS[card]
        seconds, turns, music, knocks = make()
        out = music.copy()
        for sound, at, gain in knocks:
            band.place(out, sound, at, gain)
        out = sosfilt(butter(4, 55, "highpass", fs=band.RATE, output="sos"), out, axis=0)
        ends = round(0.4 * band.RATE)
        out[-ends:] *= np.linspace(1, 0, ends)[:, None]
        name = card.replace("-invite", "-bed-invite") if "-" in card else f"{card}-bed"
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            soundfile.write(premix, out, band.RATE, subtype="FLOAT")
            lufs, peak = master(premix, MEDIA / f"{name}.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card.removesuffix("-invite"), "title": title, "seconds": seconds, "turns": turns, "lufs": lufs, "true_peak_dbtp": peak,
                 "credits": ["Instruments: MuseScore General soundfont (MIT)", "Knocks and swishes: Sonic Pi samples (CC0)",
                             "Music: written and played from code by the Sound designer"],
                 "remake": f"/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/bandbeds.py {card}"}
        (MEDIA / f"{name}.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(f"{card} bed: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
