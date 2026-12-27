# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The things a posed figure uses: a seat it is set on, what it holds, and the cloth that has to clear them.

A **thing** is a file (`.blend`, `.glb`), taken whole, or the parts of the
figure's own file that bear its name or lie in a group of that name; either way
it becomes one mesh. Kit models face -Y and stand on the floor, and so should a
thing: its front is turned to the figure's.

A **seat** is found by its largest level surface at a height to sit on. The
figure is solved onto it (`body_pose`), and the seat is moved under the hips.

A **held thing** is held one of these ways (`way`), by the pose's name, else by
its own: `both` (a hand at each side), `read` (both hands, its page turned to
the eyes), `play` (across the body, one hand on the neck and one on the
strings), `drink`, `shield` (before the left arm), or `one` (in one hand,
upright). Where the hand takes it is a part of the thing named `Grip` or
`Handle`, else near the lower end of a long thing, else its middle.

**Cloth** shaped by `drape` is pushed out of the body and the seat, each point
kept at least as far outside every large part as it was at rest.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import auto_rig
import convert_kit
import drape
import figure_parts

# The parts of a thing that say where a hand takes it
GRIPS = ("grip", "handle")
# What a thing's name says of how it is held
WAYS = {
    "read": "book tome scroll newspaper letter map tablet magazine",
    "play": "guitar lute banjo ukulele bass",
    "drink": "cup mug glass goblet bottle teacup",
    "shield": "shield buckler",
    "one": "sword staff wand hammer axe torch lantern knife dagger spear bow umbrella flower fan sceptre scepter club flag phone",
}
HANDS = {"L": "left", "R": "right"}
# The least share of a seat's height and the most that a level surface lies at to be sat on
SEAT_BAND = (0.06, 0.75)
# How far cloth is kept outside the body and seat, how deep inside one still counts, and how large a part it is kept out of, as shares of the figure's height
CLEAR, DEEP, LARGE = 0.006, 0.15, 0.12
# The cloth's own thickness over a thigh, as a share of the height
THICK = 0.012


class Missing(ValueError):
    """A thing that cannot be found or used, as a sentence."""


@dataclass
class Thing:
    """A thing to use: one mesh object, where its grip is in its own space, and what it is called."""

    name: str
    object: bpy.types.Object
    grip: np.ndarray | None
    way: str = ""
    hand: str = ""

    def points(self) -> np.ndarray:
        """Its vertices in its own space."""
        out = np.empty(len(self.object.data.vertices) * 3)
        self.object.data.vertices.foreach_get("co", out)
        return out.reshape(-1, 3)

    def box(self) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and highest corner of it, in its own space."""
        points = self.points()
        return points.min(axis=0), points.max(axis=0)


def joined_mesh(name: str, objects: list[bpy.types.Object]) -> tuple[bpy.types.Object, np.ndarray | None]:
    """One mesh of what `objects` render as, in the world, and the middle of its grip parts."""
    graph = bpy.context.evaluated_depsgraph_get()
    work = bmesh.new()
    materials: list = []
    grips = []
    for thing in objects:
        mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), depsgraph=graph)
        mesh.transform(thing.matrix_world)
        if thing.matrix_world.determinant() < 0:
            mesh.flip_normals()
        used = [slot.material for slot in thing.material_slots] or [None]
        for material in used:
            if material not in materials:
                materials.append(material)
        for face in mesh.polygons:
            face.material_index = materials.index(used[min(face.material_index, len(used) - 1)])
        if figure_parts.words_of(thing.name) & set(GRIPS):
            grips += [tuple(vertex.co) for vertex in mesh.vertices]
        work.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    if not work.verts:
        raise Missing(f"{name} shows nothing to use.")
    out = bpy.data.meshes.new(name)
    work.to_mesh(out)
    work.free()
    for material in materials:
        out.materials.append(material)
    thing = bpy.data.objects.new(name, out)
    return thing, np.mean(np.array(grips), axis=0) if grips else None


def named_parts(spec: str) -> list[bpy.types.Object]:
    """The parts of the open file called `spec`, or lying in a group called so."""
    wanted = spec.strip().lower()

    def stem(name: str) -> str:
        return name.split(".")[0].rstrip("0123456789 ").lower()

    out = []
    for thing in bpy.context.scene.objects:
        groups = {stem(holder.name) for holder in thing.users_collection}
        if thing.type in auto_rig.SHAPED and not thing.hide_render and (stem(thing.name) == wanted or thing.name.lower() == wanted or wanted in groups):
            out.append(thing)
    return out


def appended(path: str) -> list[bpy.types.Object]:
    """Every object of a file but its studio's, linked into the open scene."""
    scene = bpy.context.scene
    if path.lower().endswith(".blend"):
        with bpy.data.libraries.load(os.path.abspath(path)) as (source, target):
            target.collections = [name for name in source.collections if name.split(".")[0] not in auto_rig.ASIDE]
        holder = bpy.data.collections.new("Brought")
        scene.collection.children.link(holder)
        for collection in target.collections:
            if not any(collection.name in other.children for other in target.collections):
                holder.children.link(collection)
        came = list(holder.all_objects)
    else:
        before = set(bpy.data.objects)
        convert_kit.bring(path)
        came = [thing for thing in bpy.data.objects if thing not in before]
    bpy.context.view_layer.update()
    return came


def bring(spec: str) -> Thing:
    """A thing out of its file, or out of the open file's own parts, as one mesh taken out of the scene.

    `spec` is a file or a part's name, with `:left`, `:right`, or `:both` after it to say the hand.

    Raises:
        Missing: where there is no such file or part.
    """
    name, _, hand = spec.partition(":")
    if hand and hand not in ("left", "right", "both"):
        raise Missing(f"A hand is left, right, or both, as in sword.blend:right, not {hand!r}.")
    path = Path(name)
    if path.suffix.lower() in (".blend", ".glb", ".gltf", ".fbx", ".obj"):
        if not path.is_file():
            raise Missing(f"There is no file at {name}.")
        came = appended(str(path))
        shown = [thing for thing in came if thing.type in auto_rig.SHAPED and not thing.hide_render]
        made, grip = joined_mesh(path.stem, shown)
        for thing in came:
            bpy.data.objects.remove(thing)
        called = path.stem
    else:
        found = named_parts(name)
        if not found:
            raise Missing(f"The file has no part or group called {name!r}: name one of its parts, or give the thing's own file.")
        made, grip = joined_mesh(name, found)
        for thing in found:
            bpy.data.objects.remove(thing)
        called = name
    bpy.context.view_layer.update()
    return Thing(called, made, grip, hand="" if hand == "both" else {"left": "L", "right": "R"}.get(hand, ""), way="both" if hand == "both" else "")


def show(thing: Thing) -> None:
    """Put a thing back into the scene."""
    bpy.context.scene.collection.objects.link(thing.object)
    bpy.context.view_layer.update()


def turned(forward: np.ndarray) -> np.ndarray:
    """The rotation that brings a thing's front (-Y) to the figure's."""
    ahead = np.array([forward[0], forward[1], 0.0])
    ahead /= max(float(np.linalg.norm(ahead)), 1e-9)
    left = np.cross((0.0, 0.0, 1.0), ahead)
    return np.stack([left, -ahead, (0.0, 0.0, 1.0)], axis=1)


def place(thing: Thing, rotation: np.ndarray, anchor: np.ndarray, at: np.ndarray) -> Matrix:
    """The matrix that turns a thing by `rotation` and brings its point `anchor` to `at`."""
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = at - rotation @ anchor
    return Matrix(matrix.tolist())


def seat_top(thing: Thing, height: float) -> tuple[float, np.ndarray, np.ndarray]:
    """A seat's top above its own floor, and the middle and size across of that surface; `height` is the figure's."""
    mesh = thing.object.data
    low = thing.box()[0][2]
    bins: dict[int, list] = {}
    points = thing.points()
    for face in mesh.polygons:
        if face.normal.z > 0.85 and SEAT_BAND[0] * height < face.center.z - low < SEAT_BAND[1] * height:
            bins.setdefault(round((face.center.z - low) / (0.02 * height)), []).append(face)
    if not bins:
        raise Missing(f"{thing.name} has no level surface to sit on between {SEAT_BAND[0] * height:.2f} and {SEAT_BAND[1] * height:.2f} m.")
    faces = max(bins.values(), key=lambda held: sum(face.area for face in held))
    top = float(np.average([face.center.z for face in faces], weights=[face.area for face in faces])) - low
    spots = points[sorted({vertex for face in faces for vertex in face.vertices})]
    size = np.ptp(spots, axis=0)
    return top, (spots.min(axis=0) + spots.max(axis=0)) / 2, size


def way_of(thing: Thing, pose: str, height: float) -> str:
    """How a thing is held: as the pose says, else by its name, else by its width."""
    if thing.way:
        return thing.way
    if pose in ("read", "play", "drink"):
        kind = next((way for way, words in WAYS.items() if figure_parts.words_of(thing.name) & set(words.split())), None)
        if kind in (None, pose):
            return pose
    words = figure_parts.words_of(thing.name)
    named = next((way for way, listed in WAYS.items() if words & set(listed.split())), None)
    if named:
        return "both" if named == "read" and pose in ("hold", "carry") else named
    low, high = thing.box()
    return "both" if high[0] - low[0] > 0.2 * height or pose in ("hold", "carry") else "one"


def grip_of(thing: Thing) -> np.ndarray:
    """Where one hand takes a thing, in its own space."""
    if thing.grip is not None:
        return thing.grip
    low, high = thing.box()
    size = high - low
    middle = (low + high) / 2
    if size[2] > 2.5 * max(size[0], size[1]):
        middle[2] = low[2] + 0.12 * size[2]
    return middle


@dataclass
class Seated:
    """A seat under the figure, for cloth to lie on: its points and faces in the world, and its top and that surface's reach."""

    points: np.ndarray
    faces: list
    top: float
    low: np.ndarray
    high: np.ndarray


def seated(thing: Thing, matrix: Matrix, height: float) -> Seated:
    """A placed seat as cloth meets it; `height` is the figure's."""
    turn = np.array(matrix)
    points = thing.points() @ turn[:3, :3].T + turn[:3, 3]
    top, middle, size = seat_top(thing, height)
    top += thing.box()[0][2]
    corners = np.array([(middle[0] + x * size[0] / 2, middle[1] + y * size[1] / 2, top) for x in (-1, 1) for y in (-1, 1)]) @ turn[:3, :3].T + turn[:3, 3]
    return Seated(points, [list(face.vertices) for face in thing.object.data.polygons], float(corners[0, 2]),
                  corners[:, :2].min(axis=0), corners[:, :2].max(axis=0))


class Cloth:
    """The draped parts of a figure, shaped for one pose at a time and kept out of the body and the seat."""

    def __init__(self, read: auto_rig.Read, arm: bpy.types.Object, meshes: list[bpy.types.Object]) -> None:
        self.read, self.arm, self.meshes = read, arm, meshes
        self.body = read.body
        whole = read.whole
        self.size = whole.height
        self.pieces = []
        for number, piece in enumerate(whole.pieces):
            if number not in whole.loose and np.ptp(whole.rest[piece], axis=0).max() > LARGE * self.size:
                self.pieces.append((piece, self.local_faces(piece, whole.faces[number])))
        self.margins = []
        for _, kind, rest in read.draped:
            self.margins.append([self.depths(BVHTree.FromPolygons(whole.rest[piece].tolist(), faces), rest, whole.rest[piece])
                                 for piece, faces in self.pieces])
            if kind == "skirt":
                # A leg or a hip that came through below the waist at rest is covered too; a waist sunk into the trunk stays
                under = rest[:, 2] < rest[:, 2].max() - 0.03 * self.size
                for keep in self.margins[-1]:
                    keep[under] = CLEAR * self.size
        self.radius = self.thigh_radius()

    def local_faces(self, piece: np.ndarray, faces: list) -> list:
        """A piece's faces numbered within the piece."""
        at = {int(vertex): number for number, vertex in enumerate(piece)}
        return [[at[vertex] for vertex in face] for face in faces]

    def thigh_radius(self) -> float:
        """A thigh's radius at rest with the cloth on it."""
        rest = self.read.whole.rest
        spots = np.concatenate([rest[piece] for piece, _ in self.pieces]) if self.pieces else rest
        found = []
        for side in "LR":
            head, tail = self.body.bones[f"thigh.{side}"]
            middle = (head + tail) / 2
            ring = spots[np.abs(spots[:, 2] - middle[2]) < 0.03 * self.size]
            apart = float((middle - (self.body.head("thigh.L") + self.body.head("thigh.R")) / 2) @ self.body.left)
            # This leg's side of the figure alone
            ring = ring[((ring - middle) @ self.body.left) * apart > -abs(apart)]
            away = np.linalg.norm(ring[:, :2] - middle[:2], axis=1)
            found += list(away[away < min(0.1 * self.size, 2 * abs(apart))])
        return (float(np.quantile(found, 0.6)) if found else 0.05 * self.size) + THICK * self.size

    def depths(self, tree: BVHTree, points: np.ndarray, within: np.ndarray) -> np.ndarray:
        """For each point, how far it is to be kept outside a closed surface: its own distance at rest where that is less than `CLEAR`."""
        keep = np.full(len(points), CLEAR * self.size)
        low, high = within.min(axis=0) - keep[0], within.max(axis=0) + keep[0]
        for number in np.flatnonzero(((points > low) & (points < high)).all(axis=1)):
            hit, normal, _, _ = tree.find_nearest(Vector(points[number]))
            if hit is not None:
                keep[number] = min(keep[number], float((Vector(points[number]) - hit).dot(normal)))
        return keep

    def turns(self) -> dict[str, np.ndarray]:
        """Each bone's turn from rest as the armature now stands, in the world."""
        world = np.array(self.arm.matrix_world)
        back = np.linalg.inv(world)
        return {bone.name: world @ np.array(bone.matrix) @ np.linalg.inv(np.array(bone.bone.matrix_local)) @ back for bone in self.arm.pose.bones}

    def pushed(self, points: np.ndarray, tree: BVHTree, within: np.ndarray, keep: np.ndarray) -> None:
        """Move the points that are nearer inside a surface than they may be out to where they may."""
        reach = CLEAR * self.size
        low, high = within.min(axis=0) - reach, within.max(axis=0) + reach
        for number in np.flatnonzero(((points > low) & (points < high)).all(axis=1)):
            point = Vector(points[number])
            hit, normal, _, distance = tree.find_nearest(point)
            if hit is None or distance > DEEP * self.size:
                continue
            apart = float((point - hit).dot(normal))
            if apart < keep[number]:
                # The deeper a point was, the nearer the surface it lands, so two layers of cloth keep their order
                deeper = min((float(keep[number]) - apart) / (DEEP * self.size), 1.0)
                points[number] = hit + normal * float(keep[number]) * (1.0 - 0.5 * deeper if keep[number] > 0 else 1.0)

    def grounded(self, points: np.ndarray, rest: np.ndarray, floor: float) -> None:
        """Lay what came down to the floor on it, the lower of two layers still under the higher."""
        soft = 2 * CLEAR * self.size
        low = (points[:, 2] < floor + soft) & (points[:, 2] < rest[:, 2] - 1e-6)
        points[low, 2] = floor + soft * np.exp((points[low, 2] - floor - soft) / soft)

    def shaped(self, posed: np.ndarray, wind: float, seat: Seated | None, floor: float) -> list[np.ndarray]:
        """Every draped part's points for the pose the armature holds. `posed` are the figure's points in it."""
        turns = self.turns()
        trees = [(BVHTree.FromPolygons(posed[piece].tolist(), faces), posed[piece]) for piece, faces in self.pieces]
        if seat is not None:
            trees_seat = (BVHTree.FromPolygons(seat.points.tolist(), seat.faces), seat.points)
        out = []
        for (thing, kind, rest), margins in zip(self.read.draped, self.margins):
            edges = np.zeros(2 * len(thing.data.edges), np.int32)
            thing.data.edges.foreach_get("vertices", edges)
            edges = edges.reshape(-1, 2)
            points = drape.posed(kind, rest, self.body, turns, self.radius, wind)
            base = points.copy()
            for smoothing in (True, True, False):
                self.grounded(points, rest, floor)
                if seat is not None:
                    # What would be under the seat's top lies on it, straight up, so that a layer of cloth stays whole
                    under = ((points[:, :2] > seat.low) & (points[:, :2] < seat.high)).all(axis=1) & (points[:, 2] < seat.top + CLEAR * self.size)
                    points[under, 2] = seat.top + CLEAR * self.size * np.exp(np.minimum(points[under, 2] - seat.top, 0.0) / (8 * CLEAR * self.size))
                for (tree, within), keep in zip(trees, margins):
                    self.pushed(points, tree, within, keep)
                if seat is not None:
                    # All but what was just laid on the top, which a nearest face could carry back under it
                    held = points[~under]
                    self.pushed(held, *trees_seat, np.full(len(held), 2 * CLEAR * self.size))
                    points[~under] = held
                if smoothing:
                    smoothed(points, edges, np.linalg.norm(points - base, axis=1) > CLEAR * self.size)
            out.append(points)
        return out

    def covered(self, marks: dict[str, np.ndarray], shapes: list[np.ndarray]) -> dict[str, np.ndarray]:
        """The hands a skirt's shape covers, each with where its wrist has to be to lie on the cloth instead.

        A hand is covered where cloth lies between it and open air, looking away from the nearest of the trunk and legs.
        """
        trees = [BVHTree.FromPolygons(points.tolist(), [list(face.vertices) for face in thing.data.polygons])
                 for (thing, kind, _), points in zip(self.read.draped, shapes) if kind == "skirt"]
        bones = [(marks[a], marks[b]) for a, b in (("pelvis", "neck"), ("hip.L", "knee.L"), ("hip.R", "knee.R"),
                                                    ("knee.L", "ankle.L"), ("knee.R", "ankle.R"))]
        margin, out = 0.025 * self.size, {}
        for side in "LR":
            shift = np.zeros(3)
            for spot in ((marks[f"wrist.{side}"] + marks[f"hand.{side}"]) / 2, marks[f"hand.{side}"]):
                near = min((segment_point(spot, a, b) for a, b in bones), key=lambda one: float(np.linalg.norm(spot - one)))
                away = unit(spot - near)
                far = 0.0
                for tree in trees:
                    gone = 0.0
                    for _ in range(8):
                        hit = tree.ray_cast(Vector(spot + away * (gone - margin)), Vector(away), 0.25 * self.size)
                        if hit[0] is None:
                            break
                        gone += float(hit[3]) + 1e-4
                        far = max(far, gone)
                if far > np.linalg.norm(shift):
                    shift = away * far
            if np.any(shift):
                out[side] = marks[f"wrist.{side}"] + shift
        return out

    def wear(self, shapes: list[np.ndarray], key: str = "") -> None:
        """Write the shapes into the parts, or into a shape key named `key` for each."""
        for (thing, _, rest), points in zip(self.read.draped, shapes):
            flat = points.astype(np.float32).ravel()
            if not key:
                thing.data.vertices.foreach_set("co", flat)
                thing.data.update()
                continue
            if thing.data.shape_keys is None:
                thing.shape_key_add(name="rest", from_mix=False).data.foreach_set("co", rest.astype(np.float32).ravel())
            thing.shape_key_add(name=key, from_mix=False).data.foreach_set("co", flat)


def smoothed(points: np.ndarray, edges: np.ndarray, pushed: np.ndarray, rounds: int = 6) -> None:
    """Even out the cloth that was pushed, and two edges around it, so that no single point stands out of the rest."""
    region = pushed.copy()
    for _ in range(2):
        near = region[edges].any(axis=1)
        region[edges[near].ravel()] = True
    ends = np.concatenate([edges, edges[:, ::-1]])
    count = np.bincount(ends[:, 0], minlength=len(points))
    region &= count > 0
    for _ in range(rounds):
        mean = np.stack([np.bincount(ends[:, 0], points[ends[:, 1], axis], minlength=len(points)) for axis in range(3)], axis=1)
        points[region] = 0.5 * points[region] + 0.5 * mean[region] / count[region, None]


def segment_point(point: np.ndarray, head: np.ndarray, tail: np.ndarray) -> np.ndarray:
    """The point of a segment nearest to a point."""
    along = tail - head
    share = float(np.clip((point - head) @ along / max(float(along @ along), 1e-12), 0.0, 1.0))
    return head + along * share


def unit(vector: np.ndarray) -> np.ndarray:
    """A vector of length one."""
    return vector / max(float(np.linalg.norm(vector)), 1e-9)


class Holding:
    """The things a figure holds: which hand takes which, where the hands go, and where each thing ends up.

    `marks` gives a pose's landmarks in the world by name (`hand.L`), and `forward` and `left` the figure's own
    directions there; `height` is its height and `arm` the length of one arm, in meters.
    """

    def __init__(self, things: list[Thing], pose: str, forward: np.ndarray, left: np.ndarray, height: float, arm: float) -> None:
        self.forward, self.left, self.height, self.arm = forward, left, height, arm
        self.up = np.array([0.0, 0.0, 1.0])
        self.held: list[tuple[Thing, str, str]] = []
        free = ["R", "L"]
        for thing in sorted(things, key=lambda one: one.hand == ""):
            way = way_of(thing, pose, height)
            if way in ("both", "read", "play"):
                hands, free = "LR", []
            else:
                first = thing.hand or ("L" if way == "shield" and "L" in free else (free[0] if free else ""))
                if not first:
                    raise Missing(f"There is no hand left for {thing.name}: two things take both hands.")
                hands, free = first, [side for side in free if side != first]
            self.held.append((thing, way, hands))

    def ways(self) -> set[str]:
        """The ways things are held."""
        return {way for _, way, _ in self.held}

    def hands(self, marks: dict[str, np.ndarray]) -> dict[str, dict]:
        """What each hand that takes a thing is asked, as the pose's hand tables; `point` is a place in the world."""
        out: dict[str, dict] = {}
        half = 0.5 * float(np.linalg.norm(marks["shoulder.L"] - marks["shoulder.R"]))
        for thing, way, hands in self.held:
            low, high = thing.box()
            size = high - low
            if way in ("both", "read"):
                aside = max(-0.3, (0.46 * size[0] - half) / self.arm)
                for side in hands:
                    out[side] = {"at": [aside, 0.55, -0.45 if way == "read" else -0.42], "palm": "up" if way == "read" else "in", "shape": "hold"}
            elif way == "play":
                body, neck, _ = self.across(thing, marks)
                out["R"] = {"point": body + self.forward * (size[1] / 2 + 0.02 * self.height) - self.left * 0.03 * self.height + self.up * 0.035 * self.height,
                            "elbow": "out back up", "palm": "back", "shape": "relaxed"}
                out["L"] = {"point": neck - self.up * 0.04 * self.height + self.forward * 0.015 * self.height,
                            "elbow": "down out", "palm": "up", "shape": "hold"}
            elif way == "drink":
                out[hands] = {"to": "chin", "elbow": "down out", "shape": "hold"}
            elif way == "shield":
                out[hands] = {"at": [-0.1, 0.52, -0.48], "elbow": "down out", "palm": "in", "shape": "fist"}
            else:
                out[hands] = {"at": [0.22, 0.45, -0.55], "elbow": "down back", "palm": "in", "shape": "grip"}
        return out

    def across(self, thing: Thing, marks: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Where an instrument lies across the body: the middle of its sounding end, the neck's fret hand, and its rotation."""
        low, high = thing.box()
        size = high - low
        up_neck = unit(self.left * math.cos(math.radians(28)) + self.up * math.sin(math.radians(28)))
        front = -self.forward
        rotation = np.stack([np.cross(front, up_neck), front, up_neck], axis=1)
        body = marks["pelvis"] + self.up * 0.07 * self.height - self.left * 0.08 * self.height + self.forward * (0.1 * self.height + size[1] / 2)
        return body, body + up_neck * 0.48 * size[2], rotation

    def anchored(self, thing: Thing, part: float) -> np.ndarray:
        """The point of a thing's middle that lies `part` of the way up it, in its own space."""
        low, high = thing.box()
        anchor = (low + high) / 2
        anchor[2] = low[2] + part * (high[2] - low[2])
        return anchor

    def places(self, marks: dict[str, np.ndarray]) -> list[tuple[Thing, str, str, Matrix]]:
        """Where each held thing is for the posed hands: (thing, way, hands, its matrix)."""
        out = []
        ahead = turned(self.forward)
        for thing, way, hands in self.held:
            palms = [(marks[f"wrist.{side}"] + marks[f"hand.{side}"]) / 2 for side in hands]
            palm = np.mean(palms, axis=0)
            low, high = thing.box()
            size = high - low
            middle = (low + high) / 2
            if way == "both":
                matrix = place(thing, ahead, middle, palm + self.forward * 0.01 * self.height)
            elif way == "read":
                eye = marks["nose"] + self.up * 0.02 * self.height
                normal = unit(eye - palm)
                top = unit(self.up - normal * float(self.up @ normal))
                flat = size[2] <= size[1]
                second, third = (-top, normal) if flat else (-normal, top)
                rotation = np.stack([np.cross(second, third), second, third], axis=1)
                tall = size[1] if flat else size[2]
                matrix = place(thing, rotation, middle, palm + top * 0.28 * tall + normal * 0.012 * self.height)
            elif way == "play":
                body, _, rotation = self.across(thing, marks)
                matrix = place(thing, rotation, self.anchored(thing, 0.22), body)
            elif way == "drink":
                up = unit(self.up - self.forward * 0.7)
                front = unit(-self.forward - up * float(-self.forward @ up))
                rotation = np.stack([np.cross(front, up), front, up], axis=1)
                matrix = place(thing, rotation, grip_of(thing), palm)
            elif way == "shield":
                back = middle.copy()
                back[1] = high[1]
                matrix = place(thing, ahead, thing.grip if thing.grip is not None else back, palm + self.forward * 0.015 * self.height)
            else:
                up = unit(self.up + self.forward * 0.22)
                front = unit(-self.forward - up * float(-self.forward @ up))
                rotation = np.stack([np.cross(front, up), front, up], axis=1)
                matrix = place(thing, rotation, grip_of(thing), palm)
            out.append((thing, way, hands, matrix))
        return out
