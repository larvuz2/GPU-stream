# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V119's room in Blender (Cycles): `python3 scene.py <folder> <jobs.json>`.

The thing is every point inside the dog seen along `y` and inside the bone seen along `x`, so a level sun lamp along
`+y` throws exactly the dog on the back wall and one along `-x` exactly the bone on the left wall. Each job names a
picture and says where the camera is, how strong and which way each sun is (`walk` 0 is the dog's lamp, 90 the
bone's), how far the thing is turned, and, for the cutting, how far each pile of waste has gone. `thing.json` records
how many pieces the thing is in and `room.blend` keeps the scene. `python3 scene.py <file>.obj` writes the uncut
block for `window.py` instead.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy  # isort: skip  (it brings bmesh and mathutils)
import bmesh
from mathutils import Vector

from outlines import bone, dog

BACK, LEFT = 1.25, -1.05


def material(name: str, color: tuple[float, float, float], rough: float = 0.6, metal: float = 0.0) -> bpy.types.Material:
    """A principled material."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    node = made.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    return made


def grained(name: str, dark: tuple[float, float, float], light: tuple[float, float, float], scale: float, stretch: tuple[float, float, float]) -> bpy.types.Material:
    """A material mottled by stretched noise: wood with a small stretch in one axis, plaster with none."""
    made = material(name, light, 0.55)
    tree = made.node_tree
    place = tree.nodes.new("ShaderNodeTexCoord")
    mapping = tree.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = stretch
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.38, (*dark, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.62, (*light, 1)
    tree.links.new(place.outputs["Object"], mapping.inputs["Vector"])
    tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
    return made


def link(name: str, mesh: bpy.types.Mesh, paint: bpy.types.Material | None = None) -> bpy.types.Object:
    """An object of `mesh` in the scene."""
    made = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(made)
    if paint:
        mesh.materials.append(paint)
    return made


def box(name: str, low: tuple[float, float, float], high: tuple[float, float, float], paint: bpy.types.Material) -> bpy.types.Object:
    """A box between two corners."""
    built = bmesh.new()
    bmesh.ops.create_cube(built, size=1)
    for v in built.verts:
        v.co = Vector([high[i] if v.co[i] > 0 else low[i] for i in range(3)])
    mesh = bpy.data.meshes.new(name)
    built.to_mesh(mesh)
    built.free()
    return link(name, mesh, paint)


def prism(name: str, shape, along: str) -> bpy.types.Object:
    """A polygon of `(across, up)` pushed straight through along `x` or `y`, its holes kept."""
    built = bmesh.new()

    def place(across: float, up: float) -> tuple[float, float, float]:
        return (across, -1.5, up) if along == "y" else (-1.5, across, up)

    edges = []
    for ring in (shape.exterior, *shape.interiors):
        verts = [built.verts.new(place(*c)) for c in list(ring.coords)[:-1]]
        edges += [built.edges.new((a, b)) for a, b in zip(verts, verts[1:] + verts[:1])]
    faces = [g for g in bmesh.ops.triangle_fill(built, edges=edges, use_beauty=True)["geom"] if isinstance(g, bmesh.types.BMFace)]
    moved = bmesh.ops.extrude_face_region(built, geom=faces)["geom"]
    bmesh.ops.translate(built, verts=[v for v in moved if isinstance(v, bmesh.types.BMVert)],
                        vec=(0, 3, 0) if along == "y" else (3, 0, 0))
    bmesh.ops.recalc_face_normals(built, faces=built.faces)
    mesh = bpy.data.meshes.new(name)
    built.to_mesh(mesh)
    built.free()
    return link(name, mesh)


def cut(name: str, base: bpy.types.Object, tool: bpy.types.Object, operation: str) -> bpy.types.Object:
    """A new object: `base` intersected with `tool`, or less it."""
    made = base.copy()
    made.data = base.data.copy()
    made.name = name
    bpy.context.scene.collection.objects.link(made)
    change = made.modifiers.new("cut", "BOOLEAN")
    change.object, change.operation, change.solver = tool, operation, "EXACT"
    bpy.context.view_layer.objects.active = made
    bpy.ops.object.modifier_apply(modifier="cut")
    return made


def parts(source: bpy.types.Object) -> list[bpy.types.Object]:
    """The separate solids of `source`, each its own object."""
    bpy.ops.object.select_all(action="DESELECT")
    source.select_set(True)
    bpy.context.view_layer.objects.active = source
    before = set(bpy.data.objects)
    bpy.ops.mesh.separate(type="LOOSE")
    return [source, *(set(bpy.data.objects) - before)]


def islands(source: bpy.types.Object) -> int:
    """How many separate solids a mesh is."""
    built = bmesh.new()
    built.from_mesh(source.data)
    bmesh.ops.remove_doubles(built, verts=built.verts, dist=1e-5)
    left, count = set(built.verts), 0
    while left:
        count += 1
        stack = [left.pop()]
        while stack:
            for edge in stack.pop().link_edges:
                for v in edge.verts:
                    if v in left:
                        left.remove(v)
                        stack.append(v)
    built.free()
    return count


def build(folder: Path) -> dict:
    """The room, the thing, and the pieces of its cutting."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    back = grained("back", (0.66, 0.50, 0.34), (0.72, 0.56, 0.38), 5, (1, 1, 1))
    left = grained("left", (0.62, 0.47, 0.33), (0.68, 0.53, 0.37), 5, (1, 1, 1))
    low = material("wainscot", (0.11, 0.17, 0.16), 0.5)
    rail = material("rail", (0.42, 0.22, 0.08), 0.35, 0.3)
    walnut = grained("walnut", (0.055, 0.022, 0.01), (0.15, 0.065, 0.028), 3, (1, 9, 9))
    wood = grained("wood", (0.60, 0.34, 0.14), (0.76, 0.48, 0.22), 2.2, (2, 2, 11))
    waste = grained("waste", (0.28, 0.18, 0.12), (0.45, 0.32, 0.22), 3.5, (3, 3, 14))
    box("back", (LEFT - 0.2, BACK, -1.6), (5, BACK + 0.2, 5), back)
    box("left", (LEFT - 0.2, -6, -1.6), (LEFT, BACK, 5), left)
    for height, deep, tall, paint in ((-1.6, 0.012, 1.15, low), (-0.45, 0.04, 0.06, rail), (1.62, 0.03, 0.04, rail)):
        box("trim", (LEFT, BACK - deep, height), (5, BACK, height + tall), paint)
        box("trim", (LEFT, -6, height), (LEFT + deep, BACK - deep, height + tall), paint)
    box("floor", (LEFT, -6, -1.7), (5, BACK, -1.55), walnut)
    for radius, depth, height in ((0.72, 0.07, -0.035), (0.09, 1.5, -0.8), (0.34, 0.08, -1.51)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=depth, location=(0, 0, height))
        top = bpy.context.object
        top.name = "table"
        top.data.materials.append(walnut)
        bevel = top.modifiers.new("bevel", "BEVEL")
        bevel.width, bevel.segments = 0.02, 3

    hound, treat = dog(), bone()
    through_dog, through_bone = prism("dog", hound, "y"), prism("bone", treat, "x")
    wide_dog, wide_bone = hound.bounds[2], treat.bounds[2]
    block = box("block", (-wide_dog - 0.01, -wide_bone - 0.01, 0), (wide_dog + 0.01, wide_bone + 0.01, 1), waste)
    core = cut("core", block, through_dog, "INTERSECT")
    core.data.materials.clear()
    core.data.materials.append(waste)
    thing = cut("thing", core, through_bone, "INTERSECT")
    thing.data.materials.clear()
    thing.data.materials.append(wood)
    for face in thing.data.polygons:
        face.material_index = 0
    first = parts(cut("first", block, through_dog, "DIFFERENCE"))
    second = parts(cut("second", core, through_bone, "DIFFERENCE"))
    for gone in (through_dog, through_bone, block):
        bpy.data.objects.remove(gone)

    edge = material("chalk", (0.01, 0.01, 0.01))
    glow = edge.node_tree.nodes["Principled BSDF"]
    glow.inputs["Emission Color"].default_value = (0.0, 0.62, 0.55, 1)
    glow.inputs["Emission Strength"].default_value = 1.3
    lines = []
    for shape, at in ((hound, lambda a, u: (a, -wide_bone - 0.02, u)), (treat, lambda a, u: (wide_dog + 0.02, a, u))):
        curve = bpy.data.curves.new("line", "CURVE")
        curve.dimensions, curve.bevel_depth = "3D", 0.012
        for ring in (shape.exterior, *shape.interiors):
            spline = curve.splines.new("POLY")
            coords = list(ring.coords)[:-1]
            spline.points.add(len(coords) - 1)
            for point, c in zip(spline.points, coords):
                point.co = (*at(*c), 1)
            spline.use_cyclic_u = True
        lines.append(link("line", curve, edge))

    lamps = []
    for name in ("dog_lamp", "bone_lamp"):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.color, lamp.angle = (1.0, 0.76, 0.46), math.radians(0.4)
        held = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(held)
        lamps.append(held)
    near = bpy.data.collections.new("near")
    scene.collection.children.link(near)
    for each in scene.collection.objects:
        if each.type == "MESH" and each.name.split(".")[0] in ("thing", "table", "first", "second", "core"):
            near.objects.link(each)
    fill = bpy.data.lights.new("fill", "AREA")
    fill.color, fill.energy, fill.size = (0.8, 0.82, 1.0), 26, 1.5
    above = bpy.data.objects.new("fill", fill)
    above.location = (1.3, -0.9, 2.3)
    above.rotation_euler = (-Vector((1.3, -0.9, 1.8))).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(above)
    above.light_linking.receiver_collection = near

    others = bpy.data.collections.new("not_the_thing")
    scene.collection.children.link(others)
    for each in scene.collection.objects:
        if each.type == "MESH" and each != thing:
            others.objects.link(each)

    world = bpy.data.worlds.new("dusk")
    scene.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (0.30, 0.22, 0.46, 1)
    sky.inputs["Strength"].default_value = 0.55

    camera = bpy.data.cameras.new("camera")
    camera.sensor_fit = "VERTICAL"
    eye = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.view_settings.view_transform = "Standard"
    (folder / "thing.json").write_text(json.dumps({"pieces": islands(thing), "waste": [len(first), len(second)]}))
    return {"others": others, "fill": fill, "thing": thing, "core": core, "first": first, "second": second, "lines": lines, "lamps": lamps, "eye": eye}


def slide(gone: float) -> tuple[float, float]:
    """How far a pile of waste has gone, and how far it has dropped, `gone` of the way.

    It slides straight along the direction its outline was pushed, which never passes through what stays, and drops
    only once it is past the table.
    """
    far = 1.9 * gone
    return far, 5.0 * max(0.0, far - 1.15) ** 2


def pose(made: dict, job: dict) -> None:
    """Set the scene as one job asks."""
    eye = made["eye"]
    turn_to, lift = math.radians(job["azimuth"]), math.radians(job["elevation"])
    target = Vector(job["target"])
    away = Vector((math.sin(turn_to) * math.cos(lift), -math.cos(turn_to) * math.cos(lift), math.sin(lift)))
    eye.location = target + away * 9
    eye.data.shift_y = 0
    if "rise" in job:
        # a lens shift from a high level camera: the wall keeps its shape and the thing drops below the frame
        away = Vector((math.sin(turn_to), -math.cos(turn_to), 0))
        eye.location = target + away * 9
        eye.location.z = job["rise"]
        eye.data.shift_y = (target.z - job["rise"]) / job["tall"]
    eye.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
    eye.data.angle_y = 2 * math.atan(job["tall"] / 2 / 9)
    for lamp, power, walk in zip(made["lamps"], (job["a"], job["b"]), (job["walk"], 90)):
        lamp.data.energy = power
        lamp.light_linking.receiver_collection = made["others"] if job.get("dim") else None
        lamp.hide_render = power <= 0
        lamp.rotation_euler = (math.pi / 2, 0, math.radians(walk))
    made["fill"].energy = 3 if job.get("dim") else 26
    scene = bpy.context.scene
    scene.render.resolution_percentage = job.get("size", 100)
    scene.cycles.samples = job.get("samples", 16)
    stage = job.get("stage", "thing")
    first, second = job.get("first", 0.0), job.get("second", 0.0)
    made["thing"].hide_render = False
    made["thing"].rotation_euler = (0, 0, math.radians(job["turn"]))
    made["core"].hide_render = True
    for piece in made["first"]:
        piece.hide_render = stage == "thing" or first >= 1
        far, drop = slide(first)
        piece.location = (0, far, -drop)
    for piece in made["second"]:
        piece.hide_render = stage == "thing" or second >= 1
        far, drop = slide(second)
        piece.location = (-far, 0, -drop)
    for line, shown in zip(made["lines"], job.get("lines", (False, False))):
        line.hide_render = not shown


def export(path: Path) -> None:
    """Write the uncut block and the two outlines as an OBJ, for the older Blender whose window `window.py` shows."""
    build(path.parent)
    wide_dog, wide_bone = dog().bounds[2], bone().bounds[2]
    box("block", (-wide_dog, -wide_bone, 0), (wide_dog, wide_bone, 1), material("block", (0.45, 0.32, 0.22)))
    bpy.ops.object.select_all(action="DESELECT")
    for each in bpy.context.scene.objects:
        stem = each.name.split(".")[0]
        each.hide_set(False)
        if stem in ("block", "line", "table"):
            each.select_set(True)
            bpy.context.view_layer.objects.active = each
    bpy.ops.object.convert(target="MESH")
    bpy.ops.wm.obj_export(filepath=str(path.resolve()), export_selected_objects=True, export_materials=False)


def main(folder: Path, jobs: list[dict]) -> None:
    """Build once and render every job whose picture is not there yet."""
    folder.mkdir(parents=True, exist_ok=True)
    made = build(folder)
    pose(made, jobs[0])
    bpy.ops.wm.save_as_mainfile(filepath=str(folder.resolve() / "room.blend"))
    for job in jobs:
        out = folder / f"{job['name']}.jpg"
        if out.exists():
            continue
        pose(made, job)
        bpy.context.scene.render.filepath = str(out.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if sys.argv[1].endswith(".obj"):
        export(Path(sys.argv[1]))
        sys.exit()
    main(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()))
