# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The cold-open check: ``/opt/moody-tools/bin/python -m unittest test_speech`` in this folder."""

from __future__ import annotations

import unittest

import numpy as np
import speech


class CutTests(unittest.TestCase):
    """Two spoken lines, one from 1 to 2 seconds and one from 3 to 4."""

    spoken = [(1.0, 2.0, "one"), (3.0, 4.0, "two")]

    def test_a_cold_open_between_lines_is_clean(self) -> None:
        """Neither end inside a line, though a whole line lies within."""
        self.assertEqual(speech.cuts(self.spoken, 0.5, 2.5), [])

    def test_each_end_inside_a_line_is_named(self) -> None:
        """A start in one line and an end in the next are two faults."""
        self.assertEqual(len(speech.cuts(self.spoken, 1.5, 3.5)), 2)

    def test_a_long_quiet_parts_a_line_and_a_short_one_does_not(self) -> None:
        """At 100 samples a second: a pause of 0.1 s stays within a stretch, one of 0.5 s ends it."""
        audio = np.concatenate([np.ones(50), np.zeros(10), np.ones(40), np.zeros(50), np.ones(20)])
        self.assertEqual(speech.phrases(audio, 100), [(0.0, 0.99), (1.5, 1.69)])


if __name__ == "__main__":
    unittest.main()
