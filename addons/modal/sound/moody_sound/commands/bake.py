# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write what a sound drives as numbers, frame by frame, for the program that draws: Blender, FFmpeg, a shader, a page, and more.

    moody-sound bake TRACK --map mapping.json|LOOK|'{...}' --to TARGET [--fps 24] [--out FILE]
    moody-sound bake x.control.json --map '{"scale": {"from": "kick", "to": [1, 1.2]}}' --to blender \\
        --bind 'scale=objects["Cube"].scale' --out keys.py

TRACK is a control track from `moody-sound map`; a sound or a video is
measured on the spot. The mapping is the same small object the web kit and
the Score Room read:

    {"from": "bass",              a channel, a hit (kick), beat, bar, lfo, or time; stem.channel for a stem;
                                  until:CUE climbs to a cue, since:CUE from it, hit:CUE falls after it, cue:CUE steps
     "over": 4,                   how many seconds until: and since: climb for
     "low": 0.3, "high": 0.9,     the input's range that counts
     "attack": 0.02, "release": 0.2,     seconds to follow up, and down
     "curve": "smooth",           linear, smooth, ease-in, ease-out, pow:2, db, steps:4
     "to": [1, 1.3],              what comes out; may run backward
     "blend": "set"}              or add, multiply, on the lane's mapping before it

Several lanes are one object of them by name, and several mappings of one
lane a list, put on one another in order, here a light that climbs to the
drop, steps up on it, and jumps with each snare:

    {"light": [{"from": "until:drop", "over": 2, "curve": "ease-in", "to": [0.2, 1]},
               {"from": "cue:drop", "to": [0, 2], "blend": "add"},
               {"from": "snare", "release": 0.3, "to": [0, 3], "blend": "add"}]}

- `until:` is 0 from its cue on and `since:` 0 before it; both are 4 s long
  unless `over` says, and take no `attack` or `release`.
- `set`, where no `blend` is given, takes the place of what the mappings
  before it made, `add` is added to it, and `multiply` multiplies it. The first
  of a lane is put on 1 where it multiplies and on 0 where it adds.

`--bind NAME=PLACE` says where a lane goes in the target's own
words; each target's are in its manual: `moody-sound bake --to TARGET`.

Frames are worked out from absolute time, so frame 300 is the same however
it is reached. `--start` and `--end` bake a stretch, its first frame 0. A hit,
a cue, and a beat are on the frame nearest to them, so up to half a frame
early or late and never faded, and a cue with a hit within half a frame of it
is on that hit's frame.
"""

from __future__ import annotations

import argparse
import inspect
import re
from pathlib import Path

from moody_sound import bake, lanes, media
from moody_sound import control as ct
from moody_sound.analyze import analyze
from moody_sound.cli import Wrong

ABOUT = "write what a sound drives as numbers by frame: Blender, FFmpeg, GLSL, three.js, Lottie, MIDI, OSC, and more"


def listed() -> str:
    """Every target with its line."""
    return "\n".join(f"  {name:14s} {made.ABOUT}" for name, made in bake.targets().items())


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("track", nargs="?", metavar="TRACK", help="a control track, a sound, or a video")
    parser.add_argument("--to", metavar="TARGET", help="what to write; the targets are listed without it, and one's manual is printed without TRACK")
    parser.add_argument("--map", dest="lanes", metavar="FILE|LOOK|JSON", help="what drives what")
    parser.add_argument("--out", type=Path, help="the file to write")
    parser.add_argument("--fps", type=float, default=24.0, help="frames a second (24)")
    parser.add_argument("--start", type=float, default=0.0, help="the second of the piece frame 0 is at")
    parser.add_argument("--end", type=float, help="the second it ends at")
    parser.add_argument("--bind", action="append", default=[], metavar="NAME=PLACE", help="where a lane goes in the target's words; may be given again")
    parser.add_argument("--cut", default="", metavar="WHAT", help="for cutroom and srt: bar, beat:4, cue, kick, onset:0.6")
    parser.add_argument("--into", type=Path, metavar="FILE", help="for lottie an animation to put the lanes into, for ffmpeg the video")
    parser.add_argument("--size", metavar="WxH", help="for an ffmpeg zoom: the picture's size")


def track_of(path: str | Path) -> ct.Control:
    """A control track from its file, or measured from a sound or a video."""
    path = media.a_file(path)
    if path.suffix.lower() == ".json":
        try:
            return ct.read(path)
        except ct.NotControl as problem:
            raise Wrong(str(problem)) from problem
    sound, rate = media.native_sound(path)
    return analyze(sound, rate, title=path.stem)


def bound(given: list[str], known: list[lanes.Lane]) -> dict[str, str]:
    """`NAME=PLACE` pairs, each name one of the lanes."""
    out = {}
    names = [lane.name for lane in known]
    for one in given:
        name = next((name for name in names if one.startswith(f"{name}=")), None)
        if name is None:
            raise Wrong(f"--bind is NAME=PLACE with one of the lanes {', '.join(names)}, not {one!r}")
        out[name] = one[len(name) + 1 :]
    return out


def sized(text: str | None) -> tuple[int, int] | None:
    """`1920x1080` as its two numbers."""
    if text is None:
        return None
    found = re.fullmatch(r"(\d+)x(\d+)", text)
    if found is None:
        raise Wrong(f"--size is WIDTHxHEIGHT, as 1920x1080, not {text!r}")
    return int(found[1]), int(found[2])


def run(args: argparse.Namespace) -> int:
    """Lists the targets, or bakes."""
    targets = bake.targets()
    if args.to is not None and args.to not in targets:
        raise Wrong(f"no target {args.to}; there are {', '.join(targets)}")
    if args.to is None:
        print("usage: moody-sound bake TRACK --map MAPPING --to TARGET [--fps 24] --out FILE   (bake --to TARGET for that one's manual)")
        print(listed())
        return 0
    if args.track is None:
        print(inspect.getdoc(targets[args.to]))
        return 0
    target = targets[args.to]
    control = track_of(args.track)
    known = lanes.read(args.lanes) if args.lanes else []
    if not known and not (args.to in ("cutroom", "srt", "midi", "osc", "json")):
        raise Wrong("say what drives what: --map FILE, a look's name, or '{\"scale\": {\"from\": \"kick\", \"to\": [1, 1.2]}}'")
    for line in lanes.notes(known, control):
        print(line)
    end = control.seconds if args.end is None else args.end
    if not 0 <= args.start < end or not 0 < args.fps <= 1000:
        raise Wrong(f"from {args.start:g} s to {end:g} s at {args.fps:g} fps is no stretch of a piece of {control.seconds:g} s")
    made = bake.Baked(control, known, args.fps, args.start, end, bound(args.bind, known), args.into and media.a_file(args.into), args.cut, sized(args.size))
    out = args.out or Path(f"{Path(args.track).name.split('.')[0]}-{args.to}{target.ENDING}")
    out.parent.mkdir(parents=True, exist_ok=True)
    written = target.write(made, out)
    for name, row in made.values.items():
        print(f"{name}: {row[0]:.4g} at the start, {row.min():.4g} to {row.max():.4g}, its most at {row.argmax() / args.fps:.2f} s")
    for path, use in written:
        print(f"{path}  {use}")
    return 0
