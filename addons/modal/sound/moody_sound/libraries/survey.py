# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Many patches measured in one process: what the index is built from.

Each patch plays one note of a few seconds through the plug-in, which stays
open between them, and `measure.describe` says what it is like. A patch that
fails or stays silent is given none, and is still listed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.libraries import measure, presets

HELD = 2.5
LENGTH = 4.0


def note(key: int, held: float = HELD) -> list[tuple[bytes, float]]:
    """One key pressed and let go."""
    return [(bytes([0x90, key, 96]), 0.0), (bytes([0x80, key, 0]), held)]


def measured(hosted: Any, rows: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    """The measures of each patch's note; a row has its `file`, a `key` to play, and what to `set`."""
    found: list[dict[str, Any] | None] = []
    for row in rows:
        try:
            if row.get("file"):
                file = Path(row["file"])
                hosted.load(presets.of_file(file), row["key"] if file.suffix == ".sfz" else None)
            for name, value in row.get("set", {}).items():
                scale = hosted.scale(name)
                scale.parameter.raw_value = scale.place(value)
            sound = hosted.play(note(row["key"]), round(LENGTH * hosted.rate), [])
            found.append(measure.describe(np.nan_to_num(sound), HELD, hosted.rate))
        except (ValueError, RuntimeError, OSError) as problem:
            print(f"{row.get('file')}: {problem}", file=sys.stderr)
            found.append(None)
    return found
