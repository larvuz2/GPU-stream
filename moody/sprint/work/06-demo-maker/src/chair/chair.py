# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V31's film, rendered by Blender (`bpy`, Cycles): a cube is modeled into a chair, then turned.

    /opt/moody-tools/bin/python chair.py <frames folder> [frame ...]

The chair is one mesh of the boundary faces of the filled cells of an uneven grid, so scaling, loop cuts,
and extrusions are changes of the grid's lines and of which cells are filled. Wires and orange faces show
what an edit mode would: every edge, and the faces being moved. Frame numbers follow the ad at 30 fps, and
the beats are the constants below. The chair stands right of the center, so that the step names at the left
stay clear of it. Only the part above the chat panel is rendered until `FULL`. The end card has frames of
its own, from `CARD` on, with the chair lifted above the logo.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS, END = 30, 16.4
FLAT, CUTS, LEGS, TAPER, BACK, RAIL = (0.45, 1.6), (2.0, 2.8), (3.2, 4.6), (4.9, 5.6), (6.0, 7.3), (7.6, 8.6)
TALL, WOOD, SPIN, FULL = (9.95, 10.8), (11.35, 11.95), (12.5, 15.4), 13.9
# The end card's frames are numbered from `CARD` and continue the ad's time from `CUT`.
CARD, CUT = 9000, 14.6
SEAT, THICK, LEG, POST = 0.23, 0.07, 0.062, 0.45
ORANGE = (1.0, 0.2, 0.004)


def ease(x: float) -> float:
    """Smooth step of `x` held to 0..1."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def along(t: float, beat: tuple[float, float]) -> float:
    """How far `t` is through `beat`, eased."""
    return ease((t - beat[0]) / (beat[1] - beat[0]))


def lerp(a: float, b: float, k: float) -> float:
    """From `a` to `b` by `k`."""
    return a + (b - a) * k


def plain(name: str, color: tuple, rough: float = 0.5, glow: float = 0.0) -> bpy.types.Material:
    """A principled material of one color, glowing by `glow`."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = glow
    return mat


def timber() -> tuple[bpy.types.Material, bpy.types.NodeSocket]:
    """Gray clay that turns to walnut below a height, and the socket that sets that height."""
    mat = plain("timber", (0.32, 0.33, 0.36), 0.42)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (30, 30, 2.5)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1
    grain.inputs["Detail"].default_value = 6
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.38, (0.075, 0.022, 0.007, 1)
    stops[1].position, stops[1].color = 0.66, (0.33, 0.14, 0.048, 1)
    split = nodes.new("ShaderNodeSeparateXYZ")
    below = nodes.new("ShaderNodeMath")
    below.operation = "LESS_THAN"
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.32, 0.33, 0.36, 1)
    # The grain runs up the legs and back, and front to back across the faces that look up or down.
    flatwise = nodes.new("ShaderNodeMapping")
    flatwise.inputs["Scale"].default_value = (30, 2.5, 30)
    facing = nodes.new("ShaderNodeSeparateXYZ")
    size = nodes.new("ShaderNodeMath")
    size.operation = "ABSOLUTE"
    pick = nodes.new("ShaderNodeMix")
    pick.data_type = "VECTOR"
    pick.clamp_factor = True
    links.new(where.outputs["Normal"], facing.inputs["Vector"])
    links.new(facing.outputs["Z"], size.inputs[0])
    links.new(size.outputs[0], pick.inputs["Factor"])
    links.new(where.outputs["Object"], stretch.inputs["Vector"])
    links.new(where.outputs["Object"], flatwise.inputs["Vector"])
    links.new(stretch.outputs["Vector"], pick.inputs[4])
    links.new(flatwise.outputs["Vector"], pick.inputs[5])
    links.new(pick.outputs[1], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    links.new(where.outputs["Object"], split.inputs["Vector"])
    links.new(split.outputs["Z"], below.inputs[0])
    links.new(below.outputs[0], mix.inputs["Factor"])
    links.new(ramp.outputs["Color"], mix.inputs[7])
    links.new(mix.outputs[2], nodes["Principled BSDF"].inputs["Base Color"])
    return mat, below.inputs[1]


def cells(xs: list, ys: list, zs: list, filled: set, lit: set) -> tuple[list, list, list]:
    """The skin of the filled cells: vertices, faces, and for each face whether it is lit.

    `lit` names faces as `(cell, axis, side)`, `side` 0 or 1.
    """
    index: dict = {}
    verts: list = []
    faces: list = []
    marks: list = []
    lines = (xs, ys, zs)
    for cell in sorted(filled):
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for side in (0, 1):
                beside = list(cell)
                beside[axis] += 1 if side else -1
                if tuple(beside) in filled:
                    continue
                quad = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    at = list(cell)
                    at[axis] += side
                    at[u] += du
                    at[v] += dv
                    key = tuple(at)
                    if key not in index:
                        index[key] = len(verts)
                        verts.append([lines[i][key[i]] for i in range(3)])
                    quad.append(index[key])
                faces.append(tuple(quad if side else quad[::-1]))
                marks.append((cell, axis, side) in lit)
    return verts, faces, marks


def box(low: tuple, high: tuple) -> tuple[list, list, list]:
    """An unlit box between two corners."""
    return cells([low[0], high[0]], [low[1], high[1]], [low[2], high[2]], {(0, 0, 0)}, set())


class Chair:
    """The scene and the pose it takes at a time of the ad."""

    def __init__(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = self.scene = bpy.context.scene
        self.wood, self.level = timber()
        self.lit = plain("lit", ORANGE, 0.5, 0.55)
        self.wire = plain("wire", ORANGE, 0.5, 1.6)
        self.turn = bpy.data.objects.new("turn", None)
        scene.collection.objects.link(self.turn)
        self.body = self.part("body", [self.wood, self.lit])
        self.wires = self.part("wires", [self.wire])
        self.cage = self.wires.modifiers.new("wire", "WIREFRAME")
        self.cage.use_even_offset = False
        self.cage.use_replace = True
        self.ghost = self.part("ghost", [self.wire])
        self.bevel = self.body.modifiers.new("bevel", "BEVEL")
        self.bevel.segments, self.bevel.limit_method = 3, "ANGLE"

        self.ground = plain("ground", (0.035, 0.037, 0.044), 0.9)
        profile = [(-6.0, 0.0), (1.2, 0.0)]
        profile += [(1.2 + 0.9 * math.sin(a), 0.9 - 0.9 * math.cos(a)) for a in (i / 16 * math.pi / 2 for i in range(1, 17))]
        profile += [(2.1, 6.0)]
        verts = [(x, y, z - 0.002) for x in (-6.0, 6.0) for y, z in profile]
        n = len(profile)
        sweep = self.part("sweep", [self.ground], parent=None)
        sweep.data.from_pydata(verts, [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)])
        for face in sweep.data.polygons:
            face.use_smooth = True
        self.grid = []
        for name, color, axis, at in [("g", (0.11, 0.115, 0.13), a, k * 0.25) for a in (0, 1) for k in range(-6, 7) if k] + [
            ("x", (0.45, 0.03, 0.04), 0, 0.0),
            ("y", (0.09, 0.3, 0.02), 1, 0.0),
        ]:
            mat = bpy.data.materials.get(f"line-{name}") or plain(f"line-{name}", color, 0.9, 0.4)
            half = [1.5, 0.0022]
            half = half if axis == 0 else half[::-1]
            mid = [0.0, at] if axis == 0 else [at, 0.0]
            line = self.part("line", [mat], parent=None)
            v, f, _ = box((mid[0] - half[0], mid[1] - half[1], -0.001), (mid[0] + half[0], mid[1] + half[1], 0.0))
            line.data.from_pydata(v, [], f)
            self.grid.append(line)

        world = bpy.data.worlds.new("world")
        scene.world = world
        world.use_nodes = True
        self.sky = world.node_tree.nodes["Background"]
        self.key = self.area("key", (-1.5, -1.3, 2.2), 1.0)
        self.rim = self.area("rim", (1.5, 0.9, 1.3), 0.5)

        camera = bpy.data.cameras.new("camera")
        camera.lens, camera.shift_x, camera.shift_y = 55, -0.055, -0.19
        self.eye = bpy.data.objects.new("camera", camera)
        scene.collection.objects.link(self.eye)
        scene.camera = self.eye

        render = scene.render
        render.engine = "CYCLES"
        render.resolution_x, render.resolution_y = 540, 960
        render.use_crop_to_border = False
        render.border_min_x, render.border_max_x, render.border_min_y, render.border_max_y = 0, 1, 0.4, 1
        render.use_persistent_data = True
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"

    def part(self, name: str, materials: list, parent: str | None = "turn") -> bpy.types.Object:
        """An empty mesh object, turning with the chair unless `parent` is None."""
        data = bpy.data.meshes.new(name)
        for mat in materials:
            data.materials.append(mat)
        obj = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(obj)
        if parent:
            obj.parent = self.turn
        return obj

    def area(self, name: str, at: tuple, size: float) -> bpy.types.Object:
        """A square light at `at`, aimed at the chair."""
        light = bpy.data.lights.new(name, "AREA")
        light.size = size
        obj = bpy.data.objects.new(name, light)
        self.scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (Vector((0, 0, 0.45)) - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    def fill(self, obj: bpy.types.Object, pieces: list) -> None:
        """Gives `obj` the joined mesh of the pieces."""
        verts: list = []
        faces: list = []
        marks: list = []
        for v, f, m in pieces:
            faces += [tuple(i + len(verts) for i in face) for face in f]
            verts += v
            marks += m
        obj.data.clear_geometry()
        obj.data.from_pydata(verts, [], faces)
        if len(obj.data.materials) > 1:
            for face, mark in zip(obj.data.polygons, marks):
                face.material_index = int(mark)
        obj.data.update()

    def shape(self, t: float) -> list:
        """The chair's pieces at time `t`: the grid body, and the two slats once they rise."""
        flat, cuts, legs, taper = (along(t, b) for b in (FLAT, CUTS, LEGS, TAPER))
        back, rail, tall = along(t, BACK), along(t, RAIL), along(t, TALL)
        half = lerp(0.19, SEAT, flat)
        bottom = lerp(0.1, POST, flat)
        top = lerp(0.48, POST + THICK, flat)
        inner = half - LEG
        if t < CUTS[0]:
            xs, ys, zs = [-half, half], [-half, half], [bottom, top]
            lit = {((0, 0, 0), a, s) for a in range(3) for s in (0, 1)} if t < FLAT[0] else {((0, 0, 0), 2, 1), ((0, 0, 0), 2, 0)}
            return [cells(xs, ys, zs, {(0, 0, 0)}, lit if flat < 1 else set())]
        # The loop cuts start together at the middle and slide out to their places.
        edge = lerp(0.012, inner, cuts)
        xs, ys = [-half, -edge, edge, half], [-half, -edge, edge, half]
        floor = bottom - max(0.001, bottom * legs)
        high = top + max(0.001, lerp(0.34, 0.49, tall) * back)
        deep = high - lerp(0.001, 0.13, rail)
        zs = [floor, bottom, top, max(top + 0.0005, deep), high]
        filled = {(i, j, 1) for i in range(3) for j in range(3)}
        lit: set = set()
        corners = [(i, j) for i in (0, 2) for j in (0, 2)]
        if t >= LEGS[0]:
            filled |= {(i, j, 0) for i, j in corners}
            if t < TAPER[1]:
                lit |= {((i, j, 0), 2, 0) for i, j in corners}
        elif t >= CUTS[1]:
            lit |= {((i, j, 1), 2, 0) for i, j in corners}
        if t >= BACK[0]:
            filled |= {(i, 2, k) for i in (0, 2) for k in (2, 3)}
            if t < BACK[1] or TALL[0] - 0.35 < t < TALL[1]:
                lit |= {((i, 2, 3), 2, 1) for i in (0, 2)}
        elif t >= TAPER[1]:
            lit |= {((i, 2, 1), 2, 1) for i in (0, 2)}
        if t >= RAIL[0]:
            filled.add((1, 2, 3))
            if t < RAIL[1]:
                lit |= {((1, 2, 3), 1, 0), ((1, 2, 3), 2, 0)}
        verts, faces, marks = cells(xs, ys, zs, filled, lit)
        for v in verts:
            if v[2] == floor:
                for a in (0, 1):
                    middle = math.copysign((half + inner) / 2, v[a])
                    v[a] = middle + (v[a] - middle) * (1 - 0.42 * taper)
        pieces = [(verts, faces, marks)]
        if t >= RAIL[0]:
            up = top + max(0.001, (deep - top) * along(t, (RAIL[0] + 0.25, RAIL[1])))
            for x in (-0.058, 0.058):
                v, f, _ = box((x - 0.028, half - LEG + 0.014, top), (x + 0.028, half - 0.014, up))
                pieces.append((v, f, [False] * len(f)))
        return pieces

    def pose(self, t: float, card: bool = False) -> None:
        """Sets the scene to time `t`, framed for the end card when `card` is set."""
        pieces = self.shape(t)
        self.fill(self.body, pieces)
        self.fill(self.wires, pieces)
        wood = along(t, WOOD)
        self.wires.hide_render = t >= WOOD[0] + 0.35
        self.cage.thickness = 0.0075 * (1 - ease((t - WOOD[0]) / 0.35)) + 0.0001
        self.level.default_value = lerp(-0.1, 1.2, wood)
        self.bevel.width = lerp(0.0005, 0.011, wood)

        # The old height of the back, as a dashed line, while the new one rises past it.
        old = POST + THICK + 0.34
        y = SEAT - LEG / 2
        dashes = [box((x, y - 0.006, old - 0.006), (x + 0.032, y + 0.006, old + 0.006)) for x in [-0.37 + 0.05 * i for i in range(15)]]
        self.fill(self.ghost, dashes)
        self.ghost.hide_render = not TALL[0] + 0.1 < t < WOOD[0]

        warm = along(t, (WOOD[0], WOOD[0] + 0.9))
        mix = lambda a, b: tuple(lerp(x, y, warm) for x, y in zip(a, b))  # noqa: E731
        self.ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mix((0.035, 0.037, 0.044), (0.66, 0.5, 0.34)), 1)
        for line in self.grid:
            line.hide_render = warm > 0.3
        self.sky.inputs["Color"].default_value = (*mix((0.25, 0.27, 0.32), (0.9, 0.82, 0.74)), 1)
        self.sky.inputs["Strength"].default_value = lerp(0.55, 0.5, warm)
        self.key.data.color = mix((0.97, 0.98, 1.0), (1.0, 0.86, 0.68))
        self.key.data.energy = lerp(46, 58, warm)
        self.rim.data.color = mix((0.7, 0.8, 1.0), (1.0, 0.72, 0.45))
        self.rim.data.energy = lerp(20, 26, warm)

        self.turn.rotation_euler = (0, 0, 2 * math.pi * along(t, SPIN) + 0.5 * (1 - ease(t / 1.8)))
        # The camera starts close on the cube and pulls back as the chair grows.
        out = ease((t - 0.8) / 3.6)
        angle = math.radians(lerp(-40, -30, ease(t / 11)))
        reach = lerp(2.15, 3.35, out) + 0.2 * along(t, TALL)
        aim = Vector((0, 0, lerp(0.29, 0.5, out) + 0.04 * along(t, TALL)))
        self.eye.data.shift_x, self.eye.data.shift_y = (0.0, -0.275) if card else (-0.055, -0.19)
        reach *= 1.1 if card else 1.0
        self.eye.location = aim + Vector((math.sin(angle) * reach, -math.cos(angle) * reach, reach * 0.34))
        self.eye.rotation_euler = (aim - self.eye.location).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    """Renders the named frames, or all of them, leaving those already there."""
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    frames = [int(f) for f in sys.argv[2:]] or range(round(END * FPS))
    chair = Chair()
    # One thread a process, so that several run side by side.
    chair.scene.render.threads_mode, chair.scene.render.threads = "FIXED", 1
    for n in frames:
        out = folder / f"f{n:04d}.png"
        if out.exists():
            continue
        card = n >= CARD
        t = CUT + (n - CARD) / FPS if card else n / FPS
        chair.pose(t, card)
        chair.scene.render.use_border = not card and t < FULL
        chair.scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
