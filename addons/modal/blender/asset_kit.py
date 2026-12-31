# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The verbs any object is built of, for a script of `selkies-modal-blender-tool run`.

    import asset_kit as k
    k.box("Seat", (1.8, 0.8, 0.2), at=(0, 0, 0.3), mat="fabric", round=0.04)
    k.finish("sofa")

**Parts.** Each verb makes one named object, its sizes in meters, its origin at
its own middle, a scale of one, a material named in words (`material_kit`), and
keeps the modifiers that shape it live, so a person edits a bevel, a wall, or a
profile rather than a frozen mesh. Parts hang from one empty, the model's
origin, in one collection with a collection per `group`. Copies (`along`,
`around`, `scatter`, `screws`, `stitches`) share one mesh. Front is -Y, up +Z,
and `.../right` in a picture from the front is +X.

**Finish.** `finish` is one call that makes the model a thing to hand over: it
stands the model on the floor about the origin (at a real `height`, `length`,
or `width` where one is given), says which parts float and which have no
material, turns inside-out parts the right way, saves `<name>.blend` with a
camera that frames it and the studio light of `light_kit` in it, and writes
`<name>.glb` of the model alone. The picture is `run`'s `--glimpse`. Calling it
again after a change overwrites both, so each step of a build can be shown.

Nothing here uses a `bpy.ops` operator but the two that save and export, which
`run` keeps inside the project folder.
"""

from __future__ import annotations

import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import convert_kit
import figure_parts
import framing
import light_kit
import material_kit

AXES = {"x": 0, "y": 1, "z": 2}
# The turn that lays a shape made about +Z along another axis
TOWARD = {
    "x": (0.0, math.pi / 2, 0.0), "y": (-math.pi / 2, 0.0, 0.0), "z": (0.0, 0.0, 0.0),
    "-x": (0.0, -math.pi / 2, 0.0), "-y": (math.pi / 2, 0.0, 0.0), "-z": (math.pi, 0.0, 0.0),
}
# A material for a part that names none
DEFAULT_MATERIAL = "plastic"
# How near two parts are to count as touching, at least in meters and as a share of the model's size
TOUCH, TOUCH_SHARE = 0.003, 0.004
# The camera of a finished model: its lens, where it looks from (degrees round from the front, and up), and the air round the subject
LENS, AROUND, UP, AIR = 70.0, -32.0, 17.0, 1.1
STUDIO = "Studio"

_state: dict = {"group": "", "finished": None}


def root() -> bpy.types.Object:
    """The empty every part hangs from, made where the scene has none."""
    found = next((thing for thing in bpy.context.scene.objects if thing.get("asset_root")), None)
    if found is None:
        found = bpy.data.objects.new("Model", None)
        found["asset_root"] = True
        found.empty_display_size = 0.2
        collection().objects.link(found)
    return found


def collection(group: str = "") -> bpy.types.Collection:
    """The model's collection, or the one of a group inside it."""
    scene = bpy.context.scene
    model = next((c for c in scene.collection.children if c.get("asset_model")), None)
    if model is None:
        model = bpy.data.collections.new("Model")
        model["asset_model"] = True
        scene.collection.children.link(model)
    if not group:
        return model
    found = next((c for c in model.children if c.name == group), None)
    if found is None:
        found = bpy.data.collections.new(group)
        model.children.link(found)
    return found


def group(name: str = "") -> None:
    """Put the parts made from here on in a collection of this name (`"Wheels"`), or back in the model's own."""
    _state["group"] = name


def free_name(name: str) -> str:
    """`name`, numbered from 2 where it is taken."""
    number, free = 2, name
    while free in bpy.data.objects:
        free, number = f"{name} {number}", number + 1
    return free


def joints(kind: str = "humanoid", chains: dict | None = None, **named) -> None:
    """Say where a figure's joints are, in the meters its parts are made in, so that `selkies-modal-pose-tool` guesses none.

    A `humanoid` takes `neck`, `head`, `shoulder`, `elbow`, `wrist`, `hip`, `knee`, `ankle`, and `toe` (also
    `hips`, `chest`, `top`, `hand`); a `quadruped` `neck`, `head`, `nose`, `shoulder`, `elbow`, `wrist`, `paw`,
    `hip`, `knee`, `ankle`, and `toe`. One side is enough: it is mirrored across the middle. `chains` are
    other runs of joints by name (`{"tail": [root, middle, tip], "wing": [root, tip]}`), a part named for one
    following it. What is left out is filled from what is said. They move and scale with the model.
    """
    root()["asset_joints"] = figure_parts.checked(kind, named, chains)


def part(name: str, data: bpy.types.ID, at=(0, 0, 0), rot=(0, 0, 0), mat: str | None = None, axis: str = "x") -> bpy.types.Object:
    """A new part holding `data`: named, placed, turned by `rot` degrees, hung from the root, and given its material."""
    thing = bpy.data.objects.new(free_name(name), data)
    if data is not None:
        data.name = thing.name
    collection(_state["group"]).objects.link(thing)
    thing.parent = root()
    thing.location = at
    thing.rotation_euler = [math.radians(angle) for angle in rot]
    if mat:
        paint(thing, mat, axis)
    bpy.context.view_layer.update()
    return thing


def paint(thing: bpy.types.Object, mat: str, axis: str = "x") -> bpy.types.Object:
    """Give a part a material by name, in place of what it has."""
    if thing.data is not None and hasattr(thing.data, "materials"):
        material = material_kit.named(mat, axis)
        if thing.data.materials:
            thing.data.materials[0] = material
        else:
            thing.data.materials.append(material)
    return thing


def heading(value, what: str) -> Vector:
    """A direction said as an axis (`"z"`, `"-y"`) or as three numbers, as a vector.

    Raises:
        ValueError: for anything else, saying what `what` takes.
    """
    if isinstance(value, str) and value in TOWARD:
        sign = -1.0 if value.startswith("-") else 1.0
        return Vector([sign if axis == value[-1] else 0.0 for axis in "xyz"])
    if not isinstance(value, str) and len(value) == 3 and Vector(value).length > 0:
        return Vector(value)
    raise ValueError(f"{what} is a direction: (x, y, z), or one of {', '.join(TOWARD)}, not {value!r}.")


def longest(size) -> str:
    """The axis a box of this size is longest along."""
    return "xyz"[max(range(3), key=lambda at: size[at])]


def meshed(name: str, work: bmesh.types.BMesh, smooth: bool = True) -> bpy.types.Mesh:
    """A BMesh as a mesh, its faces turned outward, and freed."""
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    mesh = bpy.data.meshes.new(name)
    work.to_mesh(mesh)
    work.free()
    if smooth:
        mesh.shade_smooth()
    return mesh


def beveled(thing: bpy.types.Object, width: float, segments: int = 3, angle: float = 35.0) -> None:
    """A live bevel on a part's hard edges, its normals keeping the flat faces flat."""
    if width <= 0:
        return
    bevel = thing.modifiers.new("Bevel", "BEVEL")
    bevel.width, bevel.segments, bevel.limit_method, bevel.angle_limit = width, segments, "ANGLE", math.radians(angle)
    bevel.harden_normals = True


def subdivided(thing: bpy.types.Object, levels: int) -> None:
    """A live smoothing of a part's surface."""
    if levels:
        smooth = thing.modifiers.new("Smooth", "SUBSURF")
        smooth.levels = smooth.render_levels = levels


# The verbs


def box(name: str, size, at=(0, 0, 0), mat: str = DEFAULT_MATERIAL, round: float = 0.01, rot=(0, 0, 0), taper: float = 1.0) -> bpy.types.Object:
    """A box of `size` (x, y, z) with rounded edges: a slab, a panel, a leg, a brick. `taper` narrows its top."""
    work = bmesh.new()
    bmesh.ops.create_cube(work, size=1.0)
    for vertex in work.verts:
        narrow = taper if vertex.co.z > 0 else 1.0
        vertex.co = Vector((vertex.co.x * size[0] * narrow, vertex.co.y * size[1] * narrow, vertex.co.z * size[2]))
    thing = part(name, meshed(name, work), at, rot, mat, longest(size))
    beveled(thing, min(round, min(size) * 0.45), 4)
    return thing


def lathe(name: str, profile, at=(0, 0, 0), mat: str = DEFAULT_MATERIAL, axis: str = "z", wall: float = 0.0, smooth: int = 0,
          round: float = 0.002, segments: int = 48) -> bpy.types.Object:
    """A profile of (radius, height) points turned about `axis`: a cup, a vase, a wheel, a dial, a post.

    `axis` is the way height grows: `z` up, `-y` out to the front (an eye, a dial, a headlight), `x` to the right. Start and end at radius 0 to close it; `wall` gives an open one a thickness, inward; `smooth` (1 or 2) rounds
    the whole profile, and `round` only its corners.
    """
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(radius, 0.0, height) for radius, height in profile], [(at_, at_ + 1) for at_ in range(len(profile) - 1)], [])
    if axis not in TOWARD:
        raise ValueError(f"lathe's axis is one of {', '.join(TOWARD)}, not {axis!r}")
    thing = part(name, mesh, at, mat=mat, axis=axis[-1])
    thing.rotation_euler = TOWARD[axis]
    screw = thing.modifiers.new("Lathe", "SCREW")
    screw.axis, screw.steps, screw.render_steps = "Z", segments, segments
    screw.use_merge_vertices, screw.merge_threshold, screw.use_normal_calculate = True, 0.0001, True
    screw.use_smooth_shade = True
    # A profile drawn upward turns its faces inward
    screw.use_normal_flip = profile[-1][1] >= profile[0][1]
    if wall:
        shell_of = thing.modifiers.new("Wall", "SOLIDIFY")
        shell_of.thickness, shell_of.offset, shell_of.use_even_offset = wall, -1.0, True
    if smooth:
        subdivided(thing, smooth)
    else:
        beveled(thing, round, 2)
    bpy.context.view_layer.update()
    return thing


def curve(name: str, points, radius, smooth: bool, closed: bool) -> bpy.types.Curve:
    """A round curve through `points`, of one radius or one per point."""
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(points)
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution, data.use_fill_caps = "3D", max(radii), 4, True
    data.resolution_u = 16
    spline = data.splines.new("BEZIER" if smooth else "POLY")
    spots = spline.bezier_points if smooth else spline.points
    spots.add(len(points) - 1)
    for spot, place, own in zip(spots, points, radii):
        if smooth:
            spot.co, spot.handle_left_type, spot.handle_right_type = place, "AUTO", "AUTO"
        else:
            spot.co = (*place, 1.0)
        spot.radius = own / max(radii)
    spline.use_cyclic_u = closed
    return data


def tube(name: str, points, radius=0.01, mat: str = DEFAULT_MATERIAL, smooth: bool = True, closed: bool = False) -> bpy.types.Object:
    """A round section swept through `points`: a pipe, a cable, a handle, a rail, a branch, a lace, a seam.

    `radius` is one number or one per point (a branch that thins); `smooth` curves through the points.
    """
    middle = sum((Vector(point) for point in points), Vector()) / len(points)
    local = [Vector(point) - middle for point in points]
    return part(name, curve(name, local, radius, smooth, closed), middle, mat=mat, axis="z")


def section(shape, around: int, axis: str) -> list[Vector]:
    """One ring of a loft: (position, width, low, high[, power[, shift]]) as points round the axis.

    The ring is `width` across and reaches from `low` to `high`; `power` squares it (2 an ellipse, 6 nearly a
    rectangle), and `shift` moves it sideways. Along x the width is y and low to high is z; along y the width is
    x and low to high is z; along z the width is x and low to high is y.
    """
    if not 4 <= len(shape) <= 6 or shape[1] <= 0 or shape[3] <= shape[2]:
        raise ValueError(f"A loft section is (position, width, low, high[, power[, shift]]): the whole width, then where its bottom and top are, not {tuple(shape)}.")
    position, width, low, high = shape[:4]
    power = shape[4] if len(shape) > 4 else 2.4
    shift = shape[5] if len(shape) > 5 else 0.0
    ring = []
    for step in range(around):
        angle = 2 * math.pi * step / around
        across, up = math.cos(angle), math.sin(angle)
        a = shift + width / 2 * math.copysign(abs(across) ** (2 / power), across)
        b = (low + high) / 2 + (high - low) / 2 * math.copysign(abs(up) ** (2 / power), up)
        ring.append(Vector({"x": (position, a, b), "y": (a, position, b), "z": (a, b, position)}[axis]))
    return ring


def loft(name: str, sections, mat: str = DEFAULT_MATERIAL, axis: str = "x", at=(0, 0, 0), around: int = 24, smooth: int = 2,
         crease: float = 0.45, open_end: bool = False) -> bpy.types.Object:
    """A skin over cross sections along `axis` (`section`): a car body, a shoe, a bottle, a hull, a torso, a blade.

    Put a section wherever the outline turns. `crease` (0 to 1) keeps the two ends flat rather than pointed;
    `open_end` leaves the last one open (a mouth, a collar).
    """
    if axis not in ("x", "y", "z") or len(sections) < 2:
        raise ValueError(f"loft takes two sections or more along axis x, y, or z, not {len(sections)} along {axis!r}.")
    rings = [section(shape, around, axis) for shape in sections]
    middle = sum((point for ring in rings for point in ring), Vector()) / (len(rings) * around)
    work = bmesh.new()
    made = [[work.verts.new(point - middle) for point in ring] for ring in rings]
    for one, other in zip(made, made[1:]):
        for step in range(around):
            next_ = (step + 1) % around
            work.faces.new((one[step], one[next_], other[next_], other[step]))
    ends = [made[0]] if open_end else [made[0], made[-1]]
    for ring in ends:
        work.faces.new(ring)
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    creases = work.edges.layers.float.new("crease_edge")
    for ring in ends:
        for step in range(around):
            work.edges.get((ring[step], ring[(step + 1) % around]))[creases] = crease
    thing = part(name, meshed(name, work), middle + Vector(at), mat=mat, axis=axis)
    subdivided(thing, smooth)
    bpy.context.view_layer.update()
    return thing


def rect(width: float, height: float, corner: float = 0.0, steps: int = 5) -> list[tuple[float, float]]:
    """A rectangle's outline about the middle, its corners rounded, for `shell`."""
    corner = min(corner, width / 2, height / 2)
    if corner <= 0:
        return [(-width / 2, -height / 2), (width / 2, -height / 2), (width / 2, height / 2), (-width / 2, height / 2)]
    points = []
    for quarter, (x, y) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for step in range(steps + 1):
            angle = math.radians(90 * (quarter - 1) + 90 * step / steps)
            points.append((x * (width / 2 - corner) + corner * math.cos(angle), y * (height / 2 - corner) + corner * math.sin(angle)))
    return points


def shell(name: str, outline, thickness: float, at=(0, 0, 0), mat: str = DEFAULT_MATERIAL, plane: str = "xz",
          round: float = 0.003, rot=(0, 0, 0), smooth: int = 0) -> bpy.types.Object:
    """A flat outline with a thickness: a gable, a blade, a fin, a sign, a bracket, a wing, a petal, a strap.

    `outline` is points in order, in the `plane` it stands in (`xz` facing front, `xy` lying flat, `yz` facing the
    side), about `at`; the thickness is on both sides of it.
    """
    planes = {"xz": lambda a, b: (a, 0.0, b), "xy": lambda a, b: (a, b, 0.0), "yz": lambda a, b: (0.0, a, b)}
    if plane not in planes or len(outline) < 3 or any(len(point) != 2 for point in outline):
        raise ValueError(f"shell takes three or more (a, b) points about `at` in plane xz, xy, or yz, not {len(outline)} in {plane!r}.")
    lay = planes[plane]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([lay(a, b) for a, b in outline], [], [list(range(len(outline)))])
    thing = part(name, mesh, at, rot, mat, plane[0])
    wall = thing.modifiers.new("Thickness", "SOLIDIFY")
    wall.thickness, wall.offset, wall.use_even_offset = thickness, 0.0, True
    beveled(thing, min(round, thickness * 0.45), 2)
    subdivided(thing, smooth)
    return thing


def membrane(name: str, points, thickness: float = 0.004, mat: str = "leather") -> bpy.types.Object:
    """A thin skin stretched over points in space, in order round its edge: a wing, a sail, a web, a petal, a fin, a flag."""
    middle = sum((Vector(point) for point in points), Vector()) / len(points)
    mesh = bpy.data.meshes.new(name)
    count = len(points)
    mesh.from_pydata([Vector(point) - middle for point in points] + [Vector()], [],
                     [(number, (number + 1) % count, count) for number in range(count)])
    mesh.shade_smooth()
    thing = part(name, mesh, middle, mat=mat)
    wall = thing.modifiers.new("Thickness", "SOLIDIFY")
    wall.thickness, wall.offset = thickness, 0.0
    return thing


def cushion(name: str, size, at=(0, 0, 0), mat: str = "fabric", puff: float = 0.18, rot=(0, 0, 0), piping: float = 0.006) -> bpy.types.Object:
    """A soft pad of `size`: a seat, a pillow, a mattress, a pouf.

    `puff` swells its two broad faces (those across its thinnest side), and `piping` sews their edges.
    """
    thin = min(range(3), key=lambda at_: size[at_])
    broad = [at_ for at_ in range(3) if at_ != thin]
    work = bmesh.new()
    bmesh.ops.create_cube(work, size=2.0)
    bmesh.ops.subdivide_edges(work, edges=work.edges[:], cuts=8, use_grid_fill=True)
    half = Vector(size) / 2
    soft = min(half) * 0.55
    for vertex in work.verts:
        unit = vertex.co.copy()
        place = Vector(unit[at_] * half[at_] for at_ in range(3))
        core = Vector(max(-half[at_] + soft, min(half[at_] - soft, place[at_])) for at_ in range(3))
        out = place - core
        if out.length > 1e-6:
            place = core + out.normalized() * min(out.length, soft)
        place[thin] *= 1 + puff * 2 * max(0.0, 1 - unit[broad[0]] ** 2) * max(0.0, 1 - unit[broad[1]] ** 2)
        vertex.co = place
    thing = part(name, meshed(name, work), at, rot, mat, longest(size))
    subdivided(thing, 1)
    if piping:
        turn = thing.rotation_euler.to_matrix()
        reach = soft * 0.29
        for level in (1, -1):
            line = []
            for a, b in rect(size[broad[0]] - 2 * reach, size[broad[1]] - 2 * reach, soft - reach, 4):
                point = [0.0, 0.0, 0.0]
                point[broad[0]], point[broad[1]], point[thin] = a, b, level * (half[thin] - reach)
                line.append(turn @ Vector(point) + Vector(at))
            tube(f"{thing.name} piping", line, piping, mat, smooth=False, closed=True)
    return thing


def onto(thing: bpy.types.Object, points, lift: float = 0.002, step: float = 0.04, way=None) -> list[Vector]:
    """A path laid on a part's finished surface: points filled in every `step` meters and each put on the surface, `lift` above.

    Each goes to the nearest place, or with `way` to where it lands going that way (`(0, 0, -1)` drops it from
    above, `(0, 1, 0)` presses it on from the front), which is how a path drawn over a shape keeps its own line.

    For a seam, a panel line, a stripe, a vein, or a lace that must follow a curved form: `k.tube("Seam", k.onto(body, points), 0.003)`.
    """
    if step <= 0 or len(points) < 2:
        raise ValueError(f"onto takes two points or more and a step in meters above 0, not {len(points)} and {step}.")
    if way is not None:
        way = heading(way, "onto's way")
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(thing, bpy.context.evaluated_depsgraph_get())
    local = (root().matrix_world.inverted() @ thing.matrix_world)
    back = local.inverted()
    dense = []
    for a, b in zip(points, points[1:]):
        count = max(1, math.ceil((Vector(b) - Vector(a)).length / step))
        dense += [Vector(a).lerp(Vector(b), number / count) for number in range(count)]
    dense.append(Vector(points[-1]))
    laid = []
    for point in dense:
        place = None
        if way is not None:
            place, normal, _, _ = tree.ray_cast(back @ point, (back.to_3x3() @ way).normalized())
        if place is None:
            place, normal, _, _ = tree.find_nearest(back @ point)
        laid.append(local @ (place + normal.normalized() * lift))
    return laid


def limbs(name: str, chains, mat: str = "skin", detail: float = 0.0, smooth: int = 4) -> bpy.types.Object:
    """One organic body over a skeleton of spheres: a creature, a figure, a hand, a root, a loaf, a rock.

    Each chain is points (x, y, z, radius) joined in order; chains that overlap become one skin. `detail` is the
    size of the skin's cells in meters (a fair one is chosen at 0); the modifiers stay live.
    """
    work = bmesh.new()
    radii = []
    for chain in chains:
        for pair in zip(chain, chain[1:]) if len(chain) > 1 else [(chain[0],)]:
            piece = bmesh.new()
            for x, y, z, radius in pair:
                bmesh.ops.create_icosphere(piece, subdivisions=2, radius=radius, matrix=Matrix.Translation((x, y, z)))
                radii.append(radius)
            if len(pair) > 1:
                hull = bmesh.ops.convex_hull(piece, input=piece.verts[:])
                inside = {element for element in hull["geom_interior"] + hull["geom_unused"] if isinstance(element, bmesh.types.BMVert)}
                bmesh.ops.delete(piece, geom=list(inside), context="VERTS")
            held = bpy.data.meshes.new(name)
            piece.to_mesh(held)
            piece.free()
            work.from_mesh(held)
            bpy.data.meshes.remove(held)
    middle = sum((vertex.co for vertex in work.verts), Vector()) / len(work.verts)
    bmesh.ops.translate(work, verts=work.verts, vec=-middle)
    across = max((max(v.co[axis] for v in work.verts) - min(v.co[axis] for v in work.verts)) for axis in range(3))
    thing = part(name, meshed(name, work), middle, mat=mat)
    remesh = thing.modifiers.new("Skin", "REMESH")
    remesh.mode, remesh.use_smooth_shade = "VOXEL", True
    remesh.voxel_size = detail or max(across / 180, min(across / 70, min(radii) * 0.6))
    if smooth:
        soften = thing.modifiers.new("Soften", "SMOOTH")
        soften.factor, soften.iterations = 0.6, smooth
    bpy.context.view_layer.update()
    return thing


def leaf(name: str, length: float, width: float, mat: str = "foliage", at=(0, 0, 0), rot=(0, 0, 0), curl: float = 0.25) -> bpy.types.Object:
    """One leaf, petal, feather, blade of grass, or hair: pointed, folded along its middle, curving up, growing along +Y."""
    rows, points, faces = 8, [], []
    for row in range(rows + 1):
        share = row / rows
        wide = width / 2 * math.sin(math.pi * min(0.97, share * 0.9 + 0.05)) * (1 - share ** 3 * 0.6)
        lift = curl * length * share * share
        for across in (-1, 0, 1):
            points.append((across * wide, share * length, lift + (abs(across) * wide * 0.35)))
    for row in range(rows):
        for column in range(2):
            corner = row * 3 + column
            faces.append((corner, corner + 1, corner + 4, corner + 3))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.shade_smooth()
    thing = part(name, mesh, at, rot, mat)
    wall = thing.modifiers.new("Thickness", "SOLIDIFY")
    wall.thickness, wall.offset = max(0.0006, width * 0.02), 0.0
    return thing


def copy(thing: bpy.types.Object, at=None, rot=None, scale: float = 1.0, name: str = "") -> bpy.types.Object:
    """Another of a part, sharing its mesh and repeating its modifiers, placed, turned, and sized."""
    other = thing.copy()
    other.name = free_name(name or thing.name.rstrip("0123456789").rstrip())
    for holder in thing.users_collection:
        holder.objects.link(other)
    if at is not None:
        other.location = at
    if rot is not None:
        other.rotation_euler = [math.radians(angle) for angle in rot]
    if scale != 1.0:
        other.scale = thing.scale * scale
    return other


def along(thing: bpy.types.Object, count: int, step) -> list[bpy.types.Object]:
    """The part and `count - 1` copies of it, each `step` (x, y, z) from the last: slats, fence posts, teeth, keys."""
    return [thing] + [copy(thing, at=thing.location + Vector(step) * number) for number in range(1, count)]


def around(thing: bpy.types.Object, count: int, center=(0, 0, 0), axis: str = "z", sweep: float = 360.0) -> list[bpy.types.Object]:
    """The part and copies of it on a ring about `axis` through `center`: spokes, petals, chair legs, a dial's marks."""
    bpy.context.view_layer.update()
    made = [thing]
    start = thing.matrix_basis.copy()
    for number in range(1, count):
        angle = math.radians(sweep * number / (count if sweep >= 360 else count - 1))
        turn = Matrix.Translation(center) @ Matrix.Rotation(angle, 4, axis.upper()) @ Matrix.Translation(-Vector(center))
        other = copy(thing)
        other.matrix_basis = turn @ start
        made.append(other)
    return made


def scatter(thing: bpy.types.Object, count: int, on: bpy.types.Object | None = None, ball=None, seed: int = 1, tilt: float = 35.0,
            jitter: float = 0.3, upright: bool = False) -> list[bpy.types.Object]:
    """The part and copies of it over the surface of `on`, or through a `ball` of (center, radius): leaves, grass, hair, pebbles, studs.

    Each lies out from the surface (or from the ball's middle), turned at random by up to `tilt` degrees and
    sized within `jitter`. With `upright` they stand up instead. The same `seed` scatters the same way.
    """
    chance = random.Random(seed)
    places: list[tuple[Vector, Vector]] = []
    if on is not None:
        bpy.context.view_layer.update()
        work = bmesh.new()
        work.from_object(on, bpy.context.evaluated_depsgraph_get())
        bmesh.ops.triangulate(work, faces=work.faces)
        # In the root's space, where the parts are placed
        work.transform(root().matrix_world.inverted() @ on.matrix_world)
        work.normal_update()
        faces = list(work.faces)
        for face in chance.choices(faces, weights=[face.calc_area() for face in faces], k=count):
            a, b, c = (vertex.co.copy() for vertex in face.verts)
            one, two = chance.random(), chance.random()
            if one + two > 1:
                one, two = 1 - one, 1 - two
            places.append((a + (b - a) * one + (c - a) * two, face.normal.copy()))
        work.free()
    else:
        center, radius = Vector(ball[0]), ball[1]
        while len(places) < count:
            offset = Vector((chance.uniform(-1, 1), chance.uniform(-1, 1), chance.uniform(-1, 1)))
            if 0.05 < offset.length <= 1:
                places.append((center + offset * radius, offset.normalized()))
    made = [thing] + [copy(thing) for _ in range(count - 1)]
    for piece, (place, normal) in zip(made, places):
        way = Vector((0, 0, 1)) if upright else normal
        lie = way.to_track_quat("Z" if upright else "Y", "X" if upright else "Z")
        wobble = Matrix.Rotation(math.radians(chance.uniform(-tilt, tilt)), 4, "X") @ Matrix.Rotation(math.radians(chance.uniform(-tilt, tilt)), 4, "Z")
        piece.location = place
        piece.rotation_euler = (lie.to_matrix().to_4x4() @ wobble).to_euler()
        piece.scale = (1 + chance.uniform(-jitter, jitter),) * 3
        piece["loose"] = True
    return made


def cut(thing: bpy.types.Object, cutter: bpy.types.Object, round: float = 0.004) -> bpy.types.Object:
    """Cut `cutter`'s shape out of a part, with a clean bevel on the new edge: a window, a wheel arch, a hole, a groove.

    The boolean stays live: the cutter is kept, hidden, in the `Cutters` collection, and moving it moves the hole.
    """
    boolean = thing.modifiers.new("Cut", "BOOLEAN")
    boolean.operation, boolean.object, boolean.solver = "DIFFERENCE", cutter, "EXACT"
    beveled(thing, round, 2, 45.0)
    if not cutter.get("cutter"):
        cutter["cutter"] = True
        cutter.hide_render = True
        cutter.display_type = "WIRE"
        for holder in cutter.users_collection:
            holder.objects.unlink(cutter)
        collection("Cutters").objects.link(cutter)
        cutter.hide_set(True)
    return thing


def mirror(thing: bpy.types.Object, axis: str = "x") -> bpy.types.Object:
    """A live mirror of a part across the model's middle: build one side, get both."""
    modifier = thing.modifiers.new("Mirror", "MIRROR")
    modifier.use_axis = [letter == axis for letter in "xyz"]
    modifier.mirror_object = root()
    return thing


def text(name: str, words: str, size: float, at=(0, 0, 0), mat: str = DEFAULT_MATERIAL, depth: float = 0.003, rot=(90, 0, 0)) -> bpy.types.Object:
    """Words as letters with depth, centered on `at`, facing front unless turned: a label, a sign, a dial's numbers, a logo."""
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.extrude, data.align_x, data.align_y = words, size, depth / 2, "CENTER", "CENTER"
    data.bevel_depth = min(depth, size) * 0.08
    return part(name, data, at, rot, mat)


def screws(name: str, places, radius: float = 0.006, mat: str = "steel", facing=(0, -1, 0)) -> list[bpy.types.Object]:
    """A screw head, rivet, nail, button, or gem at each place, facing out along `facing`."""
    head = lathe(name, [(0, 0), (radius, 0), (radius * 0.8, radius * 0.5), (0, radius * 0.6)], places[0], mat, segments=16, round=0)
    head.rotation_euler = heading(facing, "screws' facing").to_track_quat("Z", "Y").to_euler()
    return [head] + [copy(head, at=place) for place in places[1:]]


def stitches(name: str, points, mat: str = "fabric #e8dcc0", gap: float = 0.012, radius: float = 0.0012) -> list[bpy.types.Object]:
    """A row of stitches, or any dashed line, along a path of points: each one a short thread, all sharing one mesh."""
    path = [Vector(point) for point in points]
    lengths = [(b - a).length for a, b in zip(path, path[1:])]
    total, made, first = sum(lengths), [], None
    for number in range(int(total / gap)):
        travel, segment = (number + 0.5) * gap, 0
        while travel > lengths[segment]:
            travel, segment = travel - lengths[segment], segment + 1
        a, b = path[segment], path[segment + 1]
        place, way = a.lerp(b, travel / lengths[segment]), (b - a).normalized()
        if first is None:
            half = gap * 0.3
            first = part(name, curve(name, [Vector((0, 0, -half)), Vector((0, 0, half))], radius, False, False), place, mat=mat)
            made.append(first)
        else:
            made.append(copy(first, at=place))
        made[-1].rotation_euler = way.to_track_quat("Z", "Y").to_euler()
        made[-1]["loose"] = True
    return made


def steam(at, height: float = 0.12, wisps: int = 3, width: float = 0.02, seed: int = 3) -> None:
    """Wisps of steam or smoke rising from a place."""
    chance = random.Random(seed)
    for number in range(wisps):
        x, y, z = Vector(at) + Vector((chance.uniform(-width, width), chance.uniform(-width, width), 0))
        sway = chance.choice((-1, 1)) * width * 0.6
        points = [(x + sway * math.sin(step * 1.7 + number), y, z + height * step / 5) for step in range(6)]
        tube("Steam", points, [width * r for r in (0.04, 0.12, 0.18, 0.16, 0.1, 0.02)], "steam")["loose"] = True


def soft(*things: bpy.types.Object | list, on: bool = True) -> None:
    """Say that parts are loose (cloth, hair, a beard), so that a posed figure drapes them; `on=False` is `hard`."""
    for thing in things:
        for one in thing if isinstance(thing, list) else [thing]:
            one["asset_soft"] = int(on)


def hard(*things: bpy.types.Object | list) -> None:
    """Say that parts are rigid, whatever they are made of: a leather cuirass, a stiff collar."""
    soft(*things, on=False)


def bring(name: str, path: str, faces: int = 60000, weld: float = 0.0001) -> list[bpy.types.Object]:
    """A model made elsewhere (generated from a picture, scanned, downloaded) as parts of this one, made fit to edit.

    Reads GLB, glTF, FBX, OBJ, STL, or USD; drops its cameras and lights, joins vertices closer than `weld`
    meters, keeps its materials, names its parts `name`, and thins a mesh of more than `faces` with a live
    Decimate modifier. Then `finish(name, height=...)` sizes and stands it.
    """
    before = set(bpy.data.objects)
    convert_kit.bring(path)
    bpy.context.view_layer.update()
    came = [thing for thing in bpy.data.objects if thing not in before]
    kept = [thing for thing in came if thing.type == "MESH"]
    worlds = {thing: thing.matrix_world.copy() for thing in kept}
    total = sum(len(thing.data.polygons) for thing in kept)
    for thing in kept:
        for holder in thing.users_collection:
            holder.objects.unlink(thing)
        collection(_state["group"]).objects.link(thing)
        thing["asset_brought"] = True
        thing.parent = root()
        thing.matrix_world = worlds[thing]
        thing.name = free_name(name)
        work = bmesh.new()
        work.from_mesh(thing.data)
        bmesh.ops.remove_doubles(work, verts=work.verts, dist=weld / max(thing.matrix_world.to_scale()))
        work.to_mesh(thing.data)
        work.free()
        if total > faces:
            thin = thing.modifiers.new("Thin", "DECIMATE")
            thin.ratio = faces / total
    for thing in came:
        if thing not in kept:
            bpy.data.objects.remove(thing)
    bpy.context.view_layer.update()
    return kept


# A face by its expression: the brows' height at the nose, the middle, and the temple; how much of each eye the lid
# covers; the mouth's corners and middle against its line. Heights are shares of the head's width.
EXPRESSIONS = {
    "calm": ((0.14, 0.17, 0.145), 0.3, 0.022, -0.004),
    "happy": ((0.155, 0.195, 0.16), 0.36, 0.055, -0.012),
    "angry": ((0.095, 0.15, 0.185), 0.38, -0.022, 0.01),
    "surprised": ((0.2, 0.235, 0.205), 0.05, 0.0, 0.0),
    "sad": ((0.185, 0.155, 0.12), 0.4, -0.032, 0.012),
}


def face(at, width: float, expression: str = "calm", eyes: str = "plastic #3b5b7a", brows: str = "fabric #4a3426",
         skin: str = "skin #c98d6e", lips: str = "skin #a8544c") -> list[bpy.types.Object]:
    """Eyes with their lids, brows, and a mouth for a head facing `-y`: friendly unless another expression is asked.

    `at` is the point of the face's surface midway between the eyes, and `width` the head's width there.
    `expression` is `calm`, `happy`, `angry`, `surprised`, or `sad`; `skin` colors the lids. The nose is the script's.

    Raises:
        ValueError: for an expression that is not one.
    """
    if expression not in EXPRESSIONS:
        raise ValueError(f"face's expression is {', '.join(EXPRESSIONS)}, not {expression!r}")
    heights, lid, corner, middle = EXPRESSIONS[expression]
    x, y, z = at
    ball = 0.082 * width
    made = []
    for side in (-1, 1):
        eye = (x + side * 0.2 * width, y + 0.003 * width, z)
        made.append(lathe("Eye", [(0, -0.2 * ball), (0.9 * ball, -0.1 * ball), (ball, 0.1 * ball), (0.65 * ball, 0.34 * ball), (0, 0.42 * ball)],
                          at=eye, mat="ceramic #f2efe8", axis="-y"))
        for name, size, depth, mat in (("Eye iris", 0.52, 0.45, eyes), ("Eye pupil", 0.27, 0.52, "plastic #121216")):
            made.append(lathe(name, [(0, 0), (size * ball, 0), (0, 0.12 * ball)], at=(eye[0] - side * 0.04 * ball, eye[1] - depth * ball, z - 0.08 * ball),
                              mat=mat, axis="-y"))
        # The lid's edge crosses the eye, and the lid is as thick as what it covers is high
        edge = z + ball * (1.0 - 2.0 * lid)
        arc = [(eye[0] + at_ * ball, eye[1] - (0.62 - 0.3 * at_ * at_) * ball, edge + (0.3 - 0.45 * at_ * at_) * ball) for at_ in (-1.05, -0.5, 0, 0.5, 1.05)]
        made.append(tube("Eyelid", arc, max(0.2, 0.8 * lid) * ball, mat=skin))
        brow = [(x + side * share * width, y - depth * width, z + height * width)
                for share, depth, height in zip((0.07, 0.2, 0.33), (0.032, 0.03, -0.03), heights)]
        made.append(tube("Brow", brow, [0.017 * width, 0.022 * width, 0.01 * width], mat=brows))
    line = z - 0.4 * width
    if expression == "surprised":
        ring = [(x + 0.055 * width * math.cos(turn), y, line + 0.07 * width * math.sin(turn)) for turn in (math.tau * step / 10 for step in range(10))]
        made.append(tube("Mouth", ring, 0.018 * width, mat=lips, closed=True))
    else:
        points = [(x + share * width, y + 0.03 * width * abs(share) / 0.17, line + (corner if abs(share) > 0.1 else middle if not share else (corner + middle) / 3) * width)
                  for share in (-0.17, -0.09, 0.0, 0.09, 0.17)]
        made.append(tube("Mouth", points, 0.017 * width, mat=lips))
    return made


def hair(at, radius: float, length: float = 0.0, mat: str = "fabric #4a3426", name: str = "Hair") -> bpy.types.Object:
    """A head of hair with body to it, for a head of `radius` centered at `at` and facing `-y`.

    It covers the top and back and leaves the face. `length` is how far below the head's middle it falls, down the
    back and beside the face, as wide as the head and thick from every side; 0 is short hair.
    """
    x, y, z = at
    r = radius

    def point(side: float, back: float, up: float, size: float) -> tuple:
        return (x + side * r, y + back * r, z + up * r, size * r)

    # The skin over these spheres is drawn in from them, so the cap is larger than the head it is to cover
    chains = [[point(0, -0.5, 0.78, 0.5), point(0, -0.08, 0.68, 0.82), point(0, 0.32, 0.45, 0.86), point(0, 0.5, -0.05, 0.66)]]
    for side in (-1, 1):
        chains.append([point(0, -0.08, 0.68, 0.74), point(0.55 * side, -0.05, 0.55, 0.62), point(0.68 * side, 0.3, 0.0, 0.48)])
        if length > 0:
            low = -length / r
            chains.append([point(0.72 * side, 0.3, 0.1, 0.42), point(0.82 * side, 0.45, low * 0.5, 0.45), point(0.7 * side, 0.55, low, 0.22)])
    if length > 0:
        low = -length / r
        chains.append([point(0, 0.5, -0.05, 0.62), point(0, 0.75, low * 0.5, 0.68), point(0, 0.75, low, 0.34)])
    return limbs(name, chains, mat=mat)


def flat(pieces: list) -> list:
    """The parts in a list of parts and lists of parts, as verbs that make several return them."""
    return [one for piece in pieces for one in (piece if isinstance(piece, list) else [piece])]


def wear(thing: bpy.types.Object, on: list, sink: float = 0.004) -> bpy.types.Object:
    """Set a hat, crown, or band down on a head and its hair, so that neither sinks into the other.

    `thing` moves up or down until its lowest rim rests on the highest of `on` (the head and the hair, parts or lists
    of them) under that rim, `sink` meters into it. It keeps its place in x and y.
    """
    bpy.context.view_layer.update()
    own = [point for points, _ in surfaces([thing]).values() for point in points]
    below = [point for points, _ in surfaces(flat(on)).values() for point in points]
    bottom, top = min(point.z for point in own), max(point.z for point in own)
    middle = Vector((sum(f(point.x for point in own) for f in (min, max)) / 2, sum(f(point.y for point in own) for f in (min, max)) / 2))
    inner = min((point.xy - middle).length for point in own if point.z <= bottom + 0.3 * (top - bottom) + 1e-6)
    rim = [point.z for point in below if 0.85 * inner <= (point.xy - middle).length <= 1.15 * inner]
    rest = max(rim or [point.z for point in below if (point.xy - middle).length <= 1.15 * inner])
    thing.location.z += (rest - sink - bottom) / thing.parent.matrix_world.to_scale().z
    return thing


def moving(name: str, pieces: list, pivot, open: float = 0.0, axis: str = "x") -> bpy.types.Object:
    """Join parts into one object whose origin is where it turns: a wheel, a door, a lid, a turret, a lever.

    `pieces` are parts, or lists of them; `pivot` is the point (x, y, z) they turn about, a wheel's hub or a
    hinge's line. `open` turns the object that many degrees about `axis` (`x`, `y`, or `z`), right-handed: a lid
    hinged at its back edge lifts with a negative angle about x. A game or an animation turns it by the same axis.

    Raises:
        ValueError: for no parts, or an axis that is not one.
    """
    things = flat(pieces)
    if not things or axis not in ("x", "y", "z") or len(pivot) != 3:
        raise ValueError(f"moving takes a name, parts, a pivot (x, y, z), and an axis x, y, or z, not {len(things)} parts, {pivot!r}, and {axis!r}.")
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    back = root().matrix_world.inverted()
    work = bmesh.new()
    materials: list = []
    for thing in things:
        mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), depsgraph=graph)
        local = back @ thing.matrix_world
        mesh.transform(Matrix.Translation(-Vector(pivot)) @ local)
        if local.determinant() < 0:
            mesh.flip_normals()
        used = [slot.material for slot in thing.material_slots] or [None]
        materials += [material for material in used if material not in materials]
        for face in mesh.polygons:
            face.material_index = materials.index(used[min(face.material_index, len(used) - 1)])
        work.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    joined = bpy.data.meshes.new(name)
    work.to_mesh(joined)
    work.free()
    for material in materials:
        joined.materials.append(material)
    for thing in things:
        bpy.data.objects.remove(thing)
    made = part(name, joined, pivot)
    made.rotation_euler["xyz".index(axis)] = math.radians(open)
    bpy.context.view_layer.update()
    return made


# Finish


def parts() -> list[bpy.types.Object]:
    """Every part of the model that a render shows."""
    return [thing for thing in collection().all_objects if thing.type != "EMPTY" and not thing.get("cutter") and not thing.hide_render]


def surfaces(things) -> dict[bpy.types.Object, tuple[list[Vector], list[list[int]]]]:
    """Each part as it renders, modifiers applied: its points in the world and its faces."""
    graph = bpy.context.evaluated_depsgraph_get()
    made: dict = {}
    for thing in things:
        shape = thing.evaluated_get(graph)
        mesh = shape.to_mesh()
        if mesh is not None and mesh.vertices:
            world = thing.matrix_world
            made[thing] = ([world @ vertex.co for vertex in mesh.vertices], [list(face.vertices) for face in mesh.polygons])
        shape.to_mesh_clear()
    return made


def volume(points: list[Vector], faces: list[list[int]]) -> float | None:
    """The signed volume of a closed surface, negative where it is inside out; `None` for an open one."""
    edges: dict[tuple[int, int], int] = {}
    total = 0.0
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            key = (a, b) if a < b else (b, a)
            edges[key] = edges.get(key, 0) + 1
        first = points[face[0]]
        for b, c in zip(face[1:], face[2:]):
            total += first.dot(points[b].cross(points[c])) / 6
    return total if edges and all(uses == 2 for uses in edges.values()) else None


def floating(shapes: dict, floor: float, reach: float) -> list[str]:
    """The parts that neither stand on the floor nor touch, through other parts, one that does, with how far off and from what."""
    things = [thing for thing in shapes if not thing.get("loose")]
    bounds, trees = {}, {}
    for thing in things:
        points, faces = shapes[thing]
        bounds[thing] = tuple(Vector(pick(point[axis] for point in points) for axis in range(3)) for pick in (min, max))
        trees[thing] = BVHTree.FromPolygons(points, faces)

    def touch(a: bpy.types.Object, b: bpy.types.Object) -> bool:
        if any(bounds[a][0][axis] > bounds[b][1][axis] + reach or bounds[b][0][axis] > bounds[a][1][axis] + reach for axis in range(3)):
            return False
        if trees[a].overlap(trees[b]):
            return True
        for one, other in ((a, b), (b, a)):
            points = shapes[one][0]
            for point in points[:: max(1, len(points) // 300)]:
                found = trees[other].find_nearest(point, reach)
                if found[0] is not None:
                    return True
        # One wholly inside the other
        return any(all(bounds[big][0][axis] <= bounds[small][0][axis] and bounds[small][1][axis] <= bounds[big][1][axis] for axis in range(3))
                   for small, big in ((a, b), (b, a)))

    held = [thing for thing in things if bounds[thing][0].z <= floor + reach]
    waiting = [thing for thing in things if thing not in held]
    for standing in held:
        for thing in [thing for thing in waiting if touch(standing, thing)]:
            waiting.remove(thing)
            held.append(thing)

    def gap(thing: bpy.types.Object) -> str:
        points = shapes[thing][0]
        away, other = min((trees[one].find_nearest(point)[3], one.name) for one in held for point in points[:: max(1, len(points) // 100)])
        said = f"{away * 1000:.0f} mm" if away < 0.1 else f"{away:.2f} m"
        return f"{thing.name}: {said} from {other}"

    if not held:
        return [f"{thing.name}: {bounds[thing][0].z - floor:.3f} m above the floor" for thing in waiting]
    return [gap(thing) for thing in waiting]


def studio(scene: bpy.types.Scene, things: list[bpy.types.Object], around_: float, up: float) -> None:
    """Give the file a camera that frames the model from `around_` degrees off the front and `up`, and `light_kit`'s light."""
    holder = bpy.data.collections.get(STUDIO)
    if holder is None:
        holder = bpy.data.collections.new(STUDIO)
        scene.collection.children.link(holder)
    for thing in list(holder.objects):
        bpy.data.objects.remove(thing)
    scene.world = None
    bpy.context.view_layer.update()
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    holder.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 960
    scene.cycles.samples = 96
    low = Vector(min((thing.matrix_world @ Vector(c))[axis] for thing in things for c in thing.bound_box) for axis in range(3))
    high = Vector(max((thing.matrix_world @ Vector(c))[axis] for thing in things for c in thing.bound_box) for axis in range(3))
    if high.z - low.z > 1.4 * max(high.x - low.x, high.y - low.y):
        scene.render.resolution_x, scene.render.resolution_y = 960, 1280
    camera.data.lens = LENS
    # Low enough an eye sees the far edge of the floor as a line across the picture
    shape = scene.render.resolution_y / max(scene.render.resolution_x, scene.render.resolution_y)
    round_, high = math.radians(around_), max(math.radians(up), math.atan(camera.data.sensor_width / 2 / LENS * shape) + math.radians(1.5))
    offset = Vector((math.sin(round_) * math.cos(high), -math.cos(round_) * math.cos(high), math.sin(high)))
    camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    points = framing.Subject(things, lambda _thing: True, lambda thing: [thing.matrix_world @ Vector(c) for c in thing.bound_box]).points()
    bpy.context.view_layer.update()
    place, _ = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [float(value) for point in points for value in point])
    middle = Vector((points.min(axis=0) + points.max(axis=0)) / 2)
    depth = (Vector(place) - middle).dot(offset)
    camera.location = Vector(place) + offset * depth * (AIR - 1)
    camera.data.clip_start, camera.data.clip_end = max(0.001, depth / 50), depth * 200
    bpy.context.view_layer.update()
    before = set(scene.collection.objects)
    light_kit.present(scene)
    for thing in set(scene.collection.objects) - before:
        scene.collection.objects.unlink(thing)
        holder.objects.link(thing)


def export(path: str, things: list[bpy.types.Object]) -> None:
    """Write the model alone as a GLB, each material as its plain color and roughness, which a GLB can carry."""
    cut_links = []
    for material in {slot.material for thing in things for slot in thing.material_slots if slot.material}:
        tree = material.node_tree
        for link in list(tree.links):
            if link.to_node.bl_idname == "ShaderNodeBsdfPrincipled":
                cut_links.append((tree, link.from_socket, link.to_socket))
                tree.links.remove(link)
    for thing in list(bpy.context.view_layer.objects.selected):
        thing.select_set(False)
    for thing in [root(), *things]:
        thing.select_set(True)
    try:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True)
    finally:
        for tree, start, end in cut_links:
            tree.links.new(start, end)


def finished() -> dict | None:
    """What the last `finish` of this run reported, for the tool that ran the script (`script_kit`)."""
    return _state["finished"]


def finish(name: str, height: float = 0.0, length: float = 0.0, width: float = 0.0, view: float = AROUND, up: float = UP,
           glb: bool = True) -> dict:
    """Stand the model on the floor at its real size, check it, and save it with a camera and light, and as a GLB.

    `height`, `length` (the longer way across the floor), or `width` (left to right) sizes the whole model to that many meters; `view` and `up` are
    where the camera looks from, in degrees off the front and above. Prints one line of JSON and returns it:
    `size_m`, `parts`, `triangles`, `materials`, and where there is something to fix, `floating`, `flipped`, and `unpainted`.
    """
    if not isinstance(view, int | float) or not isinstance(up, int | float):
        raise ValueError(f"finish's view and up are the camera's degrees off the front and above, as view=-32, up=17, not {view!r} and {up!r}.")
    scene = bpy.context.scene
    base = root()
    things = parts()
    if not things:
        raise ValueError("There is nothing to finish: make parts first.")
    unpainted = []
    for thing in things:
        if not any(slot.material for slot in thing.material_slots):
            unpainted.append(thing.name)
            paint(thing, DEFAULT_MATERIAL)
    base.location, base.scale = (0, 0, 0), (1, 1, 1)
    # The kit's models face -Y; what was brought from a file may face any way
    base["asset_front"] = not any(thing.get("asset_brought") for thing in things)
    bpy.context.view_layer.update()
    shapes = surfaces(things)
    low, high = (Vector(pick(p[axis] for points, _ in shapes.values() for p in points) for axis in range(3)) for pick in (min, max))
    span = high - low
    asked = next(((value, axis) for value, axis in ((height, 2), (length, 0 if span.x >= span.y else 1), (width, 0)) if value), None)
    factor = asked[0] / span[asked[1]] if asked else 1.0
    base.scale = (factor,) * 3
    base.location = -Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)) * factor
    bpy.context.view_layer.update()
    flipped = []
    shapes = surfaces(things)
    checked = set()
    for thing, (points, faces) in shapes.items():
        if thing.type != "MESH" or thing.data in checked or any(m.type in ("SCREW", "BOOLEAN", "MIRROR") for m in thing.modifiers):
            continue
        checked.add(thing.data)
        inside = volume(points, faces)
        if inside is not None and inside < 0:
            thing.data.flip_normals()
            flipped.append(thing.name)
    reach = max(TOUCH, TOUCH_SHARE * max(span) * factor)
    loose = floating(shapes, 0.0, reach)
    for other in list(scene.collection.children):
        if not other.all_objects and not other.get("asset_model"):
            bpy.data.collections.remove(other)
    collection().name = name.title()
    base.name = name.title()
    studio(scene, things, view, up)
    path = f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    report = {
        "model": name, "size_m": [round(value * factor, 3) for value in span], "parts": len(things),
        "triangles": sum(len(face) - 2 for _, faces in shapes.values() for face in faces),
        "materials": sorted({slot.material.name for thing in things for slot in thing.material_slots if slot.material}), "blend": path,
    }
    if glb:
        export(os.path.abspath(f"{name}.glb"), things)
        report["glb"] = f"{name}.glb"
    for key, value in (("floating", loose), ("flipped", flipped), ("unpainted", unpainted)):
        if value:
            report[key] = value[:12]
    _state["finished"] = report
    print(json.dumps(report), flush=True)
    return report
