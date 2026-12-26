# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Blender skill's script for a clip in which little moves: its rectangles, their rounding, and their soft edge.

The script is a block of `moody/skills/blender/references/rendering.md`, read
from there as the agent reads it. What needs Blender (the renders themselves)
is not run here; `bpy` is a stand-in, so only the functions that touch no
scene are held. The two that work on pictures need NumPy, which the control
plane does not install, and are skipped without it.
"""

from __future__ import annotations

import ctypes
import importlib.util
import re
import sys
import types
from pathlib import Path

import pytest

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
needs_numpy = pytest.mark.skipif(not HAS_NUMPY, reason="NumPy is not installed")
PAGE = Path(__file__).resolve().parents[1] / "skills" / "blender" / "references" / "rendering.md"


@pytest.fixture
def script(monkeypatch) -> dict:
    """The page's script, run with no Blender: its functions by name."""
    monkeypatch.setitem(sys.modules, "bpy", types.ModuleType("bpy"))
    if not HAS_NUMPY:
        monkeypatch.setitem(sys.modules, "numpy", types.ModuleType("numpy"))
    blocks = [block for block in re.findall(r"```python\n(.*?)```", PAGE.read_text(), re.S) if "def changed(" in block]
    assert len(blocks) == 1
    names: dict = {"__name__": "moving_parts"}
    exec(compile(blocks[0], "moving_parts.py", "exec"), names)
    return names


def test_rectangles_that_touch_become_one_and_no_two_overlap(script):
    assert script["merge"]([[0, 0, 10, 10], [40, 40, 50, 50], [10, 5, 20, 12], [18, 12, 30, 41]]) == [[0, 0, 30, 41], [40, 40, 50, 50]]


def test_an_edge_lands_on_its_own_pixel_after_blender_rounds_it_down_in_single_precision(script):
    for size in (270, 540, 1080, 1350, 1920, 2400, 3840):
        for edge in range(size):
            low, _ = script["border"](edge, edge, size)
            assert int(ctypes.c_float(ctypes.c_float(low).value * size).value) == edge


@needs_numpy
def test_a_change_is_found_with_a_cell_to_spare_and_reaches_the_pictures_edge(script):
    import numpy as np

    still = np.zeros((40, 60, 4), np.float32)
    probe = still.copy()
    probe[20:24, 20:24] = 0.5
    assert script["changed"](probe, still, 240, 160) == [[64, 64, 112, 112]]
    probe = still.copy()
    probe[36:, 56:] = 0.5
    assert script["changed"](probe, still, 243, 161) == [[208, 128, 243, 161]]
    assert script["changed"](still, still, 240, 160) == []


@needs_numpy
def test_a_rectangle_is_laid_softly_inside_the_picture_and_whole_at_its_edge(script):
    import numpy as np

    under = np.zeros((40, 40, 4), np.float32)
    script["lay"](under, np.ones((30, 30, 4), np.float32), [0, 0, 30, 30])
    assert under[0, 0, 0] == 1 and under[15, 15, 0] == 1 and under[31, 31, 0] == 0
    assert 0 < under[15, 29, 0] < under[15, 25, 0] < 1
