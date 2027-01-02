# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A plug-in's parameters, or a sound through an effect: reverb, tape, limiter, equalizer, compressor.

    moody-sound plugin                                       every plug-in by library
    moody-sound plugin "Dragonfly Hall Reverb" --params       what can be set, its range, and where it is
    moody-sound plugin "Distant" --params M                   the same for a synth's patch: here its macros
    moody-sound plugin hall dry.wav wet.wav --set "Late Level=45" "Decay=6" --tail 6
    moody-sound plugin limiter mix.wav master.wav --set "Threshold=-4 dB" "Output gain=-2 dB"
    moody-sound plugin eq door.wav far.wav --automate 'Frequency 0=0:200 4:8000'

`--params --ids` adds the number SoundCraft knows a parameter by, and its range
there. `mix.insert_param {"track": "Verb", "slot": "a", "param": "4", "value":
45}` sets an effect's. To move it, set it once, and then give
`automation.set_point {"track": "Verb", "param": "plugin:a:4", "at": samples,
"value": 45}` for each point: a parameter that was never set does not follow
its points, `at` counts samples, and a number that does not exist is taken and
does nothing. A range there of 0 to 1 is the way along the one shown, and the
gains of LSP are factors: 1 is 0 dB, 0.5 is -6 dB. An instrument's parameters
cannot be set or moved there by a command: set them with `moody-sound play
--set ... --soundcraft`, and what has to move is played here and goes there as
sound.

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
    parser.add_argument("--ids", action="store_true", help="with --params, the numbers SoundCraft knows them by")
    parser.add_argument("--set", nargs="+", default=[], action="extend", dest="settings", metavar="NAME=VALUE", help="set parameters")
    words.moving(parser, "a parameter")
    parser.add_argument("--tail", type=words.seconds, default=0.0, help="more seconds, for what rings on (0)")
    parser.add_argument("--seed", type=int, default=0, help="another take of what an effect does by chance")
    parser.add_argument("--soundcraft", metavar="FILE", help="write the effect as it is set as a track preset of SoundCraft too")


def run(args: argparse.Namespace) -> int:
    """Lists, or renders."""
    from moody_sound.libraries import catalog, credits, index, moves, presets, render

    if not args.name:
        there = {made.name for made in index.everything() if made.category == "plug-in"}
        for library in catalog.LIBRARIES:
            offered = [made.name for made in catalog.PLUGINS if made.library == library.name and made.name in there]
            if offered:
                print(f"{library.name}: {', '.join(offered)}")
        return 0
    if args.source is None:
        return _list(args.name, args.params or "", args.ids)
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
    credits.leave(out, credits.of_sound(args.source))
    if args.soundcraft:
        name = index.plugin(args.name, "effect").name
        Path(args.soundcraft).write_text(presets.track(name, made.state, False), encoding="utf-8")
        print(f"{args.soundcraft}: {name} as it is set, a track preset for SoundCraft")
    return 0


def _list(name: str, word: str, ids: bool) -> int:
    """Prints a plug-in's parameters, each with its range and where it is, and with SoundCraft's number for it."""
    from moody_sound.libraries import index, render

    entry = index.plugin(name)
    if ids and entry.plugin.startswith("sfizz"):
        raise Wrong("SoundCraft plays an SFZ instrument through the CLAP form of sfizz, whose numbers are not these")
    rows = render.parameters(entry, word, ids)["parameters"]
    if not rows:
        raise Wrong(f'{entry.name} has no parameter with "{word}" in its name')
    print(f"{entry.name}: {len(rows)} parameters")
    for row in rows:
        takes = ", ".join(row["choices"]) if row["choices"] else f"{row['low']} to {row['high']}"
        known = f"   in SoundCraft {row['id'][0]}: {row['id'][1]:g} to {row['id'][2]:g}" if row.get("id") else ""
        print(f"  {row['name']} = {row['now']}   ({takes}){known}")
    return 0
