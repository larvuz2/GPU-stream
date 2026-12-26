# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Time five Cycles frames with persistent data off or on, and keep them for comparison.

    /opt/moody-tools/bin/python persistent_data.py FOLDER off|on
"""

import math
import sys
import time

import bpy

folder, keep = sys.argv[-2], sys.argv[-1] == "on"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("World")
material = bpy.data.materials.new("Plain")
for i in range(6):
    bpy.ops.mesh.primitive_monkey_add(location=(math.cos(i) * 3, math.sin(i) * 3, 0))
    head = bpy.context.object
    head.data.materials.append(material)
    head.modifiers.new("Subdivision", "SUBSURF").render_levels = 5
bpy.ops.object.light_add(type="SUN", rotation=(0.6, 0.3, 0))
pivot = bpy.data.objects.new("Pivot", None)
scene.collection.objects.link(pivot)
bpy.ops.object.camera_add(location=(0, -11, 3), rotation=(1.3, 0, 0))
scene.camera = bpy.context.object
scene.camera.parent = pivot
pivot.keyframe_insert("rotation_euler", frame=1)
pivot.rotation_euler = (0, 0, 1)
pivot.keyframe_insert("rotation_euler", frame=9)
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising = 16, True
scene.render.resolution_x, scene.render.resolution_y = 270, 480
scene.render.use_persistent_data = keep
seconds = []
for frame in range(1, 6):
    scene.frame_set(frame)
    scene.render.filepath = f"{folder}/{'on' if keep else 'off'}_{frame}.png"
    started = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    seconds.append(round(time.perf_counter() - started, 2))
print("persistent data", "on" if keep else "off", seconds)
