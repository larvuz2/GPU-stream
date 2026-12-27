# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Photographs Blender's own window on the block and its two outlines, before the cut:

`xvfb-run -s "-screen 0 1600x1200x24" blender --factory-startup --window-geometry 0 0 1600 1200 --python window.py --
<block.obj>`, then photograph the screen with ImageMagick's `import -window root window.png`. The block, the outlines, and the table come from `scene.py`; they are shown from the
corner that sees both, and the window is left open.
"""

from __future__ import annotations

import sys

import bpy
from mathutils import Euler

ROOM = sys.argv[sys.argv.index("--") + 1]
bpy.context.preferences.view.show_splash = False


def arrange() -> None:
    """Bring in the block in place of the default cube."""
    for each in list(bpy.data.objects):
        bpy.data.objects.remove(each)
    bpy.ops.wm.obj_import(filepath=ROOM)
    bpy.ops.object.select_all(action="DESELECT")
    for area in bpy.context.window.screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        space.shading.type = "SOLID"
        space.shading.color_type = "OBJECT"
        for each in bpy.data.objects:
            stem = each.name.split(".")[0]
            each.color = (0.0, 0.55, 0.5, 1) if stem == "line" else (0.16, 0.08, 0.04, 1) if stem == "table" else (0.55, 0.40, 0.27, 1)
        view = space.region_3d
        view.view_perspective = "PERSP"
        view.view_location = (0, 0, 0.42)
        view.view_distance = 2.5
        view.view_rotation = Euler((1.22, 0, 0.62)).to_quaternion()


def start() -> None:
    """Arrange the window and leave it open: `xwd` photographs the screen, since Blender's own screenshot of a software
    GL window comes out black."""
    arrange()


bpy.app.timers.register(start, first_interval=2.0, persistent=True)
