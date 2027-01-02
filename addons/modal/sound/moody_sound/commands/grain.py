# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Take a sound apart into grains and strew them again: clouds, dust, shimmer, a voice that dissolves.

    moody-sound grain voice.wav dust.wav --grain 80ms --density 40 --spray 0.2
    moody-sound grain bell.wav shimmer.wav --pitch 12 --scatter 0.1 --spread 1 --seconds 12
    moody-sound grain glass.wav cloud.wav --at 0.5 --seconds 20 --automate "density=0:2 15:200"
    moody-sound grain sea.wav swarm.wav --automate 'density={"from": "flux", "to": [5, 120]}' --control shot.control.json

Under 20 ms a grain is a click and the density a pitch; from 40 to 100 ms the
sound's color stays and its words go; over 200 ms it overlaps into a bed. Every
value can be moved with `--automate` but `speed`. The level stays as the density
moves, and `level` (decibels) turns it up or down.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from moody_sound import media
from moody_sound.cli import Wrong
from moody_sound.libraries import words

ABOUT = "take a sound apart into grains: clouds, dust, shimmer"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("source", metavar="IN", help="the sound")
    parser.add_argument("out", metavar="OUT", help="the sound file to write")
    parser.add_argument("--grain", type=words.seconds, default=0.08, help="a grain's length (80ms)")
    parser.add_argument("--density", type=float, default=40.0, help="grains a second, up to 2000 (40)")
    parser.add_argument("--spray", type=words.seconds, default=0.05, help="how far around its place a grain is taken from (0.05)")
    parser.add_argument("--pitch", type=float, default=0.0, help="semitones up or down")
    parser.add_argument("--scatter", type=float, default=0.0, help="how many semitones around that each may be")
    parser.add_argument("--at", type=words.seconds, dest="position", metavar="SECOND", help="stay at this second instead of going through")
    parser.add_argument("--speed", type=float, default=1.0, help="how fast it goes through: 0.25 is four times as long (1)")
    parser.add_argument("--spread", type=float, default=0.5, help="how wide, 0 to 1 (0.5)")
    parser.add_argument("--reverse", type=float, default=0.0, help="how many run backward, 0 to 1")
    parser.add_argument("--level", type=float, default=0.0, help="decibels")
    parser.add_argument("--seconds", type=words.seconds, help="the result's length")
    parser.add_argument("--seed", type=int, default=0, help="another take")
    words.moving(parser, "a value")


def run(args: argparse.Namespace) -> int:
    """Strews it and says what came out."""
    from moody_sound.libraries import credits, grain, moves

    out = words.output(args.out)
    sound = media.read_sound(args.source)
    names = ("grain", "density", "spray", "pitch", "scatter", "position", "spread", "reverse", "level")
    given = {name: getattr(args, name) for name in names}
    length = args.seconds or sound.shape[1] / media.RATE / max(args.speed, 1e-3)
    for lane in moves.asked(args.automate, args.control, length):
        name = "position" if lane.parameter == "at" else lane.parameter
        if name not in given:
            raise Wrong(f"{lane.parameter} cannot be moved; {', '.join(names)} can")
        given[name] = lane
    try:
        made = grain.grain(sound, speed=args.speed, seconds=args.seconds, seed=args.seed, **given)
    except ValueError as problem:
        raise Wrong(f"{Path(args.source).name}: {problem}") from problem
    words.wrote(out, made)
    credits.leave(out, credits.of_sound(args.source))
    return 0
