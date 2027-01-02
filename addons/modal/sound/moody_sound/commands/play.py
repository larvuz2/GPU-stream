# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Play an instrument, a synth's patch, or an SFZ file of your own to a sound file, its parameters moving with a picture if you like.

    moody-sound play "low strings" "D2,A2 2 bars p; 3 C2,G2 2 bars mf" --tempo 72 --out low.wav
    moody-sound play "Distant" "D3,A3,F4 8 mp" --set "M7=0.3" --automate "A Filter 1 Cutoff=0:300 6:4000" --out pad.wav
    moody-sound play "frozen strings" "D3,A3 30s" --automate 'cc1={"from": "level", "to": [20, 120], "attack": 0.2}' --control shot.control.json --out bed.wav
    moody-sound play cellos --score piece.json --track Cellos --out cellos.wav
    moody-sound play ./mine.sfz --midi part.mid --out mine.wav

NOTES are rows between semicolons: a place, the notes, a length, and how hard.
The place is a bar (3), a bar and a beat (3.2, 3.2.5), or a time (12.5s), and a
row without one follows the last. The length is beats (2, 1/3) or bars (2
bars), 4 beats unless said; the strength is 1 to 127 or ppp to fff. Middle C is
C4. They are the words of `cutroom score`, whose JSON rows work here too.

- `--set` takes the plug-in's own units ("800 Hz", "-6 dB", "Saw") or a place
  on its range (@0.5). `moody-sound plugin NAME --params WORD` lists them.
- `--automate` moves a parameter: points as second:value, or a mapping of the
  control track `moody-sound map` made of a film or a sound. An SFZ instrument
  is moved by `cc1` (0 to 127), and any synth also by `bend` (-1 to 1) and
  `pressure` (0 to 127). A patch that is silent until its keys are pressed
  harder gets that pressure unless you set it.
- `--preset` writes what was played, settings and all, as a `.vstpreset`, which
  any VST3 host opens.
- Recordings whose license asks for a credit (`concert grand`, `drum kit`, a
  sound of `cutroom sounds` that an SFZ file of yours plays) are named with
  the line the finished piece has to show. It is kept in `credits.md` and
  `credits.json` beside the sound, and `cutroom score` reads it there.
- `--soundcraft part.jsonl` writes the requests that make the same track in
  SoundCraft, one a line, and the sound itself beside them, as the track preset
  `part.track.json` that they load. Write both into the project's folder, by a
  path from there, as SoundCraft reads it. `CLIP` stands for the number that
  the reply to `midi.new_clip` gives. Automation, controllers, and pressure are
  not in them.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from moody_sound.cli import Wrong
from moody_sound.libraries import words

if TYPE_CHECKING:
    from moody_sound.libraries.notes import Played

ABOUT = "play notes, a score's track, or a MIDI file with any instrument, its parameters moving"
TICKS = 960
"""SoundCraft's ticks in a quarter note."""
FIRST = 0.01
"""The earliest a note starts in SoundCraft, in seconds: Surge XT takes its state in with the first block and drops a note in it."""


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("instrument", metavar="INSTRUMENT", help="a name `moody-sound instruments` finds, or a .sfz, .fxp, .vcv, or .vstpreset file")
    parser.add_argument("notes", nargs="?", metavar="NOTES", help='as "D3,A3 2 bars p; 3.1 E4 4"')
    parser.add_argument("--midi", type=Path, metavar="FILE", help="play a MIDI file instead")
    parser.add_argument("--score", type=Path, metavar="FILE", help="play a track of a `cutroom score` file instead")
    parser.add_argument("--track", help="which track of the score or part of the MIDI file, by name or number")
    parser.add_argument("--out", required=True, help="the sound file to write")
    parser.add_argument("--tempo", type=float, default=90.0, help="quarter notes a minute, for NOTES (90)")
    parser.add_argument("--meter", default="4/4", help="the meter, for NOTES (4/4)")
    parser.add_argument("--feel", choices=("tight", "human", "loose"), default="tight", help="how exactly NOTES are played (tight)")
    parser.add_argument("--set", nargs="+", default=[], action="extend", dest="settings", metavar="NAME=VALUE", help="set parameters first")
    words.moving(parser, "a parameter")
    parser.add_argument("--tail", type=words.seconds, default=4.0, help="how long it rings on after the last note (4s)")
    parser.add_argument("--seconds", type=words.length, help="the whole length instead")
    parser.add_argument("--seed", type=int, default=0, help="another take of a synth's free phases and noise")
    parser.add_argument("--preset", metavar="FILE", help="write the sound as a .vstpreset too")
    parser.add_argument("--soundcraft", metavar="FILE", help="write the requests that make this track in SoundCraft, and its track preset beside them")


def run(args: argparse.Namespace) -> int:
    """Plays it and says what came out."""
    from moody_sound.libraries import credits, index, moves, notes, presets, render

    out = words.output(args.out)
    if sum(given is not None for given in (args.notes, args.midi, args.score)) != 1:
        raise Wrong('give it one thing to play: NOTES as "D3,A3 4", --midi FILE, or --score FILE')
    entry = index.instrument(args.instrument)
    if args.soundcraft and entry.plugin == "CardinalSynth.vst3":
        raise Wrong("SoundCraft has no Cardinal: leave out --soundcraft, and import the sound file there")
    hits = index.hits(entry)
    if args.midi:
        part = notes.from_midi(args.midi, args.track, entry, hits)
    elif args.score:
        part = notes.scored(args.score, args.track, entry, hits)
    else:
        part = notes.written(args.notes, args.tempo, args.meter, entry, hits, args.seed + 1, args.feel)
    seconds = args.seconds or part.seconds + args.tail
    lanes = moves.asked(args.automate, args.control, seconds)
    made = render.play(entry, part.events, seconds, words.settings(args.settings), lanes, args.seed, keep=bool(args.preset or args.soundcraft))
    words.wrote(out, made.sound)
    print(f"  {entry.line()}")
    words.turned(made.set)
    credits.leave(out, credits.of(entry.file))
    if args.preset:
        words.beside(args.preset).write_bytes(made.state)
        print(f"{args.preset}: the sound as a VST3 preset")
    if args.soundcraft:
        beside = words.beside(args.soundcraft).with_suffix(".track.json")
        beside.write_text(presets.track(entry.name, made.state, True), encoding="utf-8")
        lines = _requests(entry.name, str(beside), part, args.tempo)
        Path(args.soundcraft).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        print(f"{args.soundcraft}: {len(lines)} requests for SoundCraft, for a session at {args.tempo:g} quarter notes a minute, which load {beside}")
        if entry.press:
            print("  this patch sounds only under pressure on its keys, which SoundCraft's clips do not hold: import the sound file there instead")
    return 0


def _requests(name: str, preset: str, part: Played, tempo: float) -> list[dict[str, Any]]:
    """The requests that make a track with these notes: the track, its sound from a track preset, a clip, and each note."""
    down: dict[int, tuple[float, int]] = {}
    found = []
    for message, at in part.events:
        if message[0] & 0xF0 == 0x90:
            down[message[1]] = (at, message[2])
        elif message[1] in down:
            start, strength = down.pop(message[1])
            ticks = [round(second * tempo / 60 * TICKS) for second in (max(start, FIRST), at - max(start, FIRST))]
            found.append(("midi.note_add", {"clip": "CLIP", "pitch": message[1], "start_ticks": ticks[0], "length_ticks": max(1, ticks[1]), "velocity": strength}))
    asked = [
        ("track.new", {"kind": "instrument", "format": "stereo", "name": name}),
        ("track.load_preset", {"path": preset, "tracks": [name]}),
        ("midi.new_clip", {"track": name, "start": 0, "length": round(part.seconds * 48000)}),
        *sorted(found, key=lambda row: row[1]["start_ticks"]),
    ]
    return [{"method": "engine.execute", "params": {"command": command, "params": params}} for command, params in asked]
