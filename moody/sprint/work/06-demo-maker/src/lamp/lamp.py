# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V54's object and film, by Blender (`bpy`, Cycles): a desk lamp that bends, turns red, and turns around.

    /opt/moody-tools/bin/python lamp.py files <folder>
    /opt/moody-tools/bin/python lamp.py frames <folder> [frame ...]

`files` saves `desk-lamp.blend` and exports `desk-lamp.glb`, the two files the chat hands over, each with the
lamp alone: the arm has two joints and a tilting shade, each a named pivot to rotate. `frames` renders the film
at 30 fps, one thread a process so that several run side by side: the arm bends from the first frame, the paint turns red at `RED`, and the lamp turns once from
`TURN`. Only the part above the chat panel is rendered; the set is dark, so the rest reads as part of it.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 30
RED, TURN, TURNED, END = 4.9, 8.0, 11.2, 16.2
CLAY, PAINTED = 11.45, 12.75
ARM = 0.4
YAW = 0.55
MIDDLE = 0.2
CREAM = (0.78, 0.72, 0.6, 1)
PAINT = (0.62, 0.025, 0.012, 1)


def ease(x: float) -> float:
    """Smooth step of `x` held to 0..1."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def material(name: str, color: tuple, rough: float, metal: float = 0.0) -> bpy.types.Material:
    """A principled material of one color."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    return mat


def solid(name: str, rings: list, mat: bpy.types.Material, parent: bpy.types.Object, caps: tuple = (True, True)) -> bpy.types.Object:
    """An object turned about its own Z from `(radius, height)` rings, its ends closed where `caps` says."""
    n = 64
    verts = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for r, z in rings for i in range(n)]
    faces = [
        (a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i)
        for a in range(len(rings) - 1)
        for i in range(n)
    ]
    if caps[0]:
        faces.append(tuple(range(n))[::-1])
    if caps[1]:
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = len(face.vertices) == 4
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def pivot(name: str, parent: bpy.types.Object | None, at: tuple = (0, 0, 0)) -> bpy.types.Object:
    """A named empty that turns what hangs from it."""
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.05
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = at
    return obj


def knuckle(name: str, mat: bpy.types.Material, parent: bpy.types.Object) -> None:
    """A joint: a short drum across the arm, about the pivot."""
    drum = solid(name, [(0.03, -0.035), (0.036, -0.026), (0.036, 0.026), (0.03, 0.035)], mat, parent)
    drum.rotation_euler.x = math.pi / 2


class Lamp:
    """The lamp and the pose it takes."""

    def __init__(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.paint = material("lamp paint", CREAM, 0.28)
        brass = material("brass", (0.62, 0.4, 0.13, 1), 0.25, 1)
        inside = material("shade inside", (0.9, 0.82, 0.65, 1), 0.6)
        glow = material("bulb", (1, 0.8, 0.5, 1), 0.4)
        shader = glow.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (1, 0.68, 0.32, 1)
        shader.inputs["Emission Strength"].default_value = 14

        self.root = pivot("lamp", None, (-0.13, 0, 0))
        solid("base", [(0.15, 0), (0.158, 0.012), (0.15, 0.036), (0.06, 0.052), (0.03, 0.075)], self.paint, self.root)
        self.shoulder = pivot("joint 1", self.root, (0, 0, 0.085))
        knuckle("knuckle 1", brass, self.shoulder)
        solid("arm 1", [(0.017, 0), (0.017, ARM)], self.paint, self.shoulder)
        self.elbow = pivot("joint 2", self.shoulder, (0, 0, ARM))
        knuckle("knuckle 2", brass, self.elbow)
        solid("arm 2", [(0.017, 0), (0.017, ARM)], self.paint, self.elbow)
        self.neck = pivot("shade tilt", self.elbow, (0, 0, ARM))
        knuckle("knuckle 3", brass, self.neck)
        outer = [(0.035, 0.045), (0.05, 0.035), (0.07, 0.0), (0.145, -0.15)]
        solid("shade", outer, self.paint, self.neck, (True, False))
        solid("shade lining", [(r - 0.004, z - 0.003) for r, z in outer], inside, self.neck, (True, False))
        solid("shade rim", [(0.147, -0.147), (0.148, -0.154), (0.14, -0.154)], brass, self.neck, (False, False))
        self.brass = brass
        solid("bulb", [(0.012, -0.045), (0.05, -0.075), (0.055, -0.105), (0.038, -0.135), (0.01, -0.145)], glow, self.neck)

    def pose(self, shoulder: float, elbow: float, shade: float) -> None:
        """Bends the arm: the lean of each part from upright, in degrees, toward +X where positive."""
        self.shoulder.rotation_euler.y = math.radians(shoulder)
        self.elbow.rotation_euler.y = math.radians(elbow - shoulder)
        self.neck.rotation_euler.y = math.radians(shade - elbow)


def bend(t: float) -> tuple[float, float, float]:
    """The pose at a time of the film: a slow bow and rise every 3.2 s, under way at the first frame."""
    s = 0.5 - 0.5 * math.cos(2 * math.pi * (t + 0.75) / 3.2)
    mix = lambda a, b: a + (b - a) * s  # noqa: E731
    return mix(-10, -40), mix(46, 106), mix(-30, 2)


def save(folder: Path) -> None:
    """Writes the two files handed over."""
    folder.mkdir(parents=True, exist_ok=True)
    lamp = Lamp()
    lamp.pose(-25, 70, -20)
    lamp.paint.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = PAINT
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder.resolve() / "desk-lamp.blend"), compress=True)
    bpy.ops.export_scene.gltf(filepath=str(folder.resolve() / "desk-lamp.glb"), export_format="GLB")
    for file in sorted(folder.glob("desk-lamp.*")):
        print(file.name, file.stat().st_size)


class Set:
    """The lamp on a dark desk under the camera."""

    def __init__(self) -> None:
        self.lamp = Lamp()
        scene = self.scene = bpy.context.scene
        desk = material("desk", (0.09, 0.05, 0.03, 1), 0.42)
        data = bpy.data.meshes.new("desk")
        data.from_pydata([(-40, -40, -0.001), (40, -40, -0.001), (40, 40, -0.001), (-40, 40, -0.001)], [], [(0, 1, 2, 3)])
        data.materials.append(desk)
        scene.collection.objects.link(bpy.data.objects.new("desk", data))
        world = bpy.data.worlds.new("world")
        scene.world = world
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.028, 0.06, 1)
        self.area((-1.2, -1.4, 1.5), 1.0, 26, (1.0, 0.93, 0.85))
        self.area((0.9, 0.9, 1.1), 0.5, 22, (0.3, 0.45, 1.0))
        light = bpy.data.lights.new("lamp light", "SPOT")
        light.energy, light.color, light.spot_size, light.spot_blend = 38, (1.0, 0.66, 0.3), math.radians(95), 0.35
        light.shadow_soft_size = 0.035
        spot = bpy.data.objects.new("lamp light", light)
        scene.collection.objects.link(spot)
        spot.parent = self.lamp.neck
        spot.location = (0, 0, -0.15)

        camera = bpy.data.cameras.new("camera")
        camera.lens, camera.shift_y = 56, -0.15
        eye = bpy.data.objects.new("camera", camera)
        scene.collection.objects.link(eye)
        eye.location = (0.05, -2.6, 1.3)
        eye.rotation_euler = (Vector((0.02, 0, 0.36)) - eye.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = eye
        self.eye, self.near = eye, eye.location.copy()
        self.wires = self.cage()
        render = scene.render
        render.engine = "CYCLES"
        render.resolution_x, render.resolution_y = 540, 960
        render.use_border, render.use_crop_to_border = True, False
        render.border_min_x, render.border_max_x, render.border_min_y, render.border_max_y = 0, 1, 0.4, 1
        render.use_persistent_data = True
        scene.cycles.samples = 9
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"

    def area(self, at: tuple, size: float, energy: float, color: tuple) -> None:
        """A square light at `at`, aimed at the lamp."""
        light = bpy.data.lights.new("area", "AREA")
        light.size, light.energy, light.color = size, energy, color
        obj = bpy.data.objects.new("area", light)
        self.scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (Vector((0, 0, 0.35)) - obj.location).to_track_quat("-Z", "Y").to_euler()

    def cage(self) -> list:
        """A wire copy of each part of the lamp, shown while the file is opened up."""
        mat = material("wire", (1.0, 0.5, 0.15, 1), 0.5)
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (1.0, 0.5, 0.15, 1)
        shader.inputs["Emission Strength"].default_value = 0.6
        wires = []
        for part in [o for o in self.scene.collection.all_objects if o.type == "MESH" and o.name in ("base", "shade")]:
            copy = part.copy()
            copy.data = part.data.copy()
            copy.data.materials[0] = mat
            bpy.context.collection.objects.link(copy)
            mod = copy.modifiers.new("wire", "WIREFRAME")
            mod.thickness, mod.use_even_offset = 0.0014, False
            wires.append(copy)
        return wires

    def show(self, t: float) -> None:
        """Sets the scene to time `t`."""
        # While it turns the arm stands up out of its bow, and the camera steps back and tilts down, so that
        # the foot and the shade stay above the chat.
        away = ease((t - TURN + 0.4) / 1.0)
        pose = bend(t)
        upright = (-18.0, 62.0, -18.0)
        hold = away * (1 - ease((t - TURNED) / 0.3))
        pose = tuple(a + (b - a) * hold for a, b in zip(pose, upright))
        # Opened up as gray clay it bows once and comes back.
        dip = math.sin(math.pi * min(1.0, max(0.0, (t - CLAY - 0.1) / (PAINTED - CLAY - 0.2)))) ** 2
        low, after = (-42.0, 108.0, 6.0), away * ease((t - TURNED) / 0.3)
        calm = tuple(a + (b - a) * ease((t - TURNED) / 0.3) * (1 - ease((t - PAINTED) / 0.8)) for a, b in zip(pose, upright))
        self.lamp.pose(*(a + (b - a) * dip * after for a, b in zip(calm, low)))
        self.eye.location = self.near + (self.near - Vector((0.02, 0, 0.36))) * (0.17 * away)
        self.eye.data.shift_y = -0.15 - 0.07 * away
        clay = ease((t - CLAY) / 0.2) * (1 - ease((t - PAINTED) / 0.25))
        red = ease((t - RED) / 0.3)
        color = tuple(a + (b - a) * red for a, b in zip(CREAM, PAINT))
        color = tuple(a + (b - a) * clay for a, b in zip(color, (0.2, 0.21, 0.23, 1)))
        self.lamp.paint.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = color
        shader = self.lamp.brass.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = tuple(a + (b - a) * clay for a, b in zip((0.62, 0.4, 0.13, 1), (0.2, 0.21, 0.23, 1)))
        shader.inputs["Metallic"].default_value = 1 - clay
        for wire in self.wires:
            wire.hide_render = clay <= 0.02
            wire.modifiers["wire"].thickness = 0.0014 * clay
        # It turns about a line through its middle, not its base, so that the shade stays in the frame.
        turn = -YAW - 2 * math.pi * ease((t - TURN) / (TURNED - TURN))
        self.lamp.root.rotation_euler.z = turn
        self.lamp.root.location.x = -0.13 + MIDDLE * (math.cos(-YAW) - math.cos(turn))
        self.lamp.root.location.y = MIDDLE * (math.sin(-YAW) - math.sin(turn))


def main() -> None:
    """Saves the files, or renders the named frames, all of them when none is named."""
    mode, folder = sys.argv[1], Path(sys.argv[2])
    if mode == "files":
        save(folder)
        return
    folder.mkdir(parents=True, exist_ok=True)
    stage = Set()
    stage.scene.render.threads_mode, stage.scene.render.threads = "FIXED", 1
    for n in [int(f) for f in sys.argv[3:]] or range(round(END * FPS)):
        out = folder / f"f{n:04d}.png"
        if not out.exists():
            stage.show(n / FPS)
            stage.scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
