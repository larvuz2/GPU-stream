# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The atlas's mappings that can be run on a sound and on a picture with one set of knobs (`core`).

`rows` holds those along a row of pixels or samples, `levels` those on the
values, and `times` those over time. A mapping that is a way of working and no
operation, such as a group bus or a clip launched on a grid, is not among
them: `moody-sound maps` says what to do for it.
"""

from __future__ import annotations

from moody_sound.operations import levels, rows, times
from moody_sound.operations.core import Operation

OPERATIONS: dict[int, Operation] = {made.number: made for made in sorted([*rows.OPERATIONS, *levels.OPERATIONS, *times.OPERATIONS], key=lambda made: made.number)}
"""Every operation by its mapping's number."""


def operation(word: str) -> Operation | None:
    """An operation by its number or its name."""
    if word.isdigit():
        return OPERATIONS.get(int(word))
    return next((made for made in OPERATIONS.values() if made.name == word), None)
