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
PRESS = 100
"""The pressure given to a patch that is silent without it, as those made for a keyboard that feels it are."""
SETTLE = 0.3
"""The seconds of nothing a patch that was silent is given before it is asked again."""


def note(key: int, held: float = HELD) -> list[tuple[bytes, float]]:
    """One key pressed and let go."""
    return [(bytes([0x90, key, 96]), 0.0), (bytes([0x80, key, 0]), held)]


def _heard(hosted: Any, midi: list[tuple[bytes, float]]) -> dict[str, float] | None:
    """The measures of what the patch that is loaded plays, none for silence."""
    return measure.describe(np.nan_to_num(hosted.play(midi, round(LENGTH * hosted.rate), [])), HELD, hosted.rate)


def measured(hosted: Any, rows: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    """The measures of each patch's note; a row has its `file`, a `key` to play, and what to `set`; `press` is given with those that needed pressure."""
    found: list[dict[str, Any] | None] = []
    for row in rows:
        try:
            if row.get("file"):
                file = Path(row["file"])
                hosted.load(presets.of_file(file), row["key"] if file.suffix == ".sfz" else None)
            for name, value in row.get("set", {}).items():
                scale = hosted.scale(name)
                scale.parameter.raw_value = scale.place(value)
            if row.get("set"):
                hosted.settle()
            said = _heard(hosted, note(row["key"]))
            if said is None:
                hosted.plugin([], duration=SETTLE, sample_rate=hosted.rate, reset=False)
                said = _heard(hosted, note(row["key"]))
            if said is None and (said := _heard(hosted, [(bytes([0xD0, PRESS]), 0.0), *note(row["key"])])):
                said["press"] = PRESS
            found.append(said)
        except (ValueError, RuntimeError, OSError) as problem:
            print(f"{row.get('file')}: {problem}", file=sys.stderr)
            found.append(None)
    return found
