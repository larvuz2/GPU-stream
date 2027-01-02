# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Channels for TouchDesigner: a CSV with a column a channel, or its own `.chan`.

A CSV goes through a File In DAT and a DAT to CHOP (a channel a column, names
in the first row), a `.chan` (by OUT's ending) straight into a File In CHOP.
Set the CHOP's sample rate to the rate that was baked, and read it at the
sound's own second with a Lookup CHOP, so that the two cannot part.
"""

from __future__ import annotations

from pathlib import Path

from moody_sound.bake import Baked, Written, short, words

ABOUT = "channels for TouchDesigner, as .csv with names or as .chan"
ENDING = ".csv"


def write(baked: Baked, out: Path) -> Written:
    """Writes the channels."""
    chan = out.suffix.lower() == ".chan"
    apart = "\t" if chan else ","
    names = words([baked.place(name) for name in baked.values])
    rows = [apart.join(f"{value:.7g}" for value in row) for row in zip(*(short(row, 7) for row in baked.values.values()), strict=True)]
    out.write_text("\n".join([*([] if chan else [apart.join(names.values())]), *rows]) + "\n", encoding="utf-8")
    how = "File In CHOP" if chan else "File In DAT, then DAT to CHOP: a channel per column, the first row as names"
    return [(out, f"{how}; sample rate {baked.fps:g}; channels in order: {', '.join(names.values())}")]
