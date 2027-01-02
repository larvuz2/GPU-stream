# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One script run twice in a real Blender, with its operators and with `fast_ops`, makes the same scene.

Blender runs this file (`test_fast_ops.py` starts it): it compares every
object's transform, data, selection, and collection, and every mesh's
vertices, edges, faces, UVs, and attributes as sets, since a UV sphere's own
element order differs between two runs of the operator. It prints the number
of objects and each difference.
"""

from __future__ import annotations

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fast_ops  # noqa: E402

# What a script does with the operators that have a replacement, and with what a replacement leaves alone
SCRIPT = '''
import bpy, math
o = bpy.ops
def c(): return bpy.context.object
o.mesh.primitive_cube_add(size=1.5, location=(1,2,3), rotation=(0.3,0.2,7.0), scale=(1,2,3))
c().name = "body"
o.mesh.primitive_cube_add()
o.mesh.primitive_plane_add(size=4, location=(0,0,-1))
o.mesh.primitive_cylinder_add(radius=0.5, depth=3, vertices=20, location=(3,0,0), rotation=(math.pi/2,0,0))
o.mesh.primitive_cylinder_add(end_fill_type='TRIFAN')
o.mesh.primitive_cylinder_add(end_fill_type='NOTHING')
o.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=2, location=(5,0,0))
o.object.shade_smooth()
o.mesh.primitive_uv_sphere_add()
o.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.7)
o.mesh.primitive_cone_add(radius1=2, radius2=0.5, depth=4, vertices=9)
o.mesh.primitive_cone_add()
o.mesh.primitive_torus_add(major_radius=2, minor_radius=0.3, major_segments=20, minor_segments=8, location=(0,5,0))
o.object.shade_smooth()
o.object.shade_flat()
o.mesh.primitive_torus_add()
o.mesh.primitive_circle_add(vertices=12, radius=2)
o.mesh.primitive_circle_add(fill_type='NGON')
o.mesh.primitive_circle_add(fill_type='TRIFAN')
o.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=3, size=5)
o.mesh.primitive_grid_add()
o.object.light_add(type='SUN', location=(0,0,9))
o.object.light_add(type='POINT', radius=0.4)
o.object.light_add(type='POINT')
o.object.light_add(type='AREA', radius=3)
o.object.light_add(type='AREA')
o.object.light_add(type='SPOT')
o.object.camera_add(location=(7,-7,5), rotation=(1.1,0,0.8))
bpy.context.scene.camera = c()
o.object.empty_add(type='ARROWS', radius=2, location=(1,1,1))
e = c(); e.location = (4,4,4)
o.mesh.primitive_cube_add(location=(6,6,6))
k = c(); k.parent = e; k.matrix_parent_inverse = e.matrix_world.inverted()
o.mesh.primitive_cube_add(size=2, scale=(2,1,0.5), rotation=(0.1,0.4,0.2), location=(9,0,0))
o.object.transform_apply(location=False, rotation=True, scale=True)
o.mesh.primitive_cube_add(scale=(3,1,1), location=(9,9,0))
o.object.transform_apply()
o.mesh.primitive_cylinder_add(scale=(1,1,4))
o.object.transform_apply(location=False, rotation=False, scale=True)
o.object.modifier_add(type='BEVEL'); c().modifiers["Bevel"].width = 0.1
o.object.modifier_add(type='SUBSURF')
o.object.modifier_add(type='MIRROR')
o.object.select_all(action='DESELECT')
bpy.data.objects["body"].select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["body"]
o.object.shade_smooth()
c()["x"] = bpy.context.active_object.name + str(len(bpy.context.selected_objects))
o.mesh.primitive_cube_add(calc_uvs=False)
o.mesh.primitive_cube_add(enter_editmode=True); o.mesh.bevel(offset=0.1); o.object.mode_set(mode='OBJECT')
o.mesh.primitive_cube_add(); o.object.mode_set(mode='EDIT'); o.mesh.extrude_region_move(TRANSFORM_OT_translate={"value":(0,0,1)}); o.object.mode_set(mode='OBJECT')
o.mesh.primitive_monkey_add()
o.mesh.primitive_cylinder_add(scale=(1,2,3), location=(1,1,1), rotation=(0.5,0,0))
o.mesh.primitive_uv_sphere_add(scale=(1,1,3))
o.mesh.primitive_grid_add(scale=(2,3,1))
o.mesh.primitive_cone_add(scale=(2,1,1))
o.object.light_add(type='POINT', scale=(2,2,2))
o.object.empty_add(scale=(2,3,4))
o.object.camera_add(scale=(2,2,2))
o.mesh.primitive_cube_add(scale=(-1,1,1))
o.mesh.primitive_plane_add(scale=(2,3,1))
o.mesh.primitive_circle_add(scale=(2,3,1))
o.mesh.primitive_ico_sphere_add(scale=(1,2,3))
try:
    o.mesh.primitive_torus_add(scale=(1,1,2))
except Exception: pass
'''


def rounded(seq: object) -> list[float]:
    """Numbers to four places."""
    return [round(float(value), 4) for value in seq]

def state() -> dict:
    """Everything about the scene that a script could tell two builds of it apart by."""
    bpy.context.view_layer.update()
    out = {}
    for ob in bpy.data.objects:
        d = {"type": ob.type, "matrix": [rounded(r) for r in ob.matrix_world], "rot": rounded(ob.rotation_euler), "loc": rounded(ob.location), "scale": rounded(ob.scale),
             "data": ob.data.name if ob.data else None, "collections": [c.name for c in ob.users_collection], "selected": ob.select_get(),
             "mods": [(m.name, m.type, round(getattr(m, "width", 0), 4)) for m in ob.modifiers], "x": ob.get("x")}
        if ob.type == "MESH":
            me = ob.data
            co = [tuple(rounded(v.co)) for v in me.vertices]
            d["verts"] = sorted(co)
            uvs = [l.uv for l in me.uv_layers]
            def corners(p: bpy.types.MeshPolygon, me: bpy.types.Mesh = me, co: list = co, uvs: list = uvs) -> list:
                """A face's corners, from whichever comes first in order."""
                items = [(co[me.loops[i].vertex_index], me.vertices[me.loops[i].vertex_index].select, *(tuple(rounded(u[i].vector)) for u in uvs)) for i in p.loop_indices]
                return min(items[k:] + items[:k] for k in range(len(items)))
            d["faces"] = sorted((corners(p), p.use_smooth, p.select) for p in me.polygons)
            d["edges"] = sorted((tuple(sorted(co[i] for i in e.vertices)), e.select) for e in me.edges)
            d["layers"] = [l.name for l in me.uv_layers]
            d["attributes"] = sorted((a.name, a.domain) for a in me.attributes if not a.name.startswith(".uv_select"))
        if ob.type == "LIGHT":
            l = ob.data
            d["light"] = [l.type, round(l.energy, 3), round(getattr(l, "shadow_soft_size", 0), 3), round(getattr(l, "size", 0), 3), rounded(l.color), round(getattr(l, "angle", 0), 3), round(getattr(l, "spot_size", 0), 3)]
        if ob.type == "EMPTY": d["empty"] = [ob.empty_display_type, ob.empty_display_size]
        if ob.type == "CAMERA": d["camera"] = [ob.data.lens, ob.data.clip_start, ob.data.clip_end, ob.data.display_size]
        if ob.parent: d["parent"] = ob.parent.name
        out[ob.name] = d
    act = bpy.context.view_layer.objects.active
    out["__active"] = act.name if act else None
    return out

def run(fast: bool) -> dict:
    """The scene the script leaves, built in an empty one with the replacements or without."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with fast_ops.swapped(fast_ops.Ledger(), fast=fast):
        exec(compile(SCRIPT, "script.py", "exec"), {"__name__": "__main__"})
    return state()


def main() -> None:
    """Print what differs between the two scenes."""
    slow, fast = run(False), run(True)
    for name in sorted(set(slow) | set(fast)):
        if slow.get(name) != fast.get(name):
            print("DIFFERS", name, str(slow.get(name))[:300], "!=", str(fast.get(name))[:300])
    print("COMPARED", len(slow) - 1)


main()
