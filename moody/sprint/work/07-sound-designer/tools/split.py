# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The final sound of a split-chat card, V31, V35 to V42, and V54: the draft's voice and effects on their times, over a bed.

    /opt/moody-tools/bin/python split.py CARD SOUND.py DRAFT.mp4 OUT.mp4

`SOUND.py` is the demo maker's script, read from their branch: it speaks the card's lines and makes the effects,
which are placed here at the times and levels of the card's ad, `src/ads/<card>.ts`. The bed is new: a plucked
figure at 96 beats a minute with a bass and a kick, loud enough to carry the stretches where nobody speaks, and
landing on a held chord with three bells on the end card. V35 and V37 go round in A minor and V31, V41, V42, and V54 in C; V36 starts there for
the first project and turns to C where the second one opens. Some cards bring their own music. V39's and V58's is the synth the film
shows being played, note for note with the keys that light, so the maker's track is kept and only given a room.
V40's picture follows the drums of one of the Sound designer's tracks, so that stretch of it is the music.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from synth import RATE, hz

# V40's song, the Sound designer's "Weight", and the second of it on which the demo maker's ad starts.
TRACK, SONG = Path(__file__).parent.parent / "media" / "V04-track.flac", 9.8
AM, F, C, G = ("A2", "A3", "C4", "E4"), ("F2", "A3", "C4", "F4"), ("C2", "G3", "C4", "E4"), ("G2", "G3", "B3", "D4")


@dataclass(frozen=True)
class Card:
    """What differs between the cards.

    `effects` are (effect, seconds, gain in dB[, seconds it is cut at]) as the card's ad lists them, `chords`
    one a bar, and `end` the second the end card lands. A card with no chords keeps the maker's music.
    """

    length: float
    end: float
    chords: tuple[tuple[str, str, str, str], ...]
    effects: tuple[tuple, ...]


CARDS = {
    "V35": Card(18.4, 14.6, (AM, F, C, G), (
        ("flip", 0.6, -16), ("flip", 1.3, -16), ("typing", 0.1, -24, 1.8), ("send", 1.95, -14), ("card_up", 2.35, -10),
        ("hover_tick", 3.45, -10), ("flip", 3.4, -13), ("hover_tick", 4.65, -10), ("flip", 4.6, -13),
        ("hover_tick", 5.95, -10), ("flip", 5.9, -13), ("click", 7.6, -9), ("flip", 7.4, -13), ("click", 8.6, -8),
        ("burn", 10.3, -11), ("boom_logo", 14.6, -10), ("click", 16.7, -11))),
    "V36": Card(15.6, 12.0, (AM, C, F, G, C), (
        ("typing", 0.1, -24, 1.05), ("send", 1.2, -14), ("hover_tick", 1.6, -12), ("flip", 2.8, -10),
        ("card_up", 3.1, -12), ("typing", 3.4, -24, 1.7), ("send", 5.15, -14), ("card_up", 5.9, -11),
        ("burn", 8.7, -11), ("boom_logo", 12.0, -10), ("click", 14.1, -11))),
    "V37": Card(16.3, 12.6, (AM, F, C, G), (
        ("flip", 0.15, -15), ("flip", 0.43, -15), ("flip", 0.71, -15), ("flip", 0.99, -15), ("click", 2.05, -9),
        ("typing", 2.6, -24, 1.3), ("send", 3.95, -14), ("card_up", 4.15, -11), ("typing", 5.4, -24, 1.2),
        ("send", 6.65, -14), ("burn", 6.85, -18), ("typing", 8.3, -24, 0.9), ("send", 9.25, -14), ("flip", 9.45, -10),
        ("boom_logo", 12.6, -10), ("click", 14.9, -11))),
    "V38": Card(15.0, 11.7, (C, G, AM, F), (
        ("boom_logo", 0.0, -15), ("click", 4.9, -9), ("click", 5.6, -9), ("send", 5.6, -9), ("flip", 5.6, -11),
        ("boom_logo", 11.7, -12))),
    "V40": Card(18.6, 16.1, (), (
        ("typing", 4.5, -28, 0.9), ("send", 5.45, -20), ("card_up", 6.0, -18), ("typing", 8.2, -28, 1.3),
        ("send", 9.55, -20), ("flip", 11.5, -14), ("click", 17.6, -11))),
    "V41": Card(19.0, 15.3, (C, G, AM, F), (
        ("typing", 0.1, -27, 1.8), ("click", 1.9, -16), ("click", 2.5, -16), ("click", 3.1, -16), ("click", 3.5, -16),
        ("click", 4.7, -16), ("click", 5.6, -16), ("typing", 7.6, -24, 1.2), ("send", 8.85, -14), ("flip", 9.0, -12),
        ("typing", 9.8, -24, 1.1), ("send", 10.95, -14), ("card_up", 11.1, -12), ("typing", 12.2, -24, 1.3),
        ("send", 13.55, -14), ("flip", 13.7, -12), ("boom_logo", 15.3, -10), ("click", 17.6, -11))),
    "V42": Card(16.4, 13.7, (C, G, AM, F), (
        ("typing", 2.5, -24, 0.7), ("send", 3.25, -14), ("card_up", 3.6, -12), ("typing", 5.1, -24, 1.0),
        ("send", 6.15, -14), ("flip", 6.5, -10), ("typing", 8.3, -24, 1.1), ("send", 9.45, -14),
        ("card_up", 9.8, -12), ("coin", 10.9, -10), ("boom_logo", 13.7, -10), ("click", 15.6, -11))),
    "V54": Card(16.2, 13.2, (C, G, AM, F), (
        ("boom_logo", 0.0, -15), ("typing", 3.0, -24, 1.3), ("send", 4.35, -14), ("flip", 4.9, -8),
        ("typing", 5.9, -24, 1.6), ("send", 7.55, -14), ("card_up", 8.0, -10), ("card_up", 8.7, -12),
        ("click", 11.4, -8), ("flip", 11.45, -9), ("card_up", 12.7, -11), ("boom_logo", 13.2, -11))),
    "V31": Card(16.6, 14.6, (C, G, AM, F), (
        ("boom_logo", 0.0, -15), ("card_up", 0.5, -12), ("flip", 2.0, -10), ("card_up", 3.25, -11),
        ("card_up", 6.05, -11), ("card_up", 7.65, -11), ("card_up", 10.0, -11), ("click", 4.55, -9),
        ("click", 7.25, -9), ("click", 8.55, -9), ("click", 10.75, -9), ("typing", 8.7, -24, 0.8),
        ("send", 9.55, -14), ("typing", 10.5, -24, 0.75), ("send", 11.3, -14), ("burn", 11.45, -17),
        ("flip", 12.5, -9), ("boom_logo", 14.6, -11))),
    "V39": Card(18.2, 14.6, (), (
        ("typing", 5.4, -26, 1.4), ("send", 6.85, -18), ("typing", 8.5, -26, 1.2), ("send", 9.75, -18),
        ("boom_logo", 14.6, -14), ("click", 16.8, -11))),
}
# V58 is V39's chat and phrase over a new picture of the keys, so its sound is laid out the same way.
CARDS["V58"] = CARDS["V39"]


def bed(card: Card) -> np.ndarray:
    """The music under the whole film."""
    music = np.zeros((round(card.length * RATE), 2))
    beat = 60 / 96
    stop = card.end - 0.1
    for bar in range(int(stop / (4 * beat)) + 1):
        start = bar * 4 * beat
        root, *notes = card.chords[bar % len(card.chords)]
        for step in range(8):
            if start + step * beat / 2 < stop:
                synth.place(music, synth.pluck(hz(notes[(0, 1, 2, 1)[step % 4]]) * 2, 0.9, 0.3 * (-1) ** step, 600 + step),
                            start + step * beat / 2, 0.5)
        for step in range(4):
            at = start + step * beat
            if at < stop:
                synth.place(music, synth.kick(0.5), at, 0.3 if step % 2 == 0 else 0.18)
                synth.place(music, synth.hat(0.02, 70 + step), at + beat / 2, 0.35)
        held = min(4 * beat, card.end - start)
        synth.place(music, synth.sub(hz(root), held, 0.02, 0.3), start, 0.3)
        for note in notes:
            synth.place(music, synth.pad(hz(note), held + 0.3, 0.3, 0.5, 1700), start, 0.13)
    for note in ("C3", "G3", "C4", "E4", "D5"):
        synth.place(music, synth.pad(hz(note), card.length - card.end, 0.02, 0.2, 2600), card.end, 0.17)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(music, synth.bell(hz(note), 2.5), card.end + 0.4 + i * 0.25, 0.3)
    return synth.room(music, 0.4, 0.1)


def main() -> None:
    """Make the draft's voice and effects again, and mix them with the bed onto its picture."""
    name, card = sys.argv[1], CARDS[sys.argv[1]]
    script, video, out = (Path(a).resolve() for a in sys.argv[2:5])
    spoken, effects = (np.zeros((round(card.length * RATE), 2)) for _ in range(2))
    with tempfile.TemporaryDirectory() as folder:
        # V38's, V40's, V42's, V54's, and V58's script imports the Scout's `read_aloud.py` from a `scout` folder two levels above its voice folder.
        work = Path(folder) / "audio"
        work.mkdir()
        if name in ("V31", "V38", "V40", "V42", "V54", "V58"):
            (Path(folder) / "scout").mkdir()
            shown = subprocess.run(["git", "-C", str(Path(__file__).parent), "show",
                                    "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"],
                                   check=True, capture_output=True)
            (Path(folder) / "scout" / "read_aloud.py").write_bytes(shown.stdout)
        subprocess.run([sys.executable, "-I", str(script), str(work), name.lower()], check=True, capture_output=True)
        voice = synth.filtered(load(work / "voice" / "voice.wav"), synth.HighpassFilter(75))
        level = 0.6 / np.abs(voice).max()
        synth.place(spoken, voice, 0, level)
        for effect, at, gain, *cut in card.effects:
            # `coin` is the one effect the maker's script does not make: the ring the jump takes in V42.
            if effect == "coin":
                sound = np.zeros((RATE, 2))
                synth.place(sound, synth.bell(hz("B5"), 0.3), 0.0, 0.5)
                synth.place(sound, synth.bell(hz("E6"), 0.9), 0.07, 0.6)
            else:
                sound = load(work / "sfx" / f"{effect}.wav")
            if cut:
                sound = sound[: round(cut[0] * RATE)]
            synth.place(effects, sound, at, level * 10 ** (gain / 20))
        key = work / "key.wav"
        synth.write(key, spoken)
        if name == "V40":
            # The picture moves to this track from its second `SONG` on, so the same stretch has to be heard.
            song = load(TRACK)[round(SONG * RATE) :][: len(spoken)].copy()
            song[-round(0.3 * RATE) :] *= np.linspace(1, 0, round(0.3 * RATE))[:, None]
            music = under(duck(song, key, work, 0.03, 3), spoken, 9)
        elif card.chords:
            music = under(duck(bed(card), key, work, 0.025, 4), spoken, 13)
        else:
            played = synth.room(load(work / "music" / "bed.wav")[: len(spoken)], 0.5, 0.15)
            played = np.pad(played, ((0, len(spoken) - len(played)), (0, 0)))
            music = under(duck(played * level * 10 ** (-8 / 20), key, work, 0.03, 2), spoken, 10)
        rest = music + duck(effects, key, work, 0.05, 1.8)
    finish(video, out, spoken, rest, fade=0.1)


if __name__ == "__main__":
    main()
