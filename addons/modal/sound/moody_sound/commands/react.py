# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cut footage or a picture to a sound: zoom punches, glow, shake, color, echoes, and cuts on the beat, as a finished video with the sound in it.

    moody-sound react VIDEO|PICTURE SOUND --preset punch --out out.mp4
    moody-sound react a.mp4 mix.wav --with b.mp4 c.jpg --preset cut --cut bar:2 --out out.mp4
    moody-sound react a.mp4 mix.wav --map '{"glow": {"from": "drums.bass", "to": [0, 1.5]}}' --stems stems/ --out out.mp4

`moody-sound react` alone lists the looks and every value a mapping can
drive. SOUND may be a folder `cutroom score` wrote: its mix, its stems, and
its exact tempo are then used. Or measure it once with `moody-sound map` and
give the track with `--control x.control.json`.

The film is as long as the sound, or as `--start` and `--seconds` say, and a
video that is shorter starts over. Every frame is worked out from its own
second, and a hit, a cue, and a cut are on the frame nearest to them. `--cut` cuts
on `bar`, `beat:4`, `cue`, `kick`, or `onset:0.6`, to the next of several
sources, or to another part of the only one.

- `--amount 0.5` halves every move of a look, and `--amount 2` doubles it.
- What lights or darkens the whole picture is held to three flashes a second;
  `--flashes` lifts that, for a film that will carry a warning.
- `--quick` is a fast draft at half the size. `moody-sound check` measures
  how well the picture follows.
"""

from __future__ import annotations

import argparse
import os
import time
from collections.abc import Iterator
from fractions import Fraction
from pathlib import Path

import numpy as np

from moody_sound import bake, calm, kit, lanes, media, react, score
from moody_sound import control as ct
from moody_sound.analyze import analyze
from moody_sound.cli import Wrong
from moody_sound.commands.map import stems_of
from moody_sound.commands.bake import track_of

ABOUT = "cut footage or a picture to a sound, finished: punch, glow, shake, dim, color, echo, flash, cuts on the beat"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("picture", nargs="?", metavar="VIDEO|PICTURE", help="the footage, or a still")
    parser.add_argument("sound", nargs="?", metavar="SOUND", help="the sound the film has, a file or a `cutroom score` folder")
    parser.add_argument("--preset", help="a finished look by its name")
    parser.add_argument("--map", dest="lanes", metavar="FILE|JSON", help="lanes of your own, on top of a look or alone")
    parser.add_argument("--control", help="the sound's control track, where it was measured before")
    parser.add_argument("--stems", nargs="+", default=[], metavar="FOLDER|name=file", help="stems to measure as well, for drums.kick and the like")
    parser.add_argument("--with", dest="others", nargs="+", default=[], metavar="FILE", help="more footage or pictures to cut between")
    parser.add_argument("--cut", metavar="WHAT", help="what to cut on: bar, beat:4, cue, kick, onset:0.6")
    parser.add_argument("--amount", type=float, default=1.0, help="how far every move goes (1)")
    parser.add_argument("--fps", type=float, help="frames a second (the footage's own, and 30 for a picture)")
    parser.add_argument("--size", metavar="WxH", help="the film's size (the footage's own)")
    parser.add_argument("--start", type=float, default=0.0, help="the second of the sound the film starts at")
    parser.add_argument("--seconds", type=float, help="how long the film is")
    parser.add_argument("--flashes", action="store_true", help="do not hold flashes to three a second")
    parser.add_argument("--quick", action="store_true", help="a draft at half the size")
    parser.add_argument("--out", type=Path, help="the video to write")
    parser.epilog = driven()


def driven() -> str:
    """What a mapping can drive, each with its rest and its unit."""
    lines = ["what a mapping drives, with its rest and what it counts in:"]
    lines += [f"  {name:10s} {rest:g}  {react.UNITS[name][0]}" for name, rest in react.EFFECTS.items()]
    lines.append("other names: " + ", ".join(f"{other} for {name}" for other, name in react.ALIASES.items()))
    return "\n".join(lines)


def listed() -> str:
    """The looks, and what a mapping can drive."""
    lines = ["usage: moody-sound react VIDEO|PICTURE SOUND --preset NAME --out out.mp4", "looks:"]
    lines += [f"  {name:8s} {look['about']}" for name, look in react.LOOKS.items()]
    try:
        made = {look["name"]: {react.ALIASES.get(lane["drives"], lane["drives"]) for lane in look["lanes"]} for look in kit.looks()}
    except Wrong:
        made = {}
    whole = [name for name, drives in made.items() if drives <= react.EFFECTS.keys()]
    part = [name for name, drives in made.items() if name not in whole and len(drives & react.EFFECTS.keys()) * 2 >= len(drives)]
    if whole:
        lines.append(f"looks a page has too (`moody-sound maps --looks` tells them): {', '.join(whole)}")
    if part:
        lines.append(f"those with a lane only a page can draw, which is left out: {', '.join(part)}")
    lines.append(driven())
    return "\n".join(lines)


def chosen(args: argparse.Namespace) -> tuple[list[lanes.Lane], str]:
    """The lanes asked for, with what the picture is cut on; those with no meaning to a picture are named and left out."""
    given: list[lanes.Lane] = []
    cut = args.cut or ""
    if args.preset in react.LOOKS:
        look = react.LOOKS[args.preset]
        given, cut = lanes.parsed(look["lanes"]), cut or look.get("cut", "")
    elif args.preset:
        try:
            given = lanes.read(args.preset)
        except Wrong as problem:
            raise Wrong(f"{problem}; here: {', '.join(react.LOOKS)}") from problem
    if args.lanes:
        own = lanes.read(args.lanes)
        names = {lane.name for lane in own}
        given = [lane for lane in given if lane.name not in names] + own
    if not given and not cut:
        raise Wrong(f"say how the picture moves: --preset {'|'.join(react.LOOKS)}, --map, or --cut")
    made: dict[str, lanes.Lane] = {}
    for lane in given:
        name = react.ALIASES.get(lane.name, lane.name)
        if name not in react.EFFECTS:
            print(f"NOTE: {lane.name} is nothing a frame has, and is left out; it has {', '.join(react.EFFECTS)}")
            continue
        rest = react.EFFECTS[name] if lane.base is None else lane.base
        made[name] = within(lanes.Lane(name, lane.maps, rest, (lane.flash or name in react.FLASHES) and not args.flashes))
    if given and not made:
        raise Wrong("none of these lanes moves a picture")
    return list(made.values()), cut


def within(lane: lanes.Lane) -> lanes.Lane:
    """The lane, where what it can come out at means something in its unit."""
    unit, least, most = react.UNITS[lane.name]
    low, high = lane.span
    if low < least or high > most:
        raise Wrong(f"{lane.name} goes from {low:g} to {high:g}, and it counts in: {unit} (rest {react.EFFECTS[lane.name]:g}, {least:g} to {most:g} at most)")
    return lane


def heard(args: argparse.Namespace) -> tuple[Path, ct.Control]:
    """The sound's file and its control track."""
    source = Path(args.sound)
    played = score.found(source) if source.is_dir() else None
    if source.is_dir() and played is None:
        raise Wrong(f"{source} is not a folder `cutroom score` wrote")
    path = played.mix if played else media.a_file(source)
    if args.control:
        return path, track_of(args.control)
    sound, rate = media.native_sound(path)
    stems = stems_of(args.stems) or (played.stems if played else {})
    parts = {name: media.read_sound(stem, rate) for name, stem in stems.items()}
    made = analyze(sound, rate, title=path.stem, bands=0, stems=parts, tempo=played.tempo if played else None, cues=played.cues if played else [])
    if played and played.beats:
        made.beats = played.beats
    return path, made


class Source:
    """Footage read by frame number, going forward, or a still."""

    def __init__(self, path: str, fps: Fraction, size: tuple[int, int]) -> None:
        """Opens it at the film's rate and size."""
        self.still: np.ndarray | None = None
        if media.kind_of(path) == "picture":
            import cv2

            picture = media.bytes_of(media.read_picture(path))
            self.still, self.frames = cover(picture, size, cv2.INTER_AREA), 1
            return
        self.video, self.size = media.open_video(path, fps), size
        self.frames, self.reader, self.at, self.held = self.video.frames, None, -1, None

    def frame(self, index: int) -> np.ndarray:
        """A frame by its number; one that is behind, or far ahead, is sought."""
        if self.still is not None:
            return self.still
        if self.reader is None or index < self.at or index > self.at + 2 * float(self.video.fps):
            if self.reader is not None:
                self.reader.close()
            self.reader, self.at = media.frames_of(self.video, start=index), index - 1
        while self.at < index:
            following = next(self.reader, None)
            self.at += 1
            if following is not None:
                self.held = following
            elif self.held is None:
                raise Wrong(f"no frame could be read from {self.video.path}")
            else:
                break
        return self.held if self.held.shape[1::-1] == self.size else cover(self.held, self.size)


def cover(picture: np.ndarray, size: tuple[int, int], how: int | None = None) -> np.ndarray:
    """A picture scaled to fill a size, what is over cut off on both sides alike."""
    import cv2

    width, height = size
    scale = max(width / picture.shape[1], height / picture.shape[0])
    wide, tall = max(width, round(picture.shape[1] * scale)), max(height, round(picture.shape[0] * scale))
    flags = how if how is not None else cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    made = cv2.resize(picture, (wide, tall), interpolation=flags)
    left, top = (wide - width) // 2, (tall - height) // 2
    return np.ascontiguousarray(made[top : top + height, left : left + width])


def even(value: float) -> int:
    """A length as H.264 needs it."""
    return max(2, round(value / 2) * 2)


def run(args: argparse.Namespace) -> int:
    """Lists the looks, or renders."""
    if args.picture is None or args.sound is None:
        print(listed())
        return 0
    if args.out is None:
        raise Wrong("give --out, the video to write")
    known, cut = chosen(args)
    sound, control = heard(args)
    for line in lanes.notes(known, control) if known else []:
        print(line)
    first = None if media.kind_of(media.a_file(args.picture)) == "picture" else media.open_video(args.picture)
    fps = Fraction(args.fps).limit_denominator(1001) if args.fps else first.fps if first else Fraction(30)
    size = bake_size(args, first)
    seconds = min(args.seconds or np.inf, control.seconds - args.start)
    if seconds <= 0 or args.start < 0:
        raise Wrong(f"--start {args.start:g} is outside the sound, which is {control.seconds:.2f} s long")
    film = bake.Baked(control, known, float(fps), args.start, args.start + seconds)
    values = {lane.name: pushed(film.values[lane.name], lane.name, args.amount) for lane in known}
    marks = bake.moments(film, cut) if cut else []
    cuts = sorted({round(at * float(fps)) for at in marks} - {0})
    cuts = [at for at in cuts if 0 < at < film.frames]
    sources = [Source(path, fps, size) for path in [args.picture, *args.others]]
    if len(sources) > 1 and not cuts:
        raise Wrong("several sources need something to cut on: --cut bar")
    plan = react.shots([source.frames for source in sources], cuts, film.frames, float(fps))

    def frames() -> Iterator[np.ndarray]:
        for which, index in plan:
            yield sources[which].frame(index)

    began = time.monotonic()
    with media.VideoWriter(args.out, size, fps, sound, seconds=film.frames / float(fps), quick=args.quick, sound_from=args.start) as writer:
        for frame in react.render(frames(), values, float(fps), args.start, len(os.sched_getaffinity(0))):
            writer.write(frame)
    took = time.monotonic() - began
    print(f"{args.out}  {size[0]}x{size[1]}, {film.frames} frames at {float(fps):g} fps, {film.frames / float(fps):.2f} s, drawn in {took:.1f} s")
    for name, row in values.items():
        most = int(np.abs(row - react.EFFECTS[name]).argmax())
        print(f"  {name}: {row.min():.3g} to {row.max():.3g}, its furthest at {most / float(fps):.2f} s")
    if cuts:
        print(f"  {len(cuts)} cuts on {cut}, the first at {cuts[0] / float(fps):.2f} s")
        if any(last - first < float(fps) for first, last in zip(cuts, cuts[calm.MOST :], strict=False)):
            print("  NOTE: more than three cuts fall in one second; between light and dark shots that flashes")
    calmed = sorted({lane.name for lane in known if lane.flash and any(len(calm.hits(hits)) < len(hits) for hits in read_hits(lane, control))})
    if calmed:
        print(f"  {', '.join(calmed)} is held to three flashes a second")
    return 0


def read_hits(lane: lanes.Lane, control: ct.Control) -> list[list[ct.Event]]:
    """The hits a lane's mappings read."""
    out = []
    for made in lane.maps:
        source = str(made["from"])
        if source.startswith(("until:", "since:", "hit:")):
            out.append([(at, 1.0) for at, cue in control.cues if cue == source.partition(":")[2]])
            continue
        stem, _, name = source.rpartition(".")
        part = control.stems.get(stem) if stem else control.mix
        if part and name in part.events:
            out.append(part.events[name])
    return out


def pushed(row: np.ndarray, name: str, amount: float) -> np.ndarray:
    """A lane moved further from its rest, or less far."""
    rest = react.EFFECTS[name]
    return rest + (row - rest) * amount


def bake_size(args: argparse.Namespace, first: media.Video | None) -> tuple[int, int]:
    """The film's size: as asked, else the footage's or the picture's, 1920 wide at most for a picture."""
    from moody_sound.commands.bake import sized

    asked = sized(args.size)
    if asked:
        width, height = asked
    elif first:
        width, height = first.width, first.height
    else:
        height, width = media.read_picture(args.picture).shape[:2]
        scale = min(1, 1920 / max(width, height))
        width, height = width * scale, height * scale
    half = 0.5 if args.quick else 1
    return even(width * half), even(height * half)
