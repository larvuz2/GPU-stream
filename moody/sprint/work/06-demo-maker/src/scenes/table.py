# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V37's film, rendered by Blender (`bpy`, Cycles): a walnut side table that is changed as the chat asks.

    /opt/moody-tools/bin/python table.py <frames folder> [frame ...]

Frame numbers follow the ad at 30 fps. Its beats: the parts fly in from the first frame, the square
top turns round at `ROUND`, the light turns to evening at `EVENING`, and the table spins from `SPIN`.
Named frames render alone; with none, every frame up to `END` renders, and a frame equal to the one
before it is copied instead. Only the part of the frame above the chat panel is rendered, except for
`HERO`, the end card's still of the finished table, which is rendered whole.
"""

import math
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 30
ROUND, EVENING, SPIN, END = 6.9, 9.6, 12.2, 15.3
HERO = 9000
LEGS = 4
TOP_Z = 0.55


def ease(x: float) -> float:
    """Smooth step of `x` held to 0..1."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def settle(x: float) -> float:
    """A rise to 1 that overshoots a little."""
    x = min(1.0, max(0.0, x))
    return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2


def material(name: str, color: tuple[float, float, float], rough: float) -> bpy.types.Material:
    """A principled material of one color."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    return mat


def walnut() -> bpy.types.Material:
    """Wood grain: noise stretched along the object's X, between two browns."""
    mat = material("walnut", (0.1, 0.04, 0.015), 0.32)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (2, 34, 34)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1
    grain.inputs["Detail"].default_value = 6
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.38, (0.045, 0.014, 0.005, 1)
    stops[1].position, stops[1].color = 0.66, (0.23, 0.095, 0.033, 1)
    links.new(where.outputs["Object"], stretch.inputs["Vector"])
    links.new(stretch.outputs["Vector"], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def mesh(name: str, verts: list, faces: list, mat: bpy.types.Material, bevel: float = 0.0) -> bpy.types.Object:
    """An object of the given mesh, its edges rounded by `bevel`."""
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
    return obj


def loft(rings: list[list], cap: bool = True) -> tuple[list, list]:
    """Vertices and faces of the skin over rings of equal length."""
    n = len(rings[0])
    verts = [v for ring in rings for v in ring]
    faces = [
        (r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i)
        for r in range(len(rings) - 1)
        for i in range(n)
    ]
    if cap:
        faces += [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return verts, faces


def outline(power: float, half: float, z: float, n: int = 128) -> list:
    """A superellipse: a rounded square at a high `power`, a circle at 2."""
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        ring.append((math.copysign(abs(c) ** (2 / power), c) * half, math.copysign(abs(s) ** (2 / power), s) * half, z))
    return ring


def round_ring(radius: float, center: tuple[float, float], z: float, n: int = 40) -> list:
    """A circle about `center`."""
    return [(center[0] + radius * math.cos(2 * math.pi * i / n), center[1] + radius * math.sin(2 * math.pi * i / n), z) for i in range(n)]


class Table:
    """The scene and the pose it takes at a time of the ad."""

    def __init__(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = self.scene = bpy.context.scene
        wood = walnut()
        brass = material("brass", (0.6, 0.38, 0.12), 0.25)
        brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
        self.turn = bpy.data.objects.new("turn", None)
        scene.collection.objects.link(self.turn)

        self.top = mesh("top", *loft([outline(8, 0.27, 0), outline(8, 0.27, 0.04)]), wood, 0.008)
        self.legs = []
        for i in range(LEGS):
            a = math.pi / 4 + i * math.pi / 2
            high, low = (0.165 * math.cos(a), 0.165 * math.sin(a)), (0.235 * math.cos(a), 0.235 * math.sin(a))
            leg = mesh(f"leg{i}", *loft([round_ring(0.012, low, 0.045), round_ring(0.027, high, TOP_Z - 0.04)]), wood, 0.004)
            foot = mesh(f"foot{i}", *loft([round_ring(0.0135, low, 0.0), round_ring(0.0135, low, 0.046)]), brass, 0.002)
            foot.parent = leg
            self.legs.append(leg)
        clay = material("clay", (0.55, 0.5, 0.42), 0.45)
        profile = [(0.035, 0.0), (0.068, 0.04), (0.07, 0.075), (0.045, 0.125), (0.024, 0.15), (0.03, 0.172)]
        self.vase = mesh("vase", *loft([round_ring(r, (0, 0), z) for r, z in profile], cap=False), clay)
        for face in self.vase.data.polygons:
            face.use_smooth = True
        smooth = self.vase.modifiers.new("smooth", "SUBSURF")
        smooth.levels = smooth.render_levels = 2
        stem = material("stem", (0.09, 0.12, 0.045), 0.6)
        leaf = material("bloom", (0.75, 0.22, 0.05), 0.5)
        for i, (x, y, h) in enumerate([(0.07, 0.01, 0.34), (-0.05, 0.04, 0.3), (-0.01, -0.06, 0.27)]):
            path = [round_ring(0.0022, (x * f * f, y * f * f), 0.03 + h * f, 8) for f in (0, 0.25, 0.5, 0.75, 1)]
            mesh(f"stem{i}", *loft(path), stem).parent = self.vase
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.021, location=(x, y, 0.035 + h))
            bloom = bpy.context.object
            bloom.data.materials.append(leaf)
            bloom.parent = self.vase
        for obj in [self.top, self.vase, *self.legs]:
            obj.parent = self.turn

        backdrop = material("backdrop", (0.62, 0.6, 0.56), 0.9)
        profile_yz = [(-4.0, 0.0), (0.8, 0.0)]
        profile_yz += [(0.8 + 0.6 * math.sin(a), 0.6 - 0.6 * math.cos(a)) for a in (i / 16 * math.pi / 2 for i in range(1, 17))]
        profile_yz += [(1.4, 4.0)]
        verts = [(x, y, z - 0.001) for x in (-4.0, 4.0) for y, z in profile_yz]
        n = len(profile_yz)
        sweep = mesh("sweep", verts, [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)], backdrop)
        for face in sweep.data.polygons:
            face.use_smooth = True

        world = bpy.data.worlds.new("world")
        scene.world = world
        world.use_nodes = True
        self.sky = world.node_tree.nodes["Background"]
        self.key = self.area("key", (-1.3, -1.2, 1.9), 1.2)
        self.rim = self.area("rim", (1.4, 0.4, 0.9), 0.5)

        camera = bpy.data.cameras.new("camera")
        camera.lens, camera.shift_y = 58, -0.125
        eye = bpy.data.objects.new("camera", camera)
        scene.collection.objects.link(eye)
        eye.location = (0.9, -2.55, 1.35)
        eye.rotation_euler = (Vector((0, 0, 0.37)) - eye.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = eye

        render = scene.render
        render.engine = "CYCLES"
        render.resolution_x, render.resolution_y = 540, 960
        render.use_border, render.use_crop_to_border = True, False
        render.border_min_x, render.border_max_x, render.border_min_y, render.border_max_y = 0, 1, 0.42, 1
        render.use_persistent_data = True
        scene.cycles.samples = 14
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"

    def area(self, name: str, at: tuple[float, float, float], size: float) -> bpy.types.Object:
        """A square light at `at`, aimed at the table."""
        light = bpy.data.lights.new(name, "AREA")
        light.size = size
        obj = bpy.data.objects.new(name, light)
        self.scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (Vector((0, 0, 0.4)) - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    def pose(self, t: float) -> tuple:
        """Sets the scene to time `t`, and returns everything that moved, to tell equal frames."""
        fly = []
        for i, leg in enumerate(self.legs):
            k = settle((t - 0.15 - i * 0.28) / 0.75)
            a = math.pi / 4 + i * math.pi / 2
            leg.location = ((1 - k) * 0.7 * math.cos(a), (1 - k) * 0.7 * math.sin(a), (1 - k) * 0.5)
            leg.rotation_euler = ((1 - k) * 1.6 * math.sin(a), -(1 - k) * 1.6 * math.cos(a), 0)
            fly.append(k)
        drop = settle((t - 1.35) / 0.9)
        # Before the drop the top already hovers in frame, so the first picture has its subject.
        self.top.location = (0, 0, TOP_Z - 0.04 + (1 - drop) * (0.24 + 0.04 * math.sin(t * 3)))
        self.top.rotation_euler = (0, 0, (1 - drop) * (1.1 - t * 0.35))
        roundness = ease((t - ROUND) / 0.9)
        power = 8 - 6 * roundness ** 0.35 if roundness else 8
        half = 0.27 + 0.025 * roundness
        rings = outline(power, half, 0) + outline(power, half, 0.04)
        self.top.data.vertices.foreach_set("co", [c for v in rings for c in v])
        self.top.data.update()

        dusk = ease((t - EVENING) / 1.0)
        mix = lambda a, b: tuple(x + (y - x) * dusk for x, y in zip(a, b))  # noqa: E731
        self.sky.inputs["Color"].default_value = (*mix((0.9, 0.93, 1.0), (0.16, 0.17, 0.36)), 1)
        self.sky.inputs["Strength"].default_value = mix((0.55,), (0.35,))[0]
        self.key.data.color = mix((1.0, 0.96, 0.92), (1.0, 0.46, 0.16))
        self.key.data.energy = mix((36,), (48,))[0]
        self.key.location = mix((-1.3, -1.2, 1.9), (-1.6, -0.5, 0.85))
        self.key.data.size = mix((1.2,), (0.35,))[0]
        self.key.rotation_euler = (Vector((0, 0, 0.4)) - self.key.location).to_track_quat("-Z", "Y").to_euler()
        self.rim.data.color = mix((0.95, 0.97, 1.0), (0.35, 0.45, 1.0))
        self.rim.data.energy = mix((10,), (16,))[0]

        grow = settle((t - EVENING - 0.5) / 0.8)
        self.vase.scale = (grow,) * 3
        self.vase.location = (0, 0, TOP_Z)
        for obj in [self.vase, *self.vase.children]:
            obj.hide_render = grow <= 0.01
        self.turn.rotation_euler = (0, 0, 2 * math.pi * ease((t - SPIN) / (END - SPIN)))
        return tuple(round(v, 4) for v in (*fly, drop, (1 - drop) * t, roundness, dusk, grow, self.turn.rotation_euler.z))


def main() -> None:
    """Renders the named frames, or all of them."""
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    frames = [int(f) for f in sys.argv[2:]] or range(round(END * FPS))
    table = Table()
    before, last = None, None
    for n in frames:
        table.scene.render.use_border = n != HERO
        state = table.pose(END if n == HERO else n / FPS)
        out = folder / f"f{n:04d}.png"
        if state == before:
            shutil.copy(last, out)
        elif not out.exists():
            table.scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
        before, last = state, out


if __name__ == "__main__":
    main()
