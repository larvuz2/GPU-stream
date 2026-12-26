# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The cutting tool on a generated clip: ``/opt/moody-tools/bin/python -m unittest test_cut`` in this folder."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import cut


class CutTests(unittest.TestCase):
    """Openings cut from one 16 second test pattern with a tone."""

    @classmethod
    def setUpClass(cls) -> None:
        """Make the source once."""
        cls.folder = tempfile.TemporaryDirectory()
        root = Path(cls.folder.name)
        cls.source = root / "source.mp4"
        cut.run(
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30", "-f", "lavfi", "-i", "sine=frequency=440",
            "-t", "16", "-af", "volume=4dB", "-c:v", "libx264", "-preset", "ultrafast", "-b:v", "2M", "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.source),
        )  # fmt: skip
        spec = {
            "card": "T",
            "openings": [{"id": "a"}, {"id": "b", "headline": "Look at this"}, {"id": "c", "cold_open": {"from": 10, "seconds": 1.5}}],
            "cover": {"at": 3, "headline": "Cover"},
        }
        cls.out = root / "out"
        cls.rows = {row["opening"]: row for row in cut.cut_all(cls.source, spec, cls.out)}

    @classmethod
    def tearDownClass(cls) -> None:
        """Drop the clips."""
        cls.folder.cleanup()

    def test_an_opening_with_no_change_is_the_source_itself(self) -> None:
        """Byte for byte."""
        self.assertEqual((self.out / "T-a.mp4").read_bytes(), self.source.read_bytes())

    def test_a_headline_keeps_the_length(self) -> None:
        """Only the picture changes."""
        self.assertAlmostEqual(self.rows["b"]["seconds"], self.rows["a"]["seconds"], delta=0.05)

    def test_a_cold_open_adds_its_seconds_in_front(self) -> None:
        """The whole video follows it."""
        self.assertAlmostEqual(self.rows["c"]["seconds"], self.rows["a"]["seconds"] + 1.5, delta=0.1)

    def test_a_cover_is_written(self) -> None:
        """With the card's name."""
        self.assertTrue((self.out / "T-cover.jpg").is_file())

    def test_a_headline_outside_the_safe_box_is_refused(self) -> None:
        """Too high would sit under the network's own bar."""
        with self.assertRaises(ValueError):
            cut.headline_picture("Look", 100, self.out / "refused.png")


if __name__ == "__main__":
    unittest.main()
