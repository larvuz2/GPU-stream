# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Measure whether a picture follows its sound, and how late it is in milliseconds.

    moody-sound check out.mp4                       a video against its own sound
    moody-sound check film.mp4 mix.wav              or against another, or against a control track
    moody-sound check page.html x.control.json      a page, stepped by window.seek or played in Chrome

It measures the picture itself: how bright it is and how much of it changes,
frame by frame. It finds the one lag at which the picture's jumps and the
strong hits answer each other best, the least of those about as good, and
says for each kind of hit how many are answered there and how many would be
by chance, or why a kind is left out; and for the channels, which goes best with the picture, how
closely (r, from 0 to 1 either way), and at what lag.

A film in time has each hit on the frame nearest to it, up to half a frame
either way (20 ms at 24 fps), and a page that plays has it on the next one. To
be late is worse than to be early: in the broadcasters' tests (ITU-R BT.1359)
people notice a picture from about 45 ms after its sound, and one before it
only from about 125 ms.

It also counts how often the picture flashes, over the whole of a video and
over what it watched of a page: a flash is a swing of a tenth of white or more
and back, its darker side under 0.8, over a quarter of the picture. More than
three within any second can set off a seizure (WCAG 2.2, 2.3.1), and a WARNING
says when. That is a count of light and no broadcast test; saturated red has a
limit of its own, which it does not measure.

- `--within 50` fails (status 1) where the hits come further off than that, or
  too few are answered to tell.
- `--seconds` is how much is watched (20), from `--start`.
- On an even beat a picture that is late for the kicks may be as early for the
  hats. Where a second lag fits about as well it is named too: look at a
  frame on a hit before moving anything. A strong `r` with few hits answered is a picture that swells
  with the sound and does not hit with it, which may be what you want.
"""

from __future__ import annotations

import argparse
from itertools import islice
from pathlib import Path

import numpy as np

from moody_sound import flashes, follow, media, page
from moody_sound.cli import Wrong
from moody_sound.commands.bake import track_of

ABOUT = "measure how closely a video or a page follows its sound, how late in milliseconds, and whether it flashes too often"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("picture", metavar="VIDEO|PAGE", help="what to watch")
    parser.add_argument("sound", nargs="?", metavar="SOUND|TRACK", help="what it should follow (a video's own sound)")
    parser.add_argument("--start", type=float, default=0.0, help="the second to watch from, in a video")
    parser.add_argument("--seconds", type=float, default=20.0, help="how much to watch (20)")
    parser.add_argument("--fps", type=float, default=30.0, help="frames a second a page is watched at (30)")
    parser.add_argument("--within", type=float, metavar="MS", help="fail where the hits are further off than this")


def watched(args: argparse.Namespace) -> tuple[follow.Picture, str, list[float]]:
    """The picture's measure, what was watched, and the seconds the picture swings at between light and dark."""
    path = media.a_file(args.picture)
    if path.suffix.lower() in (".html", ".htm"):
        frames, times, how = page.watch(path, args.seconds, args.fps)
        across, down = (size // cells for size, cells in zip(page.SIZE, flashes.CELLS, strict=True))
        coarse = [frame.reshape(flashes.CELLS[1], down, flashes.CELLS[0], across).mean(axis=(1, 3)) for frame in frames]
        return follow.pictured(frames, times), f"{path}, {how}, {len(frames)} frames", flashes.swings(coarse, times)
    video = media.open_video(path)
    first = round(args.start * video.fps)
    count = round(args.seconds * video.fps)
    frames = [frame.copy() for frame in islice(media.frames_of(video, page.SIZE, gray=True, start=first), count)]
    if len(frames) < 3:
        raise Wrong(f"{path} has no picture at {args.start:g} s; it is {video.seconds:.2f} s long")
    times = (first + np.arange(len(frames))) / float(video.fps)
    whole = list(media.frames_of(video, flashes.CELLS, gray=True))
    swings = flashes.swings(whole, np.arange(len(whole)) / float(video.fps))
    return follow.pictured(frames, times), f"{path}, {len(frames)} frames at {float(video.fps):g} fps", swings


def warned(swings: list[float]) -> None:
    """Says how often the picture flashes at its most, and where that is too often."""
    found = flashes.too_many(swings)
    if not found:
        print(f"  it flashes {flashes.most(swings)} times within a second at the most")
        return
    where = ", ".join(f"{made.start:.2f} to {made.end:.2f} s ({made.most})" for made in found[:8])
    print(f"  WARNING: more than {flashes.MOST} flashes within a second, which can set off a seizure: {where}{f', and {len(found) - 8} more' if len(found) > 8 else ''}")


def timing(late: float) -> str:
    """A lag in words."""
    size = abs(late) * 1000
    return "on it" if size < 0.5 else f"{size:.0f} ms {'late' if late > 0 else 'early'}"


def run(args: argparse.Namespace) -> int:
    """Watches, measures, and says."""
    if args.sound is None and Path(args.picture).suffix.lower() in (".html", ".htm"):
        raise Wrong("give the page's sound, or its control track, after it")
    control = track_of(args.sound or args.picture)
    picture, what, swings = watched(args)
    print(f"{what}, against {control.title or args.sound}")
    warned(swings)
    if picture.motion.max() < 0.002 and np.ptp(picture.light) < 0.004:
        print("the picture does not change, so nothing follows")
        return 1 if args.within is not None else 0
    events = {f"{stem}.{kind}" if stem else kind: hits for stem, part in {"": control.mix, **control.stems}.items() for kind, hits in part.events.items()}
    found = follow.followed(events, picture)
    late = found.late
    if found.kinds and late is not None:
        print(f"  with the picture {timing(late)}{'' if found.sure else ', if it is'}:")
    for made in found.kinds:
        print(f"  {made.answered} of {made.count} strong {made.kind}s answered by a jump (by chance {made.chance * made.count:.0f})")
    for kind, why in found.left.items():
        print(f"  left out: {kind}s, {why}")
    rows = follow.curves(control, picture)
    if not rows:
        print("  no channel goes with the picture's light or motion")
    for row in rows[:2]:
        print(f"  {row.channel} with the {row.side}: r {row.r:+.2f}, the picture {timing(row.late)} (r {row.still:+.2f} unshifted)")
    frame = 1 / picture.fps
    if late is not None and not found.sure:
        few = " and ".join(f"{made.answered} of {made.count} {made.kind}s" for made in found.kinds if made.kind in found.by)
        print(f"how late the picture is was not measured: {few} are too few to tell it by, and the strongest hits are not answered with them")
        print(f"  look at the frame of the strongest hit, at {found.strongest:.2f} s, before moving anything")
    elif late is not None:
        fair = -0.75 * frame <= late <= 1.25 * frame
        kinds = " and ".join(f"{kind}s" for kind in found.by)
        print(f"the picture hits with the {kinds} and is {'in time' if fair else timing(late) + f', {abs(late) / frame:.1f} frames'}")
        if not fair:
            print(f"  move the picture {'earlier' if late > 0 else 'later'} by {round(abs(late) * 1000)} ms")
            if found.other is not None:
                print(f"  NOTE: {timing(found.other)}, with the {' and '.join(kind + 's' for kind in found.others)}, fits about as well; look at a frame on a hit before moving it")
    else:
        print("the picture does not hit with the sound's hits; the curves above say what it moves with, if anything")
    if args.within is None:
        return 0
    return 0 if late is not None and found.sure and abs(late) * 1000 <= args.within else 1
