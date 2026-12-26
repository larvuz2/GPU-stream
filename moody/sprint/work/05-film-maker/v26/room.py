# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V26, "A room that builds itself": plan, walls, furniture, evening light, the view from the sofa's side.

    /opt/moody-tools/bin/python room.py OUT_DIR [--frames 0,60,120] [--range FIRST END] [--samples 16]

The whole scene is made by this script in Blender and every object's arrival is a function of time, so a frame is
drawn alone: `pose(t)` places everything, then Cycles renders `OUT_DIR/f0000.png` at 810x1440. 17 s at 15 fps.

The film's clock and the build's clock differ (`script_time`): the film opens on the finished evening room, then
draws the plan in half a second. The opening and the held tail repeat frames drawn elsewhere (`drawn_as`), and a
frame already in `OUT_DIR` is not drawn again, so a stopped render resumes.
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS, SECONDS = 15, 17
OPENING, PLAN, SETTLED = 0.8, 0.5, 16.1
items: list[tuple[object, float, str, Vector, Vector]] = []


def linear(value: int) -> tuple[float, float, float, float]:
    """A `0xRRGGBB` sRGB color as the linear RGBA Blender's sockets take."""
    parts = [((value >> shift) & 255) / 255 for shift in (16, 8, 0)]
    return (*(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts), 1.0)


def material(color: int, rough: float = 0.65, glow: float = 0.0, metal: float = 0.0) -> bpy.types.Material:
    """One material for each distinct look, shared by every object that asks for it."""
    name = f"{color:06x}-{rough}-{glow}-{metal}"
    found = bpy.data.materials.get(name)
    if found:
        return found
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = linear(color)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if glow:
        shader.inputs["Emission Color"].default_value = linear(color)
        shader.inputs["Emission Strength"].default_value = glow
    return made


def add(obj: bpy.types.Object, color: int, at: float, how: str, **look: float) -> bpy.types.Object:
    """Give a new object its material and the moment and manner of its arrival."""
    obj.data.materials.append(material(color, **look))
    items.append((obj, at, how, obj.location.copy(), obj.scale.copy()))
    return obj


def box(center: tuple, size: tuple, color: int, at: float, how: str = "drop", bevel: float = 0.03, **look: float) -> bpy.types.Object:
    """A box of `size` around `center` with softened edges."""
    x, y, z = (s / 2 for s in size)
    points = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new("box")
    mesh.from_pydata(points, [], faces)
    obj = bpy.data.objects.new("box", mesh)
    obj.location = center
    bpy.context.collection.objects.link(obj)
    if bevel:
        modifier = obj.modifiers.new("bevel", "BEVEL")
        modifier.width = min(bevel, min(size) * 0.45)
        modifier.segments = 3
    return add(obj, color, at, how, **look)


def round_thing(kind: str, center: tuple, color: int, at: float, how: str = "drop", radius: float = 0.1,
                depth: float = 0.1, top: float = 0.0, **look: float) -> bpy.types.Object:
    """A smooth cylinder, cone, or ball."""
    if kind == "ball":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=center)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=radius, radius2=top, depth=depth, location=center, end_fill_type="NOTHING")
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=radius, depth=depth, location=center)
    obj = bpy.context.object
    for face in obj.data.polygons:
        face.use_smooth = kind != "cylinder"
    return add(obj, color, at, how, **look)


def build() -> None:
    """Every object of the room. The open sides face the camera (-y and +x); walls stand at +y and -x."""
    random.seed(26)
    # The plan, drawn in white lines on the slab, gone once the floor covers it.
    box((0, 0, -0.16), (5.4, 5.4, 0.2), 0x1d3f7a, -1, "still")
    # The display plinth under the slab, which fills the foot of the upright frame.
    box((0, 0, -0.56), (5.0, 5.0, 0.6), 0x6b4028, -1, "still", 0.08)
    box((0, 0, -1.01), (5.3, 5.3, 0.3), 0x2b2b30, -1, "still", 0.08)
    lines = [((0, 2.5), (5, 0.04)), ((0, -2.5), (5, 0.04)), ((-2.5, 0), (0.04, 5)), ((2.5, 0), (0.04, 5)),
             ((-0.6, 1.95), (2.3, 0.025)), ((-0.6, 1.05), (2.3, 0.025)), ((-1.75, 1.5), (0.025, 0.9)), ((0.55, 1.5), (0.025, 0.9)),
             ((-0.6, 0.55), (1.2, 0.025)), ((-0.6, -0.15), (1.2, 0.025)), ((-1.2, 0.2), (0.025, 0.7)), ((0.0, 0.2), (0.025, 0.7)),
             ((-2.15, -1.0), (0.025, 1.6)), ((-2.15, -1.8), (0.6, 0.025)), ((-2.15, -0.2), (0.6, 0.025))]
    for index, ((x, y), (w, d)) in enumerate(lines):
        box((x, y, -0.045), (w, d, 0.012), 0xf4f8ff, 0.05 + index * 0.09, "draw", 0, glow=1.2)
    # Floor planks sweep in.
    for row in range(14):
        y = -2.5 + 5 / 14 * (row + 0.5)
        x = -2.5
        while x < 2.49:
            w = min(random.uniform(1.0, 1.9), 2.5 - x)
            shade = random.choice([0xb9814f, 0xc48d59, 0xad7545, 0xbd8854])
            box((x + w / 2, y, -0.02), (w - 0.012, 5 / 14 - 0.012, 0.05), shade, 2.2 + row * 0.09 + random.random() * 0.15, "slide", 0.006, rough=0.45)
            x += w
    # Walls rise; the back one has a window.
    wall = 0xe9dcc6
    box((-2.6, 0.05, 1.4), (0.2, 5.1, 2.8), 0x87a28b, 3.6, "grow", 0.02)
    box((-1.75, 2.6, 1.4), (1.5, 0.2, 2.8), wall, 3.9, "grow", 0.02)
    box((1.85, 2.6, 1.4), (1.3, 0.2, 2.8), wall, 4.1, "grow", 0.02)
    box((0.1, 2.6, 0.5), (2.2, 0.2, 1.0), wall, 4.3, "grow", 0.02)
    box((0.1, 2.6, 2.55), (2.2, 0.2, 0.5), wall, 4.9, "drop", 0.02)
    for x, z, w, h in ((0.1, 1.03, 2.3, 0.07), (0.1, 2.28, 2.3, 0.07), (-1.0, 1.65, 0.07, 1.3), (1.2, 1.65, 0.07, 1.3), (0.1, 1.65, 0.05, 1.3)):
        box((x, 2.5, z), (w, 0.1, h), 0xfaf6ee, 5.2, "pop", 0.01)
    # Rug, sofa, cushions.
    round_thing("cylinder", (0.0, 0.3, 0.02), 0xc8553d, 6.0, "pop", radius=1.5, depth=0.025, rough=0.95)
    round_thing("cylinder", (0.0, 0.3, 0.028), 0xf2cc8f, 6.2, "pop", radius=1.15, depth=0.025, rough=0.95)
    sofa = 0x2f6f73
    box((-0.6, 1.55, 0.3), (2.3, 0.9, 0.34), sofa, 6.6, bevel=0.1, rough=0.9)
    box((-0.6, 1.92, 0.75), (2.3, 0.24, 0.75), sofa, 6.85, bevel=0.11, rough=0.9)
    for x in (-1.68, 0.48):
        box((x, 1.5, 0.56), (0.24, 0.9, 0.36), sofa, 7.05, bevel=0.1, rough=0.9)
    for x in (-1.1, -0.1):
        box((x, 1.45, 0.53), (0.96, 0.66, 0.17), 0x3d8a8e, 7.3, bevel=0.08, rough=0.9)
    for x, color, at in ((-1.3, 0xf4a261, 7.55), (0.1, 0xfaf3e0, 7.7)):
        cushion = box((x, 1.7, 0.83), (0.48, 0.18, 0.44), color, at, bevel=0.09, rough=0.9)
        cushion.rotation_euler = (math.radians(-12), math.radians(random.uniform(-8, 8)), 0)
    for x in (-1.6, 0.4):
        for y in (1.2, 1.9):
            box((x, y, 0.07), (0.08, 0.08, 0.14), 0x3a2a1c, 6.5)
    # Coffee table with a cup and two books.
    box((-0.6, 0.2, 0.42), (1.2, 0.68, 0.07), 0x6b4028, 8.2, rough=0.35)
    for x in (-1.1, -0.1):
        for y in (-0.05, 0.45):
            box((x, y, 0.2), (0.07, 0.07, 0.38), 0x2b2b30, 8.0)
    box((-0.85, 0.2, 0.48), (0.34, 0.25, 0.05), 0xe63946, 8.55)
    box((-0.83, 0.21, 0.525), (0.3, 0.22, 0.04), 0xf1faee, 8.7)
    round_thing("cylinder", (-0.3, 0.12, 0.525), 0xfaf6ee, 8.85, radius=0.065, depth=0.12, rough=0.2)
    # Bookshelf on the left wall, filled book by book.
    for z in (0.1, 0.65, 1.2, 1.75):
        box((-2.33, -1.0, z), (0.34, 1.6, 0.05), 0x6b4028, 9.0 + z * 0.15)
    for y in (-1.8, -0.2):
        box((-2.33, y, 0.93), (0.34, 0.05, 1.72), 0x6b4028, 8.9)
    count = 0
    for z in (0.13, 0.68, 1.23):
        y = -1.74
        while y < -0.3:
            w, h = random.uniform(0.05, 0.11), random.uniform(0.3, 0.46)
            color = random.choice([0xe63946, 0xf4a261, 0x457b9d, 0xf1faee, 0x2a9d8f, 0xe9c46a, 0x7b4fd6])
            box((-2.3, y + w / 2, z + h / 2), (0.24, w - 0.008, h), color, 9.5 + count * 0.045, "drop", 0.008)
            y += w
            count += 1
            if random.random() < 0.08:
                y += 0.13
    # Plant.
    round_thing("cone", (1.85, 1.95, 0.28), 0xc8704a, 10.6, radius=0.22, top=0.3, depth=0.55)
    round_thing("cylinder", (1.85, 1.95, 0.5), 0x3a2a1c, 10.7, radius=0.27, depth=0.03)
    for index in range(34):
        a, z = index * 2.4, 0.65 + index * 0.033
        r = 0.34 * math.sin(math.pi * (index + 3) / 40)
        leaf = round_thing("ball", (1.85 + r * math.cos(a), 1.95 + r * math.sin(a), z), random.choice([0x3f7d4e, 0x5a9e5f, 0x2f6b45]),
                           10.85 + index * 0.025, "pop", radius=0.19)
        leaf.scale = (1.0, 0.55, 0.22)
        leaf.rotation_euler = (math.radians(random.uniform(-25, 25)), math.radians(-25), a)
        items[-1] = (leaf, items[-1][1], "pop", leaf.location.copy(), leaf.scale.copy())
    # Pictures, and a floor lamp beside the sofa.
    for x, z, w, h, color, at in ((-1.8, 1.75, 0.62, 0.82, 0xe07a5f, 11.6), (1.85, 1.75, 0.7, 0.55, 0x457b9d, 11.8)):
        box((x, 2.48, z), (w, 0.04, h), 0x2b2b30, at, "pop")
        box((x, 2.455, z), (w - 0.09, 0.02, h - 0.09), 0xfaf3e0, at + 0.05, "pop", 0)
        round_thing("ball", (x, 2.45, z), color, at + 0.15, "pop", radius=min(w, h) * 0.27).scale = (1, 0.08, 1)
        items[-1] = (items[-1][0], at + 0.15, "pop", items[-1][3], Vector((1, 0.08, 1)))
    round_thing("cylinder", (-2.1, 1.85, 0.03), 0x2b2b30, 12.0, radius=0.22, depth=0.04)
    round_thing("cylinder", (-2.1, 1.85, 0.85), 0xc9a227, 12.1, radius=0.025, depth=1.65, metal=1.0, rough=0.3)
    round_thing("cone", (-2.1, 1.85, 1.75), 0xfff0d0, 12.25, radius=0.32, top=0.2, depth=0.34, glow=0.7)


def ease_out_back(u: float) -> float:
    """Overshoot a little and settle."""
    return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2


def smooth(a: float, b: float, t: float) -> float:
    """0 before `a`, 1 after `b`, eased between."""
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def script_time(t: float) -> float:
    """The build's clock at film time `t`, for `t` after the opening: the plan is hurried, the rest runs true."""
    if t < OPENING + PLAN:
        return (t - OPENING) / PLAN * 1.8
    return t + 0.9


def drawn_as(frame: int) -> int:
    """The frame whose picture `frame` shows: the opening borrows the evening push-in, the tail holds still."""
    if frame < round(OPENING * FPS):
        return frame + round(14.2 * FPS)
    return min(frame, round(SETTLED * FPS))


def pose(t: float, camera: bpy.types.Object, sun: bpy.types.Light, sky: bpy.types.Node, lamp: bpy.types.Light, window: bpy.types.Light) -> None:
    """Put every object, the camera, and the lights where they are at `t` seconds."""
    for obj, at, how, home, scale in items:
        obj.hide_render = t < at
        if t < at:
            continue
        obj.location, obj.scale = home, scale
        u = min(1.0, (t - at) / {"drop": 0.55, "slide": 0.5, "grow": 0.8, "pop": 0.45, "draw": 0.4, "still": 1}[how])
        if how == "drop":
            fall = min(1.0, u / 0.72)
            bounce = 0.12 * math.sin(math.pi * (u - 0.72) / 0.28) if u > 0.72 else 0.0
            obj.location = home + Vector((0, 0, 2.6 * (1 - fall * fall) + bounce))
        elif how == "slide":
            obj.location = home + Vector((6 * (1 - u) ** 3, 0, 0.3 * (1 - u)))
        elif how == "grow":
            k = max(0.01, ease_out_back(u))
            obj.scale = (scale.x, scale.y, scale.z * k)
            obj.location = Vector((home.x, home.y, home.z * k))
        elif how == "pop":
            obj.scale = scale * max(0.01, ease_out_back(u))
        elif how == "draw":
            long_x = obj.dimensions.x >= obj.dimensions.y
            obj.scale = (scale.x * max(0.01, u), scale.y, scale.z) if long_x else (scale.x, scale.y * max(0.01, u), scale.z)
    # From straight above the plan, round to three quarters, then in close as the lamp comes on.
    swing, close = smooth(2.0, 5.5, t), smooth(13.0, 17.0, t)
    elevation = math.radians(88 - 49 * swing - 9 * close)
    azimuth = math.radians(-90 + 40 * swing + 10 * smooth(5.5, 13, t) - 14 * close)
    distance = 13.5 + 0.7 * swing - 0.2 * close
    target = Vector((0, 0, 0.2)).lerp(Vector((0, 0.15, 0.95)), swing).lerp(Vector((-0.5, 0.9, 0.85)), close)
    offset = Vector((math.cos(elevation) * math.cos(azimuth), math.cos(elevation) * math.sin(azimuth), math.sin(elevation)))
    camera.location = target + offset * distance
    camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    evening = smooth(12.4, 14.4, t)
    sun.energy = 3.2 * (1 - 0.93 * evening)
    sun.color = tuple(a + (b - a) * evening for a, b in zip((1.0, 0.93, 0.82), (1.0, 0.45, 0.25)))
    day, dusk = linear(0xf6d9b8), linear(0x141a3c)
    sky.inputs["Color"].default_value = tuple(a + (b - a) * evening for a, b in zip(day, dusk))
    sky.inputs["Strength"].default_value = 0.75 - 0.3 * evening
    lamp.energy = 110 * smooth(13.2, 13.5, t)
    window.energy = 45 * evening


def stage(samples: int) -> tuple:
    """The empty scene's camera, lights, sky, and render settings."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 810, 1440
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens = 55
    camera.data.sensor_fit = "VERTICAL"
    camera.data.sensor_height = 44
    scene.collection.objects.link(camera)
    scene.camera = camera
    lights = []
    for name, kind, place in (("sun", "SUN", (0, 0, 5)), ("lamp", "POINT", (-2.05, 1.8, 1.72)), ("window", "AREA", (0.1, 3.0, 1.7))):
        data = bpy.data.lights.new(name, kind)
        obj = bpy.data.objects.new(name, data)
        obj.location = place
        scene.collection.objects.link(obj)
        lights.append((obj, data))
    lights[0][0].rotation_euler = (math.radians(38), math.radians(28), 0)
    lights[0][1].angle = math.radians(8)
    lights[1][1].color = (1.0, 0.62, 0.3)
    lights[1][1].shadow_soft_size = 0.15
    lights[2][0].rotation_euler = (math.radians(-90), 0, 0)
    lights[2][1].size = 2.0
    lights[2][1].color = (0.35, 0.5, 1.0)
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    return camera, lights[0][1], world.node_tree.nodes["Background"], lights[1][1], lights[2][1]


def main() -> None:
    """Build the room and render the frames asked for."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("--frames")
    parser.add_argument("--range", nargs=2, type=int, default=[0, FPS * SECONDS])
    parser.add_argument("--samples", type=int, default=8)
    arguments = parser.parse_args(sys.argv[1:])
    staged = stage(arguments.samples)
    build()
    asked = [int(f) for f in arguments.frames.split(",")] if arguments.frames else range(*arguments.range)
    for frame in sorted({drawn_as(f) for f in asked}):
        path = Path(arguments.out) / f"f{frame:04d}.png"
        if path.exists():
            continue
        pose(script_time(frame / FPS), *staged)
        bpy.context.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print("done", frame, flush=True)


if __name__ == "__main__":
    main()
