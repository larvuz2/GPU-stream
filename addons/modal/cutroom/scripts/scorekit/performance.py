# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A note as it is played: when, how long, which key, and how hard. What the notation makes and the instruments take."""

from __future__ import annotations

from dataclasses import dataclass

REFERENCE_DB = -14.0
"""How loud a note at velocity 127 is, in LUFS over its loudest moment, whatever plays it."""


@dataclass(frozen=True)
class Note:
    """One note of a track, in seconds from the start of the score."""

    start: float
    length: float
    """How long the key is down."""
    key: int
    velocity: int
    rings: float = 0.0
    """How much longer it sounds, the pedal holding it after the key is let go."""

    @property
    def hertz(self) -> float:
        """The pitch of its key in equal temperament at A = 440."""
        return 440 * 2 ** ((self.key - 69) / 12)

    @property
    def end(self) -> float:
        """When it stops being held, by the key or the pedal."""
        return self.start + self.length + self.rings
