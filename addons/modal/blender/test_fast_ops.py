# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The replaced operators (`fast_ops.py`) against Blender's own, in a real Blender (`BLENDER`, else `blender` on the path).

`same_scene.py` runs one script both ways; this skips, saying so, where there is no Blender.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest


def test_a_script_leaves_the_same_scene_with_its_slow_operators_replaced() -> None:
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender is None:
        pytest.skip("no Blender: set BLENDER to a Blender 5.2 binary, or put blender on the path")
    script = Path(__file__).with_name("same_scene.py")
    ran = subprocess.run(
        [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)], capture_output=True, text=True, timeout=600
    )
    said = [line for line in ran.stdout.splitlines() if line.startswith(("DIFFERS", "COMPARED"))]
    assert ran.returncode == 0, ran.stdout[-1500:]
    assert said[-1].startswith("COMPARED") and int(said[-1].split()[1]) > 40
    assert [line for line in said if line.startswith("DIFFERS")] == []
