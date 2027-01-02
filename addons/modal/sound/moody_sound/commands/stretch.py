# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Slow a sound to many times its length without an echo or a stutter, or hold one moment of it still: the PaulStretch algorithm.

    moody-sound stretch door.wav bed.wav --times 20 --window 0.5
    moody-sound stretch choir.wav frozen.wav --freeze 1.2 --seconds 30
    moody-sound stretch cello.wav loop.wav --freeze 2 --seconds 16 --loop
    moody-sound stretch shot.wav slow.wav --automate "times=0:1 4:12"

`--window` is how much of the sound one piece sees: 0.05 to 0.1 keeps speech
and hits readable, 0.25 smears them, and 0.5 to 1 leaves only the color. The
level stays within a decibel of the sound's own. `times`, `pitch`, and `freeze`
can be moved with `--automate`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from moody_sound import media
from moody_sound.cli import Wrong
from moody_sound.libraries import words

ABOUT = "slow a sound 8 or 100 times, or freeze a moment of it"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("source", metavar="IN", help="the sound")
    parser.add_argument("out", metavar="OUT", help="the sound file to write")
    parser.add_argument("--times", type=float, default=8.0, help="how many times as long (8)")
    parser.add_argument("--window", type=words.seconds, default=0.25, help="how much of the sound one piece sees (0.25)")
    parser.add_argument("--freeze", type=words.seconds, metavar="AT", help="stand still at this second")
    parser.add_argument("--seconds", type=words.seconds, help="the result's length (10 for a freeze)")
    parser.add_argument("--pitch", type=float, default=0.0, help="semitones up or down")
    parser.add_argument("--loop", action="store_true", help="make the end run into the start")
    parser.add_argument("--seed", type=int, default=0, help="another take")
    words.moving(parser, "times, pitch, or freeze")


def run(args: argparse.Namespace) -> int:
    """Stretches it and says what came out."""
    from moody_sound.libraries import credits, moves, stretch

    out = words.output(args.out)
    sound = media.read_sound(args.source)
    given: dict[str, moves.Value | None] = {"times": args.times, "pitch": args.pitch, "freeze": args.freeze}
    for lane in moves.asked(args.automate, args.control, args.seconds or 0.0):
        if lane.parameter not in given:
            raise Wrong(f"{lane.parameter} cannot be moved; {', '.join(given)} can")
        given[lane.parameter] = lane
    seconds = args.seconds or (10.0 if given["freeze"] is not None else None)
    try:
        made = stretch.stretch(sound, window=args.window, seconds=seconds, loop=args.loop, seed=args.seed, **given)
    except ValueError as problem:
        raise Wrong(f"{Path(args.source).name}: {problem}") from problem
    words.wrote(out, made)
    credits.leave(out, credits.of_sound(args.source))
    return 0
