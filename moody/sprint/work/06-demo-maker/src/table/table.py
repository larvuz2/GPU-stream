# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V57's film, rendered by Blender (`bpy`, Cycles): a table is cut from one sheet of plywood and slotted together.

    /opt/moody-tools/bin/python table.py <frames folder> [--size WxH] [--samples N] [frame ...]

Lengths are meters. The sheet is 940 x 1320 mm and `T` = 18 mm thick. It holds a 700 mm square top and two
leg panels, 560 mm wide and 420 mm high plus 18 mm tabs. The legs cross in a half lap: one is slotted from
the top down to 240 mm and the other from the bottom up to 240 mm. Two tabs on each leg pass through slots in
the top. Every slot is `T` wide, so the fit is exact as drawn; a real cut wants a little clearance. `check`
proves that the three parts lie inside the sheet without touching one another. Beside each frame, a JSON
file holds where the dimension marks fall on it, for `post.py` to draw.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import tessellate_polygon

FPS, END = 30, 17.0
T = 0.018
SHEET = (0.94, 1.32)
TOP_AT = Vector((0.0, 0.29, 0.0))
LEG_Y, LEG_X, HIGH, LAP = -0.365, 0.017, 0.42, 0.24
DRAW, CUT, CLEAR, LIFT = (-0.7, 1.0), (0.55, 5.5), (5.75, 6.6), (5.8, 6.9)
STAND_A, STAND_B, SLIDE, LOWER, MUG = (5.95, 6.8), (6.45, 7.7), (9.15, 9.95), (10.25, 11.55), (12.25, 12.75)


def ease(x: float) -> float:
    """Smooth step of `x` held to 0..1."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def along(t: float, beat: tuple[float, float]) -> float:
    """How far `t` is through `beat`, eased."""
    return ease((t - beat[0]) / (beat[1] - beat[0]))


def rounded_square(half: float, r: float) -> list[tuple[float, float]]:
    """The outline of a square with rounded corners, counterclockwise."""
    points = []
    for cx, cy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(7):
            a = math.radians(start + i * 15)
            points.append((cx * (half - r) + r * math.cos(a), cy * (half - r) + r * math.sin(a)))
    return points


def box(x: float, y: float, w: float, h: float) -> list[tuple[float, float]]:
    """A rectangle of `w` by `h` centered on `x`, `y`."""
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def leg(from_top: bool) -> list[tuple[float, float]]:
    """A leg panel as `(u, v)`: an arch below, two tabs above, and its half of the lap slot."""
    s, top = T / 2, HIGH + T
    points = [(-0.28, 0.0), (-0.17, 0.0), (-0.15, 0.045), (-0.12, 0.06)]
    if not from_top:
        points += [(-s, 0.06), (-s, LAP), (s, LAP), (s, 0.06)]
    points += [(0.12, 0.06), (0.15, 0.045), (0.17, 0.0), (0.28, 0.0), (0.28, HIGH)]
    points += [(0.22, HIGH), (0.22, top), (0.14, top), (0.14, HIGH)]
    if from_top:
        points += [(s, HIGH), (s, LAP), (-s, LAP), (-s, HIGH)]
    points += [(-0.14, HIGH), (-0.14, top), (-0.22, top), (-0.22, HIGH), (-0.28, HIGH)]
    return points


TOP = rounded_square(0.35, 0.06)
SLOTS = [box(-0.18, 0, 0.08, T), box(0.18, 0, 0.08, T), box(0, -0.18, T, 0.08), box(0, 0.18, T, 0.08)]
LEG_A, LEG_B = leg(True), leg(False)


def on_sheet_top(p: tuple[float, float]) -> tuple[float, float]:
    """A point of the top where it lies on the sheet."""
    return (p[0] + TOP_AT.x, p[1] + TOP_AT.y)


def on_sheet_a(p: tuple[float, float]) -> tuple[float, float]:
    """A point of the first leg where it lies on the sheet."""
    return (-LEG_X - p[1], LEG_Y + p[0])


def on_sheet_b(p: tuple[float, float]) -> tuple[float, float]:
    """A point of the second leg where it lies on the sheet."""
    return (LEG_X + p[1], LEG_Y - p[0])


OUTLINES = [[on_sheet_top(p) for p in TOP], [on_sheet_a(p) for p in LEG_A], [on_sheet_b(p) for p in LEG_B]]
PATHS = [[on_sheet_top(p) for p in slot] for slot in SLOTS] + OUTLINES


def check() -> None:
    """Raises unless every part is inside the sheet and the parts keep at least 10 mm apart."""
    boxes = []
    for outline in OUTLINES:
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        boxes.append((min(xs), max(xs), min(ys), max(ys)))
    for x0, x1, y0, y1 in boxes:
        assert -SHEET[0] / 2 < x0 and x1 < SHEET[0] / 2 and -SHEET[1] / 2 < y0 and y1 < SHEET[1] / 2
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            assert a[1] + 0.01 < b[0] or b[1] + 0.01 < a[0] or a[3] + 0.01 < b[2] or b[3] + 0.01 < a[2]


def material(name: str, color: tuple, rough: float = 0.5, glow: float = 0.0, metal: float = 0.0) -> bpy.types.Material:
    """A principled material of one color."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = glow
    return mat


def banded(name: str, scale: tuple, detail: float, dark: tuple, light: tuple, at: tuple) -> bpy.types.Material:
    """Noise stretched by `scale` in the object's own space and mapped from `dark` to `light`."""
    mat = material(name, light, 0.55)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = scale
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = detail
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = at[0], (*dark, 1)
    stops[1].position, stops[1].color = at[1], (*light, 1)
    links.new(where.outputs["Object"], stretch.inputs["Vector"])
    links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def prism(name: str, loops: list, mats: tuple) -> bpy.types.Object:
    """A plate `T` thick: the first loop is its outline and the others are holes. Faces take `mats[0]`, edges `mats[1]`."""
    flat = [p for loop in loops for p in loop]
    n = len(flat)
    verts = [(x, y, -T / 2) for x, y in flat] + [(x, y, T / 2) for x, y in flat]
    faces = []
    for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y in loop] for loop in loops]):
        faces.append([i + n for i in tri])
        faces.append([i for i in reversed(tri)])
    caps = len(faces)
    start = 0
    for loop in loops:
        for i in range(len(loop)):
            a, b = start + i, start + (i + 1) % len(loop)
            faces.append([a, b, b + n, a + n])
        start += len(loop)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for mat in mats:
        mesh.materials.append(mat)
    for k, poly in enumerate(mesh.polygons):
        poly.material_index = 0 if k < caps else 1
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def ribbon(obj: bpy.types.Object, paths: list, length: float, width: float, z: float) -> Vector | None:
    """Rebuilds `obj` as flat strips along the closed `paths`, up to `length` of them, and returns where they end."""
    verts, faces, left, end = [], [], length, None
    for path in paths:
        for i in range(len(path)):
            if left <= 0:
                break
            a, b = Vector((*path[i], z)), Vector((*path[(i + 1) % len(path)], z))
            span = (b - a).length
            if span == 0:
                continue
            if left < span:
                b = a.lerp(b, left / span)
            left -= span
            d = (b - a).normalized() * (width / 2)
            side = Vector((-d.y, d.x, 0))
            k = len(verts)
            verts += [a - d + side, b + d + side, b + d - side, a - d - side]
            faces.append([k, k + 1, k + 2, k + 3])
            end = b
    mats = list(obj.data.materials)
    obj.data.clear_geometry()
    obj.data.from_pydata(verts, [], faces)
    obj.data.materials.clear()
    for mat in mats:
        obj.data.materials.append(mat)
    return end


def total(paths: list) -> float:
    """The length of all the closed `paths`."""
    return sum(math.dist(path[i], path[(i + 1) % len(path)]) for path in paths for i in range(len(path)))


def strip(name: str, mat: bpy.types.Material) -> bpy.types.Object:
    """An empty mesh for `ribbon` to fill."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def cylinder(radius: float, low: float, high: float, mat, parent=None) -> bpy.types.Object:
    """An upright cylinder from `low` to `high`."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=high - low, location=(0, 0, (low + high) / 2))
    obj = bpy.context.object
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def lamp(kind: str, where: tuple, energy: float, color: tuple, size: float) -> None:
    """A light aimed at the table."""
    data = bpy.data.lights.new(kind, kind)
    data.energy, data.color = energy, color
    if kind == "AREA":
        data.size = size
    else:
        data.angle = size
    obj = bpy.data.objects.new(kind, data)
    obj.location = where
    obj.rotation_euler = (-Vector(where)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(obj)


# Time, target, azimuth and elevation in degrees, distance.
CAMERA = [
    (0.0, (-0.04, -0.2, 0.0), -97, 58, 1.55),
    (1.6, (0.0, 0.02, 0.0), -92, 66, 2.1),
    (5.5, (0.0, -0.05, 0.0), -87, 60, 2.2),
    (7.3, (0.0, 0.0, 0.34), -62, 24, 2.0),
    (8.1, (0.0, 0.0, 0.45), -52, 27, 1.0),
    (9.1, (0.0, 0.0, 0.445), -47, 29, 0.93),
    (10.2, (0.0, 0.0, 0.42), -62, 30, 2.05),
    (11.7, (0.0, 0.0, 0.3), -66, 27, 1.75),
    (14.2, (0.0, 0.0, 0.29), -30, 27, 1.68),
    (END, (0.0, 0.0, 0.33), 12, 30, 1.85),
]


def view(t: float) -> tuple[Vector, Vector]:
    """Where the camera stands and what it looks at."""
    for (t0, at0, az0, el0, d0), (t1, at1, az1, el1, d1) in zip(CAMERA, CAMERA[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0))
            break
    else:
        k = 1.0
    target = Vector(at0).lerp(Vector(at1), k)
    az, el = math.radians(az0 + (az1 - az0) * k), math.radians(el0 + (el1 - el0) * k)
    d = d0 + (d1 - d0) * k
    return target + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * d, target


def build() -> dict:
    """The scene, with what moves in it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    face = banded("birch", (5, 90, 5), 5, (0.42, 0.21, 0.075), (0.72, 0.47, 0.22), (0.35, 0.68))
    face_leg = banded("birch leg", (90, 5, 5), 5, (0.42, 0.21, 0.075), (0.72, 0.47, 0.22), (0.35, 0.68))
    ply = banded("ply edge", (2, 2, 560), 1, (0.1, 0.035, 0.01), (0.55, 0.31, 0.12), (0.44, 0.56))
    s = {}
    s["top"] = prism("top", [TOP, *SLOTS], (face, ply))
    s["a"] = prism("a", [LEG_A], (face_leg, ply))
    s["b"] = prism("b", [LEG_B], (face_leg, ply))
    sheet = box(0, 0, *SHEET)
    s["sheet"] = prism("sheet", [sheet], (face, ply))
    s["waste"] = prism("waste", [sheet, *OUTLINES], (face, ply))
    s["offcuts"] = [prism(f"off{i}", [[on_sheet_top(p) for p in slot]], (face, ply)) for i, slot in enumerate(SLOTS)]
    s["kerf"] = strip("kerf", material("kerf", (0.035, 0.012, 0.004), 0.9))
    s["pencil"] = strip("pencil", material("pencil", (0.015, 0.12, 0.75), 0.6, 0.35))
    orange = material("orange", (1.0, 0.17, 0.008), 0.32)
    steel = material("steel", (0.55, 0.57, 0.6), 0.25, metal=1.0)
    black = material("black", (0.015, 0.015, 0.018), 0.4)
    router = bpy.data.objects.new("router", None)
    bpy.context.collection.objects.link(router)
    cylinder(0.0045, 0.0, 0.05, steel, router)
    cylinder(0.016, 0.05, 0.078, steel, router)
    cylinder(0.044, 0.078, 0.092, black, router)
    cylinder(0.038, 0.092, 0.2, orange, router)
    cylinder(0.024, 0.2, 0.222, black, router)
    s["router"] = router
    s["spark"] = cylinder(0.012, 0.0, 0.002, material("spark", (1.0, 0.45, 0.08), 0.5, 9.0))
    mug = bpy.data.objects.new("mug", None)
    bpy.context.collection.objects.link(mug)
    blue = material("glaze", (0.02, 0.16, 0.42), 0.18)
    cylinder(0.042, 0.0, 0.095, blue, mug)
    cylinder(0.035, 0.0951, 0.096, material("coffee", (0.03, 0.009, 0.002), 0.1), mug)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.027, minor_radius=0.007, location=(0.05, 0, 0.05), rotation=(math.pi / 2, 0, 0))
    handle = bpy.context.object
    handle.data.materials.append(blue)
    handle.parent = mug
    s["mug"] = mug
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -T / 2 - 0.0005))
    bpy.context.object.data.materials.append(banded("floor", (2.2, 2.2, 2.2), 9, (0.022, 0.026, 0.033), (0.05, 0.056, 0.068), (0.35, 0.7)))
    lamp("SUN", (-1.4, -1.1, 2.2), 2.6, (1.0, 0.91, 0.8), 0.09)
    lamp("AREA", (1.6, 0.4, 1.3), 26, (0.6, 0.74, 1.0), 1.2)
    lamp("AREA", (-0.4, 1.8, 0.9), 22, (1.0, 0.72, 0.45), 0.8)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.11, 0.13, 0.17, 1)
    bpy.context.scene.world = world
    cam = bpy.data.cameras.new("cam")
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = math.radians(30)
    s["cam"] = bpy.data.objects.new("cam", cam)
    bpy.context.collection.objects.link(s["cam"])
    bpy.context.scene.camera = s["cam"]
    return s


def pose(obj: bpy.types.Object, start: tuple, end: tuple, k: float, hop: float) -> None:
    """Carries `obj` from one place and turn to another, rising by `hop` on the way."""
    (p0, r0), (p1, r1) = start, end
    where = Vector(p0).lerp(Vector(p1), k)
    where.z += hop * math.sin(math.pi * k)
    obj.location = where
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Euler(r0).to_quaternion().slerp(Euler(r1).to_quaternion(), k)


def show(obj: bpy.types.Object, on: bool) -> None:
    """Shows or hides `obj` and its children."""
    for o in (obj, *obj.children):
        o.hide_render = not on


def set_time(s: dict, t: float) -> None:
    """Everything where it is at `t` seconds."""
    z = T / 2
    cut_done = t >= CLEAR[0]
    show(s["sheet"], t < CLEAR[0])
    show(s["waste"], cut_done and t < CLEAR[1])
    for o in (s["top"], s["a"], s["b"]):
        show(o, cut_done)
    k = along(t, CLEAR)
    s["waste"].location = (-1.9 * k, 0, z - 0.012 * k)
    for i, off in enumerate(s["offcuts"]):
        show(off, cut_done and t < CLEAR[1])
        off.location = (-1.9 * k, 0, z - 0.012 * k)
    drawn = total(PATHS) * along(t, DRAW) if t < CUT[1] else 0.0
    ribbon(s["pencil"], PATHS, drawn, 0.0055, T + 0.0006)
    length = total(PATHS)
    run = min(1.0, max(0.0, (t - CUT[0]) / (CUT[1] - CUT[0])))
    end = ribbon(s["kerf"], PATHS, length * run if t < CLEAR[0] else 0, 0.009, T + 0.0012)
    start = Vector((*PATHS[0][0], T))
    at = end or start
    if t < CUT[0]:
        k = ease(t / CUT[0])
        at = start + Vector((-0.12, -0.3, 0.09)) * (1 - k)
    if t >= CUT[1]:
        away = along(t, (CUT[1], CUT[1] + 0.45))
        at = Vector((*PATHS[-1][0], T)) + Vector((0.5, -0.5, 0.7)) * away
    s["router"].location = (at.x, at.y, at.z - 0.01 if CUT[0] <= t < CUT[1] else at.z)
    show(s["router"], t < CUT[1] + 0.45)
    s["spark"].location = (at.x, at.y, T + 0.002)
    s["spark"].scale = (1 + 0.5 * math.sin(t * 47), 1 + 0.5 * math.cos(t * 39), 1)
    show(s["spark"], CUT[0] <= t < CUT[1])

    upright = math.radians(90)
    k = along(t, STAND_A)
    pose(s["a"], ((-LEG_X, LEG_Y, z), (0, 0, upright)), ((0, 0, 0), (upright, 0, 0)), k, 0.22)
    hover = 0.445
    k = along(t, STAND_B)
    pose(s["b"], ((LEG_X, LEG_Y, z), (0, 0, -upright)), ((0, 0, hover), (upright, 0, upright)), k, 0.0)
    s["b"].location.z = z + (hover - z) * math.sqrt(k) + 0.5 * math.sin(math.pi * k)
    if t > STAND_B[1]:
        drift = 0.012 * math.sin((t - STAND_B[1]) * 2.6) * (1 - along(t, SLIDE))
        s["b"].location = (0, 0, hover * (1 - along(t, SLIDE)) + drift)
    seat = HIGH + T / 2
    high = (0.0, 0.12, 0.92)
    aside = (0.0, 0.85, 0.6)
    rest = ((*TOP_AT.xy, z), (0, 0, 0))
    if t < LOWER[0]:
        pose(s["top"], rest, (aside, (0, 0, 0)), along(t, LIFT), 0.25)
    else:
        k = along(t, (LOWER[0], LOWER[0] + 0.65))
        pose(s["top"], (aside, (0, 0, 0)), (high, (0, 0, 0)), k, 0.15)
        drop = along(t, (LOWER[0] + 0.65, LOWER[1]))
        if drop > 0:
            s["top"].location = Vector(high).lerp(Vector((0, 0, seat)), drop)
    k = along(t, MUG)
    s["mug"].location = (-0.17, -0.14, HIGH + T + 0.95 * (1 - k) ** 2)
    s["mug"].rotation_euler = (0, 0, math.radians(-30))
    show(s["mug"], t >= MUG[0])

    where, target = view(t)
    s["cam"].location = where
    s["cam"].rotation_euler = (target - where).to_track_quat("-Z", "Y").to_euler()


def marks(s: dict, scene, t: float) -> list:
    """The dimension marks showing at `t`, their ends as fractions of the frame from its top left."""
    bpy.context.view_layer.update()

    def spot(obj, local) -> list:
        p = world_to_camera_view(scene, s["cam"], obj.matrix_world @ Vector(local))
        return [p.x, 1 - p.y]

    found = []
    if 8.0 <= t < 9.15:
        found.append({"a": spot(s["a"], (-T / 2, HIGH, T / 2)), "b": spot(s["a"], (T / 2, HIGH, T / 2)), "text": "slot 18 mm", "side": 1})
        found.append({"a": spot(s["b"], (-T / 2, 0.06, -T / 2)), "b": spot(s["b"], (-T / 2, 0.06, T / 2)), "text": "wood 18 mm", "side": -1})
    return found


def main() -> None:
    """Renders the frames asked for, or all of them."""
    args = sys.argv[1:]
    folder = Path(args.pop(0))
    folder.mkdir(parents=True, exist_ok=True)
    size, samples = (720, 1280), 5
    while args and args[0].startswith("--"):
        flag, value = args.pop(0), args.pop(0)
        if flag == "--size":
            size = tuple(int(v) for v in value.split("x"))
        else:
            samples = int(value)
    check()
    s = build()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.use_persistent_data = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 1
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    for frame in [int(a) for a in args] or range(round(END * FPS)):
        t = frame / FPS
        set_time(s, t)
        scene.render.filepath = str(folder / f"f{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        (folder / f"f{frame:04d}.json").write_text(json.dumps(marks(s, scene, t)))


if __name__ == "__main__":
    main()
