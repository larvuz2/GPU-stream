# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Simulate V28 (`run.py`) and draw it with Cycles.

The camera never moves here, so only what moves is drawn again: one plate of
the whole run without marbles, then for every frame the rectangles around the
marbles and the rising stopper that `camera.py`'s virtual camera will see, at
the plate's size and with its seed. `make.py` pastes them over the plate and
moves that camera across the result.

    /opt/moody-tools/bin/python render.py OUT [--from N] [--to N] [--test N]

OUT receives `plate.png`, `tiles/`, and `run.json` (marble positions per frame
and the tiles' places). A tile already in OUT is not drawn again, so a stopped
render resumes; delete the newest of them first, which may be half written.
"""

import argparse
import json
import math
import os
import random
from pathlib import Path

import bpy
import mathutils

import camera
import run

SCALE = 1.5
WIDTH, HEIGHT = 2025, 3600
VIEW_BOTTOM, VIEW_HEIGHT, DISTANCE = -0.45, 11.25, 34.0
FONT = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"


def linear(value: int) -> tuple:
    """An sRGB hex color as the linear RGBA Blender takes."""
    channels = [((value >> shift) & 255) / 255 for shift in (16, 8, 0)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels) + (1.0,)


def material(name: str, color: int, rough: float = 0.5, metal: float = 0.0, coat: float = 0.0):
    """A principled material."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = linear(color)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Coat Weight"].default_value = coat
    return mat


def banded(name: str, dark: int, light: int, scale, rough: float, metal: float = 0.0, coat: float = 0.0, distortion: float = 3.0):
    """A material striped by distorted waves in object space: wood grain, or the swirl in a marble."""
    mat = material(name, light, rough, metal, coat)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = scale
    wave = nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1.0
    wave.inputs["Distortion"].default_value = distortion
    wave.inputs["Detail"].default_value = 2.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = linear(dark)
    ramp.color_ramp.elements[1].color = linear(light)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.65
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def paint(obj, mat) -> None:
    """Give `obj` its one material."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def scenery(name: str, center, size, mat, bevel: float = 0.02, tilt: float = 0.0):
    """A painted box the marbles never touch."""
    obj = run.cube(name, center, size, tilt, bevel)
    paint(obj, mat)
    return obj


def rod(start, end, radius: float, mat) -> None:
    """A round bar between two points."""
    a, b = mathutils.Vector(start), mathutils.Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=(b - a).length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    paint(obj, mat)


def words(text: str, size: float, center, mat) -> None:
    """Raised lettering facing the camera."""
    curve = bpy.data.curves.new(text, "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y = text, size, "CENTER", "CENTER"
    curve.font = bpy.data.fonts.load(FONT, check_existing=True)
    curve.extrude, curve.bevel_depth = 0.035, 0.006
    obj = bpy.data.objects.new(text, curve)
    bpy.context.collection.objects.link(obj)
    obj.location, obj.rotation_euler = center, (math.radians(90), 0, 0)
    obj.data.materials.append(mat)


def dress(parts: dict) -> None:
    """Materials, the board and its trim, the title, the lights, and the camera."""
    random.seed(28)
    oak = banded("oak", 0x9a5f33, 0xd09a62, (0.5, 3.0, 9.0), 0.38, coat=0.3)
    walnut = banded("walnut", 0x4a2a1a, 0x7a4a2c, (2.5, 2.0, 0.25), 0.4, coat=0.3, distortion=1.5)
    brass = material("brass", 0xd9a94e, 0.25, 1.0)
    board = material("board", 0x17465c, 0.75)
    hole = material("hole", 0x0b222d, 0.9)
    cream = material("cream", 0xf6ecd6, 0.55)
    ink = material("ink", 0x14202b, 0.35)
    red = material("red", 0xd1493f, 0.35, coat=0.4)
    deep = material("deep", 0x8c1610, 0.6)

    for obj in parts["ramps"]:
        paint(obj, oak)
    for obj in parts["walls"] + parts["tray"]:
        paint(obj, walnut)
    paint(parts["stopper"], red)

    scenery("board", (0, 0.45, 5.4), (8, 0.2, 13), board, 0)
    peg = bpy.data.meshes.new("peg")
    bpy.ops.mesh.primitive_circle_add(vertices=16, radius=0.035, fill_type="NGON")
    disc = bpy.context.object
    peg = disc.data
    bpy.data.objects.remove(disc)
    peg.materials.append(hole)
    for column in range(-9, 10):
        for row in range(-2, 33):
            obj = bpy.data.objects.new("hole", peg)
            bpy.context.collection.objects.link(obj)
            obj.location = (column * 0.36, 0.345, row * 0.36)
            obj.rotation_euler = (math.radians(90), 0, 0)

    for x0, z0, x1, z1 in run.RAMPS:
        for share in (0.14, 0.86):
            x, z = x0 + (x1 - x0) * share, z0 + (z1 - z0) * share
            rod((x, 0.36, z - 0.2), (x, 0.0, z - 0.14), 0.045, brass)
        for share in (0.04, 0.96):
            x, z = x0 + (x1 - x0) * share, z0 + (z1 - z0) * share
            rod((x, -0.23, z - 0.06), (x, -0.21, z - 0.06), 0.028, brass)
    for side in (-1, 1):
        for x0, z0, _, z1 in run.RAMPS:
            scenery("chime", (side * 2.545, 0, (z0 if x0 * side > 0 else z1) + 0.2), (0.025, 0.36, 0.42), brass, 0.008)
    for x in (-2.335, -1.885):
        rod((x, 0, 8.45), (x, 0, 10.4), 0.028, brass)

    scenery("plaque", (-0.08, 0.02, 2.02), (3.7, 0.3, 0.92), cream, 0.06)
    words("OPEN", 0.27, (-0.08, -0.145, 2.28), deep)
    words("moody.tools", 0.47, (-0.08, -0.145, 1.9), ink)
    for x in (-1.78, 1.62):
        rod((x, -0.15, 2.29), (x, -0.13, 2.29), 0.04, brass)

    colors = [(0x9c1f2e, 0xff5d5d), (0x0d5c63, 0x55d6c2), (0x4a2a8c, 0xb99cff), (0x1e6b2a, 0x9be36b)]
    for index, marble in enumerate(parts["marbles"]):
        if index < 4:
            paint(marble, banded(f"glass{index}", *colors[index], (3.5, 3.5, 5.0), 0.08, coat=1.0, distortion=6.0))
        else:
            paint(marble, banded("gold", 0xc98a1b, 0xffdc73, (3.0, 3.0, 4.0), 0.16, metal=1.0))

    scene = bpy.context.scene
    camera = bpy.data.cameras.new("camera")
    camera.sensor_fit = "VERTICAL"
    camera.angle_y = 2 * math.atan(VIEW_HEIGHT / 2 / DISTANCE)
    view = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(view)
    view.location = (0, -DISTANCE, VIEW_BOTTOM + VIEW_HEIGHT / 2)
    view.rotation_euler = (math.radians(90), 0, 0)
    scene.camera = view

    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = linear(0xaebfd4)
    background.inputs["Strength"].default_value = 0.45
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.6, (1.0, 0.9, 0.76), math.radians(8)
    lamp = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler = mathutils.Vector((0.45, 0.8, -0.6)).to_track_quat("-Z", "Y").to_euler()
    for x, z, color, power in ((-3.0, 9.5, (1.0, 0.72, 0.45), 110), (3.0, 1.2, (0.45, 0.65, 1.0), 70), (0.0, 2.6, (1.0, 0.85, 0.65), 18)):
        light = bpy.data.lights.new("area", "AREA")
        light.energy, light.color, light.size = power, color, 1.6
        obj = bpy.data.objects.new("area", light)
        scene.collection.objects.link(obj)
        obj.location = (x, -2.2, z)
        obj.rotation_euler = mathutils.Vector((-x * 0.3, 2.2, 0)).to_track_quat("-Z", "Y").to_euler()

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.seed = 28
    scene.cycles.max_bounces = 4
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.view_settings.view_transform = "Standard"
    scene.render.use_persistent_data = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.image_settings.file_format = "PNG"


def pixel(x: float, y: float, z: float) -> tuple[float, float]:
    """Where a point of the run lands on the plate."""
    scale = DISTANCE / (DISTANCE + y)
    unit = HEIGHT / VIEW_HEIGHT
    middle = VIEW_BOTTOM + VIEW_HEIGHT / 2
    return WIDTH / 2 + x * scale * unit, HEIGHT / 2 - (z - middle) * scale * unit


def around(x: float, y: float, left: int, up: int, right: int, down: int) -> tuple:
    """The plate's rectangle around a pixel, the margins given for a 1350x2400 plate."""
    return (max(0, int(x - left * SCALE)), max(0, int(y - up * SCALE)),
            min(WIDTH, int(x + right * SCALE)), min(HEIGHT, int(y + down * SCALE)))


def merge(boxes: list) -> list:
    """Join rectangles that touch, so no pixel is drawn twice."""
    boxes = [list(b) for b in boxes]
    joined = True
    while joined:
        joined = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                    boxes[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del boxes[j]
                    joined = True
                    break
            if joined:
                break
    return boxes


def draw(path: Path, box=None) -> None:
    """Render the whole plate, or only `box` of it (left, top, right, bottom in pixels)."""
    settings = bpy.context.scene.render
    settings.use_border = settings.use_crop_to_border = box is not None
    if box is not None:
        settings.border_min_x, settings.border_max_x = box[0] / WIDTH, box[2] / WIDTH
        settings.border_min_y, settings.border_max_y = 1 - box[3] / HEIGHT, 1 - box[1] / HEIGHT
    settings.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    """Simulate, then draw the plate and the tiles of the frames asked for."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out")
    parser.add_argument("--from", dest="first", type=int, default=1)
    parser.add_argument("--to", dest="last", type=int, default=run.FRAMES)
    parser.add_argument("--test", type=int)
    args = parser.parse_args()
    out = Path(args.out)
    (out / "tiles").mkdir(parents=True, exist_ok=True)

    parts = run.build()
    tracks, rose = run.simulate(parts)
    scene = bpy.context.scene
    stopper = parts["stopper"]
    heights = [run.TITLE_TOP - 0.4 + min(1.0, max(0, f - rose) / 8) * (run.rest_z(0.75) - run.TITLE_TOP + 0.4) for f in range(1, run.FRAMES + 1)]
    bpy.ops.rigidbody.world_remove()
    for obj in [*parts["marbles"], stopper]:
        obj.animation_data_clear()
    for obj in list(scene.objects):
        if obj.name.startswith("guard"):
            bpy.data.objects.remove(obj)
    dress(parts)

    def place(frame: int) -> None:
        for marble, track in zip(parts["marbles"], tracks):
            marble.matrix_world = track[frame - 1]
        stopper.location.z = heights[frame - 1]

    if args.test:
        place(args.test)
        draw(out / f"test{args.test}.png")
        return

    if args.first == 1:
        place(1)
        for marble in parts["marbles"]:
            marble.hide_render = True
        stopper.hide_render = True
        draw(out / "plate.png")
        for obj in [*parts["marbles"], stopper]:
            obj.hide_render = False

    seen = camera.path([[list(t[f].translation) for t in tracks] for f in range(run.FRAMES)])
    frames = []
    for frame in range(1, run.FRAMES + 1):
        boxes = []
        for track in tracks:
            x, y = pixel(*track[frame - 1].translation)
            boxes.append(around(x, y, 75, 70, 110, 110))
        x, y = pixel(0.75, 0, heights[frame - 1])
        if rose and frame >= rose:
            boxes.append(around(x, y, 60, 80, 100, 80))
        left, top, right, bottom = (v * SCALE for v in seen[frame - 1])
        boxes = merge([b for b in boxes if b[2] - b[0] > 8 and b[3] - b[1] > 8])
        boxes = [b for b in boxes if b[0] < right and left < b[2] and b[1] < bottom and top < b[3]]
        frames.append({"tiles": boxes, "marbles": [list(t[frame - 1].translation) for t in tracks]})
    if args.first == 1:
        (out / "run.json").write_text(json.dumps({"rose": rose, "frames": frames}))

    drawn: dict = {}
    for frame in range(args.first, args.last + 1):
        place(frame)
        for index, box in enumerate(frames[frame - 1]["tiles"]):
            target = out / "tiles" / f"{frame:04d}_{index}.png"
            inside = []
            for number, track in enumerate(tracks):
                x, y = pixel(*track[frame - 1].translation)
                if box[0] - 60 < x < box[2] + 60 and box[1] - 60 < y < box[3] + 60:
                    inside.append((number, tuple(round(v, 3) for v in track[frame - 1].translation)))
            key = (tuple(box), tuple(inside), round(heights[frame - 1], 3))
            if target.exists():
                drawn[key] = target
            elif key in drawn:
                os.link(drawn[key], target)
            else:
                draw(target, box)
                drawn[key] = target


if __name__ == "__main__":
    main()
