# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A Python script for Blender that writes each lane as an F-curve on whatever it names.

A lane's place is a data path as Blender shows it under `bpy.data`:

    objects["Cube"].scale                lights["Key"].energy
    objects["Cube"].location[2]          cameras["Camera"].lens
    materials["Glow"].node_tree.nodes["Emission"].inputs["Strength"].default_value

A vector without an index is set in all its parts, and a color in its red,
green, and blue. A key is put at the second it belongs to by the scene's own
frame rate, so the scene need not run at the rate that was baked. Cues become
markers on the timeline. Run it again and the same curves are written anew.
"""

from __future__ import annotations

import json
from pathlib import Path
from shlex import quote

from moody_sound.bake import Baked, Written, said, short
from moody_sound.cli import Wrong

ABOUT = "a Python script that sets F-curves on any data path: scale, light energy, a node's value, the camera"
ENDING = ".py"
CODE = '''"""Keys for Blender made from "%(title)s". Run it in the Text Editor, or:

    blender scene.blend --background --python %(name)s -- --save
"""

import json
import re
import sys

import bpy

TRACK = json.loads(%(track)r)


def owner(place):
    """The data-block a place belongs to, with the rest of its path in Blender's own spelling, which alone an F-curve moves."""
    found = re.fullmatch(r"(\\w+)\\[(['\\"])(.+?)\\2\\]\\.?(.+)", place)
    if not found:
        raise SystemExit(f'{place} is no place such as objects["Cube"].scale')
    kind, _, name, rest = found.groups()
    block = getattr(bpy.data, kind, {}).get(name)
    if block is None:
        have = ", ".join(made.name for made in getattr(bpy.data, kind, []))
        raise SystemExit(f'there is no {kind}["{name}"]; there is: {have or "none"}')
    parts = re.findall(r"(?:[^.\\[]|\\[[^\\]]*\\])+", rest)
    while len(parts) > 1:
        deeper = next((n for n in range(1, len(parts)) if isinstance(block.path_resolve(".".join(parts[:n])), bpy.types.ID)), None)
        if deeper is None:
            break
        block, parts = block.path_resolve(".".join(parts[:deeper])), parts[deeper:]
    last, index = re.fullmatch(r"(.+?)(\\[\\d+\\])?", parts[-1]).groups()
    if len(parts) > 1 and not last.startswith("["):
        last = block.path_resolve(".".join(parts[:-1])).path_from_id(last)
    return block, last + (index or "")


def curve(block, path, index):
    """An empty F-curve, by whichever way this Blender keeps them."""
    block.keyframe_insert(data_path=path, index=index, frame=0)
    action = block.animation_data.action
    if hasattr(action, "fcurve_ensure_for_datablock"):
        made = action.fcurve_ensure_for_datablock(block, path, index=max(index, 0))
    else:
        made = action.fcurves.find(path, index=max(index, 0))
    made.keyframe_points.clear()
    return made


scene = bpy.context.scene
rate = scene.render.fps / scene.render.fps_base
times = [scene.frame_start + n / TRACK["fps"] * rate for n in range(TRACK["frames"])]
for place, values in TRACK["lanes"]:
    block, path = owner(place)
    single = re.fullmatch(r"(.+)\\[(\\d+)\\]", path)
    try:
        held = block.path_resolve(path)
    except ValueError as problem:
        raise SystemExit(f"{place}: {problem}")
    if single:
        path, indexes = single[1], [int(single[2])]
    elif hasattr(held, "__len__"):
        indexes = list(range(min(3, len(held))))
    else:
        indexes = [-1]
    for index in indexes:
        made = curve(block, path, index)
        made.keyframe_points.add(len(values))
        made.keyframe_points.foreach_set("co", [part for key in zip(times, values) for part in key])
        made.keyframe_points.foreach_set("interpolation", [bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value] * len(values))
        made.update()
    print(f"{place}: {len(values)} keys, {min(values):g} to {max(values):g}")
for second, name in TRACK["cues"]:
    old = scene.timeline_markers.get(name)
    if old:
        scene.timeline_markers.remove(old)
    scene.timeline_markers.new(name, frame=round(scene.frame_start + second * rate))
scene.frame_set(scene.frame_start)
if "--save" in sys.argv:
    bpy.ops.wm.save_mainfile()
'''


def write(baked: Baked, out: Path) -> Written:
    """Writes the script."""
    for name in baked.values:
        if "[" not in baked.place(name):
            raise Wrong(f"""say where {name} goes in the scene: --bind '{name}=objects["Cube"].scale'""")
    lanes = [[baked.place(name), short(row)] for name, row in baked.values.items()]
    track = json.dumps({"fps": baked.fps, "frames": baked.frames, "lanes": lanes, "cues": baked.cues}, separators=(",", ":"))
    out.write_text(CODE % {"title": said(baked.control.title), "name": said(out.name), "track": track}, encoding="utf-8")
    return [(out, f"blender scene.blend --background --python {quote(str(out))} -- --save")]
