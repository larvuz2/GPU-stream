# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The slow operators of a script, done through the data API instead, with the same result.

Every `bpy.ops` call brings the scene's dependency graph up to date, which
costs more the more the scene holds, so a script that adds thousands of
primitives takes minutes to build what the data API builds in seconds.
`swapped` puts a stand-in in place of `bpy.ops` while a script runs: the
operators of `REPLACEMENTS` are done with `bpy.data` and `bmesh`, and every
other operator, and every call a replacement does not fully understand (a
positional context, an argument it does not know, edit mode, a selection it
cannot reproduce), goes to the real operator unchanged. A replacement makes
what the operator makes: the same geometry, attributes, and default UVs, the
same object and data names, transform, and collection, the same selection and
active object.

An operator leaves every `matrix_world` up to date; a replacement cannot,
without paying the cost it saves. It brings up to date the matrix of the
object it creates, and, at each call, that of the object last created and of
the active one, so a script that moves what it just made and then reads its
matrix (to parent to it) reads it right. An older object moved by hand is
current only after the next real operator or `view_layer.update()`.

`Ledger` counts the time of every operator, replaced or not, so a slow run can
say where its time went.
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import Callable, Iterator

import bmesh
import bpy
from bl_operators.add_mesh_torus import add_torus, add_uvs
from mathutils import Euler, Matrix, Vector

# What a replacement says where it cannot reproduce the call: the real operator runs
PASS = object()
# What every add operator takes besides its own shape
PLACING = {"location", "rotation", "align", "enter_editmode"}


class Ledger:
    """Every operator call of a run, by name: how many, and how long they took in all."""

    def __init__(self) -> None:
        self.calls: dict[str, list[float]] = {}
        self.running = ""

    def note(self, name: str, seconds: float) -> None:
        """Add one call of `name`."""
        entry = self.calls.setdefault(name, [0, 0.0])
        entry[0] += 1
        entry[1] += seconds

    def slowest(self) -> tuple[str, int, float] | None:
        """The operator that took the most time in all, with its count and seconds, or none where no operator ran."""
        if not self.calls:
            return None
        name, (count, seconds) = max(self.calls.items(), key=lambda item: item[1][1])
        return name, int(count), seconds


class Maker:
    """The replacements and the little they remember between calls: the last object made, whose matrix is kept current."""

    def __init__(self) -> None:
        self.last: bpy.types.Object | None = None

    def refresh(self) -> None:
        """Bring up to date the matrices of the object last made and of the active one, where nothing parents or constrains them."""
        for thing in (self.last, bpy.context.view_layer.objects.active):
            try:
                if thing is not None and thing.parent is None and not thing.constraints:
                    matrix_of(thing)
            except ReferenceError:  # deleted since
                self.last = None

    def place(self, name: str, data: bpy.types.ID | None, asked: dict) -> bpy.types.Object:
        """A new object holding `data`, linked where an add operator links one, placed, selected alone, and made active."""
        thing = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(thing)
        deselect()
        thing.location = asked.get("location", bpy.context.scene.cursor.location)
        thing.rotation_euler = asked.get("rotation", (0.0, 0.0, 0.0))
        matrix_of(thing)
        thing.select_set(True)
        bpy.context.view_layer.objects.active = thing
        self.last = thing
        return thing


def matrix_of(thing: bpy.types.Object) -> None:
    """Set an unparented object's `matrix_world` from its own transform, leaving the transform exactly as it was.

    Assigning `matrix_world` writes the transform back from the matrix, which
    would turn an angle of 7 radians into 0.72, so the three channels of the
    object's own rotation mode are put back.
    """
    kept = (thing.location.copy(), thing.rotation_euler.copy(), thing.rotation_quaternion.copy(), tuple(thing.rotation_axis_angle), thing.scale.copy())
    thing.matrix_world = thing.matrix_basis.copy()
    thing.location, thing.rotation_euler, thing.rotation_quaternion, thing.rotation_axis_angle, thing.scale = kept


def deselect() -> None:
    """Deselect every selected object of the view layer, reading only those that are selected."""
    for thing in list(bpy.context.view_layer.objects.selected):
        thing.select_set(False)


def addable(args: tuple, asked: dict, known: set[str]) -> bool:
    """Whether an add call is one a replacement reproduces: in object mode, no positional context, only known arguments."""
    return (
        not args and bpy.context.mode == "OBJECT" and not set(asked) - known - PLACING
        and asked.get("align", "WORLD") == "WORLD" and not asked.get("enter_editmode", False)
    )


def primitive(name: str, known: set[str], build: Callable[[bmesh.types.BMesh, dict, bool], None], scales: bool = True) -> Callable:
    """A replacement for one `mesh.primitive_*_add`: `build` fills an empty BMesh as the operator's own BMesh operator does.

    A primitive's `scale` goes into its vertices, not onto the object, as the operator does it. A mirrored
    or flat one is left to the operator, which turns the faces its own way, and so is any scale where the
    operator does not honor it (`scales` false).
    """

    def replaced(maker: Maker, args: tuple, asked: dict) -> object:
        size = Vector(asked.get("scale", (1.0, 1.0, 1.0)))
        if not addable(args, asked, known | {"calc_uvs"} | ({"scale"} if scales else set())) or min(size) <= 0:
            return PASS
        mesh = bpy.data.meshes.new(name)
        work = bmesh.new()
        try:
            uvs = asked.get("calc_uvs", True)
            if uvs:
                work.loops.layers.uv.new("UVMap")
            build(work, asked, uvs)
            # An operator leaves what it made selected, which the next edit-mode operator works on
            for element in (*work.verts, *work.edges, *work.faces):
                element.select = True
            if uvs:
                for face in work.faces:
                    face.uv_select = True
                    for loop in face.loops:
                        loop.uv_select_vert = loop.uv_select_edge = True
            bmesh.ops.scale(work, vec=size, verts=work.verts)
            work.to_mesh(mesh)
        finally:
            work.free()
        maker.place(name, mesh, asked)
        return {"FINISHED"}

    return replaced


def filled(asked: dict, key: str, default: str) -> tuple[bool, bool]:
    """Whether a `*_fill_type` argument caps the ends, and with a fan of triangles."""
    kind = asked.get(key, default)
    return kind != "NOTHING", kind == "TRIFAN"


def cylinder(work: bmesh.types.BMesh, asked: dict, uvs: bool, radius1: float, radius2: float) -> None:
    """A cone or a cylinder, as `primitive_cone_add` and `primitive_cylinder_add` build it."""
    ends, fan = filled(asked, "end_fill_type", "NGON")
    bmesh.ops.create_cone(
        work, cap_ends=ends, cap_tris=fan, segments=asked.get("vertices", 32), radius1=radius1, radius2=radius2,
        depth=asked.get("depth", 2.0), calc_uvs=uvs,
    )


def torus(maker: Maker, args: tuple, asked: dict) -> object:
    """`primitive_torus_add`, whose own geometry functions Blender ships in Python."""
    known = {"major_segments", "minor_segments", "major_radius", "minor_radius", "generate_uvs"}
    if not addable(args, asked, known):
        return PASS
    major, minor = asked.get("major_segments", 48), asked.get("minor_segments", 12)
    verts, faces = add_torus(asked.get("major_radius", 1.0), asked.get("minor_radius", 0.25), major, minor)
    mesh = bpy.data.meshes.new("Torus")
    mesh.vertices.add(len(verts) // 3)
    mesh.loops.add(len(faces))
    mesh.polygons.add(len(faces) // 4)
    mesh.vertices.foreach_set("co", verts)
    mesh.polygons.foreach_set("loop_start", range(0, len(faces), 4))
    mesh.loops.foreach_set("vertex_index", faces)
    mesh.shade_flat()
    if asked.get("generate_uvs", True):
        add_uvs(mesh, minor, major)
    mesh.update()
    # The operator leaves its mesh selected
    mesh.vertices.foreach_set("select", [True] * len(mesh.vertices))
    mesh.edges.foreach_set("select", [True] * len(mesh.edges))
    mesh.polygons.foreach_set("select", [True] * len(mesh.polygons))
    maker.place("Torus", mesh, asked)
    return {"FINISHED"}


def light_add(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.light_add`."""
    if not addable(args, asked, {"type", "radius"}):
        return PASS
    kind = asked.get("type", "POINT")
    if kind not in ("POINT", "SUN", "SPOT", "AREA"):
        return PASS
    light = bpy.data.lights.new(kind.title(), kind)
    if kind == "SUN":
        light.energy = 1.0
    elif kind == "AREA":
        light.size = asked.get("radius", 1.0)
    maker.place(kind.title(), light, asked)
    return {"FINISHED"}


def camera_add(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.camera_add`."""
    if not addable(args, asked, set()):
        return PASS
    maker.place("Camera", bpy.data.cameras.new("Camera"), asked)
    return {"FINISHED"}


def empty_add(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.empty_add`."""
    if not addable(args, asked, {"type", "radius"}):
        return PASS
    thing = maker.place("Empty", None, asked)
    thing.empty_display_type = asked.get("type", "PLAIN_AXES")
    thing.empty_display_size = asked.get("radius", 1.0)
    return {"FINISHED"}


def meshes_selected() -> list[bpy.types.Object] | None:
    """The selected, editable mesh objects, or none where the selection holds anything else (which the real operator treats its own way)."""
    chosen = list(bpy.context.view_layer.objects.selected)
    if not chosen or any(thing.type != "MESH" or thing.library or thing.data.library for thing in chosen):
        return None
    return chosen


def shade(smooth: bool) -> Callable:
    """A replacement for `object.shade_smooth` or `object.shade_flat`."""

    def replaced(maker: Maker, args: tuple, asked: dict) -> object:
        chosen = meshes_selected()
        if args or asked or chosen is None or bpy.context.mode != "OBJECT":
            return PASS
        for thing in chosen:
            if smooth:
                thing.data.shade_smooth()
            else:
                thing.data.shade_flat()
        return {"FINISHED"}

    return replaced


def transform_apply(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.transform_apply` on unparented meshes with no children, data of their own, and no mirrored scale.

    The mesh takes the channels asked for and the object's own are reset. A
    rotation applied without the scale is left to the real operator, which
    has to shear the mesh against an uneven scale.
    """
    chosen = meshes_selected()
    where, turn, size = asked.get("location", True), asked.get("rotation", True), asked.get("scale", True)
    if args or set(asked) - {"location", "rotation", "scale"} or chosen is None or bpy.context.mode != "OBJECT" or (turn and not size):
        return PASS
    for thing in chosen:
        plain = (
            thing.parent is None and not thing.children and not thing.constraints and thing.data.users == 1
            and thing.rotation_mode == "XYZ" and min(thing.scale) > 0 and thing.delta_location.length == 0
            and tuple(thing.delta_scale) == (1.0, 1.0, 1.0) and Vector(thing.delta_rotation_euler).length == 0
        )
        if not plain:
            return PASS
    for thing in chosen:
        matrix = Matrix.Identity(4)
        if size:
            matrix = Matrix.Diagonal((*thing.scale, 1.0))
        if turn:
            matrix = thing.rotation_euler.to_matrix().to_4x4() @ matrix
        if where:
            matrix = Matrix.Translation(thing.location) @ matrix
        thing.data.transform(matrix, shape_keys=True)
        thing.data.update()
        if size:
            thing.scale = (1.0, 1.0, 1.0)
        if turn:
            thing.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        if where:
            thing.location = (0.0, 0.0, 0.0)
        matrix_of(thing)
    return {"FINISHED"}


def select_all(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.select_all` to deselect; the other actions depend on what is visible and selectable, and stay the operator's."""
    if args or set(asked) - {"action"} or asked.get("action") != "DESELECT" or bpy.context.mode != "OBJECT":
        return PASS
    deselect()
    return {"FINISHED"}


def modifier_add(maker: Maker, args: tuple, asked: dict) -> object:
    """`object.modifier_add` on the active object, named as the operator names it."""
    thing = bpy.context.view_layer.objects.active
    kind = asked.get("type", "SUBSURF")
    known = bpy.types.Modifier.bl_rna.properties["type"].enum_items.get(kind)
    if args or set(asked) - {"type"} or thing is None or known is None or bpy.context.mode != "OBJECT" or kind == "NODES":
        return PASS
    # An empty name takes the kind's own default, as the operator's does
    return {"FINISHED"} if thing.modifiers.new("", kind) is not None else PASS


REPLACEMENTS: dict[str, Callable[[Maker, tuple, dict], object]] = {
    "mesh.primitive_cube_add": primitive(
        "Cube", {"size"}, lambda work, asked, uvs: bmesh.ops.create_cube(work, size=asked.get("size", 2.0), calc_uvs=uvs)
    ),
    "mesh.primitive_plane_add": primitive(
        "Plane", {"size"},
        lambda work, asked, uvs: bmesh.ops.create_grid(work, x_segments=1, y_segments=1, size=asked.get("size", 2.0) / 2, calc_uvs=uvs),
        scales=False,
    ),
    "mesh.primitive_grid_add": primitive(
        "Grid", {"size", "x_subdivisions", "y_subdivisions"},
        lambda work, asked, uvs: bmesh.ops.create_grid(
            work, x_segments=asked.get("x_subdivisions", 10), y_segments=asked.get("y_subdivisions", 10),
            size=asked.get("size", 2.0) / 2, calc_uvs=uvs,
        ),
        scales=False,
    ),
    "mesh.primitive_circle_add": primitive(
        "Circle", {"vertices", "radius", "fill_type"},
        lambda work, asked, uvs: bmesh.ops.create_circle(
            work, segments=asked.get("vertices", 32), radius=asked.get("radius", 1.0), cap_ends=filled(asked, "fill_type", "NOTHING")[0],
            cap_tris=filled(asked, "fill_type", "NOTHING")[1], calc_uvs=uvs,
        ),
        scales=False,
    ),
    "mesh.primitive_cylinder_add": primitive(
        "Cylinder", {"vertices", "radius", "depth", "end_fill_type"},
        lambda work, asked, uvs: cylinder(work, asked, uvs, asked.get("radius", 1.0), asked.get("radius", 1.0)),
    ),
    "mesh.primitive_cone_add": primitive(
        "Cone", {"vertices", "radius1", "radius2", "depth", "end_fill_type"},
        lambda work, asked, uvs: cylinder(work, asked, uvs, asked.get("radius1", 1.0), asked.get("radius2", 0.0)),
    ),
    "mesh.primitive_uv_sphere_add": primitive(
        "Sphere", {"segments", "ring_count", "radius"},
        lambda work, asked, uvs: bmesh.ops.create_uvsphere(
            work, u_segments=asked.get("segments", 32), v_segments=asked.get("ring_count", 16), radius=asked.get("radius", 1.0), calc_uvs=uvs
        ),
    ),
    "mesh.primitive_ico_sphere_add": primitive(
        "Icosphere", {"subdivisions", "radius"},
        lambda work, asked, uvs: bmesh.ops.create_icosphere(
            work, subdivisions=asked.get("subdivisions", 2), radius=asked.get("radius", 1.0), calc_uvs=uvs
        ),
    ),
    "mesh.primitive_torus_add": torus,
    "object.light_add": light_add,
    "object.camera_add": camera_add,
    "object.empty_add": empty_add,
    "object.shade_smooth": shade(True),
    "object.shade_flat": shade(False),
    "object.transform_apply": transform_apply,
    "object.select_all": select_all,
    "object.modifier_add": modifier_add,
}


class Operator:
    """One operator as a script calls it: its replacement where that takes the call, else the real one, timed either way."""

    def __init__(self, real: object, name: str, stand_in: "Operators") -> None:
        self.real, self.name, self.stand_in = real, name, stand_in

    def __call__(self, *args: object, **asked: object) -> object:
        """Run the call, as a held or replaced operator where there is one."""
        stand_in = self.stand_in
        began = time.monotonic()
        stand_in.ledger.running = self.name
        replaced = stand_in.replacements.get(self.name)
        result: object = PASS
        if replaced is not None:
            stand_in.maker.refresh()
            result = replaced(stand_in.maker, args, asked)
        if result is PASS:
            result = self.real(*args, **asked)
        stand_in.ledger.note(self.name, time.monotonic() - began)
        stand_in.ledger.running = ""
        return result

    def __getattr__(self, key: str) -> object:
        return getattr(self.real, key)


class Module:
    """One module of `bpy.ops` (`mesh`, `object`), its operators wrapped."""

    def __init__(self, real: object, name: str, stand_in: "Operators") -> None:
        self.real, self.name, self.stand_in = real, name, stand_in

    def __getattr__(self, key: str) -> Operator:
        return Operator(getattr(self.real, key), f"{self.name}.{key}", self.stand_in)

    def __dir__(self) -> list[str]:
        return dir(self.real)


class Operators:
    """What stands in for `bpy.ops` while a script runs.

    `replacements` are `REPLACEMENTS` and what the caller adds to them, under
    the same signature.
    """

    def __init__(self, real: object, ledger: Ledger, replacements: dict[str, Callable]) -> None:
        self.real, self.ledger, self.replacements, self.maker = real, ledger, replacements, Maker()

    def __getattr__(self, key: str) -> Module:
        return Module(getattr(self.real, key), key, self)

    def __dir__(self) -> list[str]:
        return dir(self.real)


@contextlib.contextmanager
def swapped(ledger: Ledger, replacements: dict[str, Callable] | None = None, fast: bool = True) -> Iterator[None]:
    """Have `bpy.ops` be the stand-in while the block runs, and the real one after, whatever ends it.

    Without `fast`, every operator but the caller's own `replacements` is the real one, only timed.
    """
    real = bpy.ops
    bpy.ops = Operators(real, ledger, {**(REPLACEMENTS if fast else {}), **(replacements or {})})
    try:
        yield
    finally:
        bpy.ops = real
