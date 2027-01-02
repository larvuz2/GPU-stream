# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The piece's moments as subtitles: its cues, or what `--cut` names, each from its second to the next.

It opens in any editor and any player, so a cut can be made, or watched,
against the sound. An OUT that ends in `.vtt` is written as WebVTT. The lanes
are written beside each line as their values at its start.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from moody_sound.bake import Baked, Written, moments
from moody_sound.cli import Wrong

ABOUT = "a cue list as subtitles (.srt or .vtt): the cues, or the beats, bars, or hits --cut names"
ENDING = ".srt"


def stamp(seconds: float, point: str) -> str:
    """A time as `00:01:02,345`."""
    whole = round(seconds * 1000)
    return f"{whole // 3600000:02d}:{whole // 60000 % 60:02d}:{whole // 1000 % 60:02d}{point}{whole % 1000:03d}"


def shown(name: str, web: bool) -> str:
    """A cue's name as a line that is neither a time nor, in WebVTT, a tag."""
    plain = name.replace("-->", "->")
    return plain.replace("&", "&amp;").replace("<", "&lt;") if web else plain


def write(baked: Baked, out: Path) -> Written:
    """Writes the list."""
    length = baked.frames / baked.fps
    if baked.cut and baked.cut != "cue":
        kind = baked.cut.partition(":")[0]
        named = [(at, f"{kind} {index}") for index, at in enumerate(moments(baked, baked.cut), 1)]
    else:
        named = baked.cues
    if not named:
        raise Wrong("there is no cue in this stretch to list; --cut bar lists the bars, and --cut kick the kicks")
    web = out.suffix.lower() == ".vtt"
    lines = ["WEBVTT", ""] if web else []
    for index, (at, name) in enumerate(named):
        end = named[index + 1][0] if index + 1 < len(named) else length
        end = max(at + 0.001, end)
        said = ", ".join(f"{lane} {np.interp(at * baked.fps, np.arange(len(row)), row):.3g}" for lane, row in baked.values.items())
        point = "." if web else ","
        lines += [str(index + 1), f"{stamp(at, point)} --> {stamp(end, point)}", shown(name, web) + (f"  ({said})" if said else ""), ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    return [(out, f"{len(named)} moments")]
