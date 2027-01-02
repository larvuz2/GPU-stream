# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Commands for `cutroom edit`: a clip cut on the beat, each piece treated as the sound is there.

An edit holds still treatments a clip, not curves, so a lane becomes the mean
of its values over each piece. `--cut` says what the picture is cut on
(`bar`, `beat:4`, `cue`, `kick`, `onset:0.6`), a piece being at least
`SHORTEST` long. Lanes go to what `cutroom edit NAME set` takes: `zoom`,
`push`, `x`, `y`, `brightness`, `contrast`, `saturation`, `warmth`, `speed`
(which moves the cuts after it, and so is refused), and `volume`.

The file is a shell script with the edit's name and the clip's number, and
the clip starts where the sound does. It cuts from the last place to the
first, so the clip keeps its number as its pieces come off.
"""

from __future__ import annotations

from pathlib import Path
from shlex import quote

import numpy as np

from moody_sound.bake import Baked, Written, moments
from moody_sound.cli import Wrong
from moody_sound.control import named

ABOUT = "marks for `cutroom edit`: splits on the beat, each piece with its own zoom, brightness, and the rest"
ENDING = ".sh"
SHORTEST = 0.2
"""The seconds a piece has at least."""
LIMITS = {
    "zoom": (1, 4),
    "push": (0.5, 2),
    "x": (0, 1),
    "y": (0, 1),
    "brightness": (-0.5, 0.5),
    "contrast": (0.5, 2),
    "saturation": (0, 3),
    "warmth": (-1, 1),
    "volume": (0, 4),
}
"""What a clip can be set to, as `cutroom edit` has it."""


def write(baked: Baked, out: Path) -> Written:
    """Writes the script."""
    length, cuts = baked.frames / baked.fps, [0.0]
    for at in sorted(moments(baked, baked.cut or "bar")):
        at = round(at * baked.fps) / baked.fps
        if at - cuts[-1] >= SHORTEST and length - at >= SHORTEST:
            cuts.append(at)
    places = {name: baked.place(name) for name in baked.values}
    for name, place in places.items():
        if place not in LIMITS:
            raise Wrong(f"a clip of an edit has no {place}; it has {', '.join(LIMITS)} (--bind {name}=zoom)")
    lines = [
        "#!/bin/sh",
        f"# {baked.control.title}: {len(cuts)} pieces cut on {named(baked.cut or 'bar')}, each with the mean of its lanes.",
        f"# sh {named(out.name)} EDIT [CLIP]   CLIP starts where the sound does and is {length:.2f} s long or more.",
        "set -e",
        'edit="${1:?name the edit}"',
        'clip="${2:-1}"',
    ]
    lines += [f'cutroom edit "$edit" split "$clip" {at:.4f}' for at in reversed(cuts[1:])]
    if places:
        for index, (start, end) in enumerate(zip(cuts, [*cuts[1:], length], strict=True)):
            first = round(start * baked.fps)
            last = max(first + 1, round(end * baked.fps))
            said = []
            for name, place in places.items():
                low, high = LIMITS[place]
                value = float(np.clip(baked.values[name][first:last].mean(), low, high))
                said.append(f"--{place} {round(value, 3):g}")
            lines.append(f'cutroom edit "$edit" set $((clip + {index})) {" ".join(said)}')
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [(out, f"sh {quote(str(out))} EDIT CLIP: {len(cuts) - 1} cuts")]
