# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A plug-in's parameters, or a sound through an effect: reverb, tape, limiter, equalizer, compressor.

    moody-sound plugin                                       every plug-in by library
    moody-sound plugin "Dragonfly Hall Reverb" --params       what can be set, its range, and where it is
    moody-sound plugin "Distant" --params M                   the same for a synth's patch: here its macros
    moody-sound plugin hall dry.wav wet.wav --set "Late Level=45" "Decay=6" --tail 6
    moody-sound plugin limiter mix.wav master.wav --set "Threshold=-4 dB" "Output gain=-1.5 dB"
    moody-sound plugin eq door.wav far.wav --automate 'Frequency 0=0:200 4:8000'

`--set` and `--automate` are those of `moody-sound play`. A sound comes out as
long as it went in and in step with it; `--tail` is for what rings on after.

`--soundcraft hall.track.json` writes the effect as it is set, as a track
preset of SoundCraft: `track.load_preset {"path": "hall.track.json", "tracks":
["Verb"]}` puts it in the first insert of a track. It takes the place of the
track's other inserts, its sends, and its levels, so load it on a track of its
own, such as the aux track a send goes to, before you set that one up.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from moody_sound import media
from moody_sound.cli import Wrong
from moody_sound.libraries import words

ABOUT = "a plug-in's parameters, or a sound through an effect"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("name", nargs="?", metavar="NAME", help="the plug-in, or a synth's patch")
    parser.add_argument("source", nargs="?", metavar="IN", help="the sound that goes through it")
    parser.add_argument("out", nargs="?", metavar="OUT", help="the sound file to write")
    parser.add_argument("--params", nargs="?", const="", metavar="WORD", help="list its parameters, those with WORD in their name")
    parser.add_argument("--set", nargs="+", default=[], action="extend", dest="settings", metavar="NAME=VALUE", help="set parameters")
    words.moving(parser, "a parameter")
    parser.add_argument("--tail", type=words.seconds, default=0.0, help="more seconds, for what rings on (0)")
    parser.add_argument("--seed", type=int, default=0, help="another take of what an effect does by chance")
    parser.add_argument("--soundcraft", metavar="FILE", help="write the effect as it is set as a track preset of SoundCraft too")


def run(args: argparse.Namespace) -> int:
    """Lists, or renders."""
    from moody_sound.libraries import catalog, index, moves, presets, render

    if not args.name:
        there = {made.name for made in index.everything() if made.category == "plug-in"}
        for library in catalog.LIBRARIES:
            offered = [made.name for made in catalog.PLUGINS if made.library == library.name and made.name in there]
            if offered:
                print(f"{library.name}: {', '.join(offered)}")
        return 0
    if args.source is None:
        return _list(args.name, args.params or "")
    if args.params is not None:
        raise Wrong("--params lists parameters, and takes no sound")
    if not args.out:
        raise Wrong("name the file to write after the one that is read")
    out = words.output(args.out)
    sound = media.read_sound(args.source)
    seconds = sound.shape[1] / media.RATE + args.tail
    lanes = moves.asked(args.automate, args.control, seconds)
    made = render.effect(args.name, sound, words.settings(args.settings), lanes, args.tail, args.seed, keep=bool(args.soundcraft))
    words.wrote(out, made.sound)
    words.turned(made.set)
    if args.soundcraft:
        name = index.plugin(args.name, "effect").name
        Path(args.soundcraft).write_text(presets.track(name, made.state, False), encoding="utf-8")
        print(f"{args.soundcraft}: {name} as it is set, a track preset for SoundCraft")
    return 0


def _list(name: str, word: str) -> int:
    """Prints a plug-in's parameters, each with its range and where it is."""
    from moody_sound.libraries import index, render

    entry = index.plugin(name)
    rows = render.parameters(entry, word)["parameters"]
    if not rows:
        raise Wrong(f'{entry.name} has no parameter with "{word}" in its name')
    print(f"{entry.name}: {len(rows)} parameters")
    for row in rows:
        takes = ", ".join(row["choices"]) if row["choices"] else f"{row['low']} to {row['high']}"
        print(f"  {row['name']} = {row['now']}   ({takes})")
    return 0
