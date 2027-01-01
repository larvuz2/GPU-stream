# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A table: a row a frame, with the frame, its second, and every lane."""

from __future__ import annotations

from pathlib import Path

from moody_sound.bake import Baked, Written, short

ABOUT = "a table, a row a frame"
ENDING = ".csv"


def write(baked: Baked, out: Path) -> Written:
    """Writes the table."""
    names = ['"' + name.replace('"', '""') + '"' if set(name) & set(',"\n') else name for name in baked.values]
    rows = zip(*(short(row) for row in baked.values.values()), strict=True)
    lines = [",".join(["frame", "seconds", *names])]
    lines += [",".join([str(frame), f"{frame / baked.fps:.6f}", *(f"{value:g}" if isinstance(value, int) else repr(value) for value in row)]) for frame, row in enumerate(rows)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [(out, f"a row a frame at {baked.fps:g} fps")]
