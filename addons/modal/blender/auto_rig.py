# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A skeleton and skin weights for a figure that has none, read from its shape.

**Read as it renders** (`realize`): every visible mesh, curve, and text, with
its modifiers and instances applied, becomes a plain mesh with its materials;
the studio's and any other floor is left out. This happens in memory, so only
the posed copy holds plain meshes.

**Joints.** Those the model's own script named come first, and nothing said is
guessed (`figure_parts`). Without them a biped of separate parts is read by its
parts, and one in a single piece by slices of its points: the crotch is the
lowest place its middle is filled, the hands the farthest or lowest points out
to each side. The asset kit's models face -Y; another file's toes say which way
it faces. Where a limb is built of separate pieces, its joints move to the seams
between them (`seamed`). A four-legged body's long axis is that of its largest
piece, its higher end the head, and its legs the four quarters of what touches
the floor.

**Binding** goes piece by piece, a piece being a connected run of faces. One
that runs along the bones of two or more segments, as a one-piece body or a
garment does, is skinned smoothly by Blender's heat diffusion, or by nearness
where that finds nothing. Every other piece is hard and follows one bone whole,
so a forearm stays rigid: a small one the bone of the piece it sits on, and
pieces held away from the body, such as wings, the bone they are rooted at.
A part named for what it is (`Sleeve`, `Beard`, `Belt`) follows only those bones.
Loose clothes, long hair, and beards are not skinned: `drape` shapes them for
each pose. Fingers and faces get no bones.
"""

from __future__ import annotations

from dataclasses import dataclass

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import drape
import figure_parts

# The longest edge of a part that drapes, as a share of the figure's height, and the most points it is cut into
REFINED, MOST_REFINED = 0.022, 12000

# How sharply a point's weight falls with distance from a bone, and how many bones it follows
FALLOFF, FOLLOWS = 6.0, 2
# Collections that hold no part of a figure: the asset kit's lights and floor, and its cutters
ASIDE = ("Studio", "Cutters")
SHAPED = ("MESH", "CURVE", "FONT", "SURFACE", "META")
# Shares of the figure's size. A piece is soft where it covers `COVERED` of the length of bones of two
# segments, counting points within `NEAR`; a piece under `SMALL` follows the piece it sits on; one whose
# points are mostly beyond `FAR` of every bone is held away from the body; `TOUCH` is how near pieces touch
NEAR, COVERED, SMALL, FAR, TOUCH = 0.09, 0.6, 0.08, 0.1, 0.02

Bones = list[tuple[str, str | None, np.ndarray, np.ndarray]]


class Unreadable(Exception):
    """A shape no skeleton can be read from, said as a sentence that ends in what to do."""


def realize() -> list[bpy.types.Object]:
    """Put a plain mesh in the place of everything that renders, and return those of the figure, floors left out."""
    scene = bpy.context.scene
    aside = {thing for holder in bpy.data.collections if holder.name.split(".")[0] in ASIDE for thing in holder.objects}
    graph = bpy.context.evaluated_depsgraph_get()
    found, originals, taken = [], set(), set()
    for instance in graph.object_instances:
        shown = instance.object
        original = shown.original
        if shown.type not in SHAPED or original in aside or original.hide_render or not instance.show_self:
            continue
        # A beveled curve or a text is listed both as itself and as the mesh it makes, in one place
        place = (original, tuple(round(value, 6) for row in instance.matrix_world for value in row))
        if place in taken:
            continue
        taken.add(place)
        mesh = bpy.data.meshes.new_from_object(shown, depsgraph=graph)
        if not len(mesh.vertices):
            bpy.data.meshes.remove(mesh)
            continue
        for number, slot in enumerate(original.material_slots):
            if slot.link == "OBJECT" and number < len(mesh.materials):
                mesh.materials[number] = slot.material
        world = instance.matrix_world.copy()
        mesh.transform(world)
        if world.determinant() < 0:
            mesh.flip_normals()
        originals.add(original)
        found.append((original.name, list(original.users_collection) or [scene.collection], mesh, original.get("asset_soft")))
    cutters = {thing for thing in aside if thing.type in SHAPED and thing.hide_render}
    for thing in originals | cutters:
        bpy.data.objects.remove(thing)
    made = []
    for name, holders, mesh, soft in found:
        thing = bpy.data.objects.new(name, mesh)
        thing["part"], thing["group"] = name, holders[0].name
        if soft is not None:
            thing["asset_soft"] = soft
        holders[0].objects.link(thing)
        made.append(thing)
    bpy.context.view_layer.update()
    if len(made) < 2:
        return made
    boxes = {thing: np.ptp(points_of([thing]), axis=0) for thing in made}
    tall = float(np.ptp(points_of(made)[:, 2]))

    def floor(thing: bpy.types.Object) -> bool:
        widest = max(box[:2].max() for other, box in boxes.items() if other != thing)
        return boxes[thing][2] < 0.01 * tall and boxes[thing][:2].max() > 1.5 * widest

    return [thing for thing in made if not floor(thing)]


def points_of(meshes: list[bpy.types.Object]) -> np.ndarray:
    """Every vertex of the meshes in the world."""
    out = []
    for thing in meshes:
        local = np.empty(len(thing.data.vertices) * 3)
        thing.data.vertices.foreach_get("co", local)
        world = np.array(thing.matrix_world)
        out.append(local.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    return np.concatenate(out) if out else np.empty((0, 3))


def root_of(above: list[int], one: int) -> int:
    """The vertex that stands for the piece `one` is in."""
    while above[one] != one:
        above[one] = above[above[one]]
        one = above[one]
    return one


def pieces_of(meshes: list[bpy.types.Object]) -> list[np.ndarray]:
    """The connected pieces of the meshes, as vertex numbers counted through them all; vertices at one place are one."""
    out, start = [], 0
    for thing in meshes:
        mesh = thing.data
        above = list(range(len(mesh.vertices)))
        placed: dict = {}
        pairs = [tuple(edge.vertices) for edge in mesh.edges]
        pairs += [(vertex.index, placed.setdefault(tuple(round(v, 5) for v in vertex.co), vertex.index)) for vertex in mesh.vertices]
        for a, b in pairs:
            above[root_of(above, a)] = root_of(above, b)
        held: dict[int, list[int]] = {}
        for number in range(len(mesh.vertices)):
            held.setdefault(root_of(above, number), []).append(start + number)
        out += [np.array(piece) for piece in held.values()]
        start += len(mesh.vertices)
    return out


def core_of(points: np.ndarray, pieces: list[np.ndarray]) -> np.ndarray:
    """The points of the piece with the biggest box: the trunk of a figure of many pieces, or all of a one-piece one."""
    return points[max(pieces, key=lambda piece: float(np.prod(np.ptp(points[piece], axis=0) + 1e-3)))]


def body_of(points: np.ndarray, core: np.ndarray) -> str:
    """`quadruped` where what stands near the floor is in four places well apart, else `humanoid`."""
    height = float(np.ptp(points[:, 2]))
    feet = points[points[:, 2] < points[:, 2].min() + 0.06 * height][:, :2]
    long = int(np.argmax(np.ptp(core[:, :2], axis=0)))
    length = float(np.ptp(core[:, long]))
    if length < 0.6 * height or len(feet) < 8:
        return "humanoid"
    middle = (feet.min(axis=0) + feet.max(axis=0)) / 2
    quarters = [feet[(feet[:, long] > middle[long]) == a] for a in (True, False)]
    both = all(len(q) and (q[:, 1 - long] > middle[1 - long]).any() and (q[:, 1 - long] < middle[1 - long]).any() for q in quarters)
    return "quadruped" if both and np.ptp(feet[:, long]) > 0.28 * length else "humanoid"


def near(points: np.ndarray, mask: np.ndarray, otherwise: np.ndarray) -> np.ndarray:
    """The middle of the points a mask picks, or `otherwise` where it picks none."""
    picked = points[mask]
    return (picked.min(axis=0) + picked.max(axis=0)) / 2 if len(picked) else otherwise


def humanoid_bones(points: np.ndarray) -> list[tuple[str, str | None, np.ndarray, np.ndarray]]:
    """`(name, parent, head, tail)` of a one-piece biped's bones, read from slices; it faces -Y."""
    low, high = points.min(axis=0), points.max(axis=0)
    height = float(high[2] - low[2])
    z = (points[:, 2] - low[2]) / height
    x0 = float(np.median(points[(z > 0.5) & (z < 0.75), 0]))
    x = points[:, 0] - x0

    def at(level: float, across: float = 0.0, side: int = 0) -> np.ndarray:
        band = np.abs(z - level) < 0.025
        band &= np.abs(x - across) < 0.07 * height
        if side:
            band &= x * side > 0
        found = near(points, band, np.array([x0 + across, (low[1] + high[1]) / 2, low[2] + level * height]))
        return np.array([found[0], found[1], low[2] + level * height])

    feet = z < 0.04
    crotch = next((level for level in np.arange(0.2, 0.62, 0.01) if ((np.abs(z - level) < 0.012) & (np.abs(x) < 0.012 * height)).any()), 0.47)
    hip_z = min(max(float(crotch) + 0.05, 0.42), 0.58)
    bones = []
    hips, waist, chest, neck, head = (at(level) for level in (hip_z, hip_z + 0.1, 0.71, 0.83, 0.87))
    top = np.array([head[0], head[1], low[2] + height])
    bones += [("hips", None, hips, waist), ("spine", "hips", waist, chest), ("chest", "spine", chest, neck), ("neck", "chest", neck, head), ("head", "neck", head, top)]
    for side, name in ((1, "L"), (-1, "R")):
        below = (x * side > 0) & (z > 0.15) & (z < 0.3)
        leg_x = float(np.median(x[below])) if below.any() else 0.06 * height * side
        hip, knee, ankle = at(hip_z, leg_x, side), at((hip_z + 0.055) / 2, leg_x, side), at(0.055, leg_x, side)
        foot = points[feet & (x * side > 0)]
        toe_y = float(foot[:, 1].min()) if len(foot) else float(ankle[1] - 0.1 * height)
        ball = np.array([ankle[0], ankle[1] + (toe_y - ankle[1]) * 0.7, low[2] + 0.02 * height])
        toe = np.array([ankle[0], toe_y, low[2] + 0.015 * height])
        out = x * side
        reach = float(out.max()) / height
        if reach > 0.26:
            hand = points[out > out.max() - 0.02 * height].mean(axis=0)
        else:
            arm = (out > 0.12 * height) & (z > 0.3) & (z < 0.75)
            if not arm.any():
                raise Unreadable("No arms can be told from the body: move the arms out from its sides into a T or A pose, save, and run pose again.")
            hand = points[arm & (z < z[arm].min() + 0.02)].mean(axis=0)
        shoulder = at(0.8, 0.1 * height * side, side)
        shoulder[0] = x0 + 0.11 * height * side
        wrist = shoulder + (hand - shoulder) * 0.83
        elbow = (shoulder + wrist) / 2
        # The joints sit in the middle of the arm's thickness, and the elbow a little behind it
        for joint in (elbow, wrist):
            here = np.linalg.norm(points[:, [0, 2]] - joint[[0, 2]], axis=1) < 0.03 * height
            if here.any():
                joint[1] = near(points, here, joint)[1]
        elbow[1] += 0.008 * height
        knee[1] -= 0.008 * height
        collar = np.array([x0 + 0.02 * height * side, shoulder[1], shoulder[2]])
        bones += [
            (f"shoulder.{name}", "chest", collar, shoulder), (f"upper_arm.{name}", f"shoulder.{name}", shoulder, elbow),
            (f"forearm.{name}", f"upper_arm.{name}", elbow, wrist), (f"hand.{name}", f"forearm.{name}", wrist, hand),
            (f"thigh.{name}", "hips", hip, knee), (f"shin.{name}", f"thigh.{name}", knee, ankle),
            (f"foot.{name}", f"shin.{name}", ankle, ball), (f"toe.{name}", f"foot.{name}", ball, toe),
        ]
    return bones


def quadruped_bones(points: np.ndarray, long: int, facing: float = 0.0) -> list[tuple[str, str | None, np.ndarray, np.ndarray]]:
    """`(name, parent, head, tail)` of a four-legged animal's bones in the world, its body running along axis `long`.

    `facing` is the way its head is along that axis where that is known, else its higher end is its head.
    What reaches out past its feet to the sides, such as wings, is not read as body.
    """
    wide = 1 - long
    floor = points[:, 2].min()
    down = points[points[:, 2] < floor + 0.06 * np.ptp(points[:, 2])]
    center = (down[:, wide].max() + down[:, wide].min()) / 2
    points = points[np.abs(points[:, wide] - center) <= 0.7 * np.ptp(down[:, wide]) + 1e-6]
    low, high = points.min(axis=0), points.max(axis=0)
    size = high - low
    middle = (low + high) / 2
    middle[wide] = center
    z = (points[:, 2] - low[2]) / size[2]
    ends = [points[(points[:, long] - middle[long]) * sign > 0.35 * size[long]] for sign in (1, -1)]
    ahead = facing or (1.0 if ends[0][:, 2].max() >= ends[1][:, 2].max() else -1.0)
    along = (points[:, long] - middle[long]) * ahead
    across = points[:, wide] - middle[wide]

    def place(forward: float, side: float, up: float) -> np.ndarray:
        out = np.zeros(3)
        out[long] = middle[long] + forward * ahead
        out[wide] = middle[wide] + side
        out[2] = low[2] + up * size[2]
        return out

    # Paws stand off the middle line, where a tail or a belly may also touch the floor
    feet = (z < 0.08) & (np.abs(across) > 0.25 * np.ptp(down[:, wide]) / 2)
    # The left of a body that faces `ahead` along the long axis
    forward_way = np.zeros(3)
    forward_way[long] = ahead
    left_way = np.cross((0, 0, 1), forward_way)
    left = float(np.sign(left_way[wide]))
    legs = {}
    for end, sign in (("front", 1), ("hind", -1)):
        for name, side in (("L", left), ("R", -left)):
            paw = points[feet & (along * sign > 0) & (across * side > 0)]
            if not len(paw):
                raise Unreadable("Four legs cannot be told apart: stand the animal with all four paws on the floor, well apart, save, and run pose again.")
            center = (paw.min(axis=0) + paw.max(axis=0)) / 2
            legs[end, name] = ((center[long] - middle[long]) * ahead, center[wide] - middle[wide])
    fore, hind = (float(np.mean([legs[end, s][0] for s in "LR"])) for end in ("front", "hind"))
    under = (np.abs(across) < 0.08 * size[wide]) & (np.abs(along - (fore + hind) / 2) < 0.08 * size[long])
    belly = float(z[under].min()) if under.any() else 0.4
    back = float(z[under].max()) if under.any() else 0.7
    spine_z = belly + 0.6 * (back - belly)
    rear, waist, front = place(hind, 0, spine_z), place((hind + fore) / 2, 0, spine_z), place(fore, 0, spine_z)
    nose_points = points[along > along.max() - 0.03 * size[long]]
    nose = nose_points.mean(axis=0)
    head_band = along > fore + 0.55 * (along.max() - fore)
    skull = near(points, head_band & (z > z[head_band].max() - 0.35) if head_band.any() else head_band, nose)
    skull = front + (skull - front) * 0.85
    tail_points = points[(along < along.min() + 0.05 * size[long])]
    tip = tail_points.mean(axis=0)
    bones = [("hips", None, rear, waist), ("chest", "hips", waist, front), ("neck", "chest", front, skull), ("head", "neck", skull, nose)]
    root = place(hind - 0.04 * size[long], 0, spine_z)
    bones += [("tail.1", "hips", root, (root + tip) / 2), ("tail.2", "tail.1", (root + tip) / 2, tip)]
    for (end, name), (forward, side) in legs.items():
        parent = "chest" if end == "front" else "hips"
        top = place(forward, side, (belly + back) / 2)
        bend = (-0.04 if end == "front" else 0.06) * size[long]
        knee = place(forward + bend, side, (belly + back) / 4 + 0.02)
        ankle = place(forward - (0 if end == "front" else 0.03 * size[long]), side, 0.09)
        toe = place(forward + 0.04 * size[long], side, 0.02)
        leg = f"{end}_leg"
        bones += [(f"{leg}.{name}", parent, top, knee), (f"{leg}_lower.{name}", f"{leg}.{name}", knee, ankle), (f"{leg}_paw.{name}", f"{leg}_lower.{name}", ankle, toe)]
    return bones


def seamed(points: np.ndarray, pieces: list[np.ndarray], bones: Bones) -> Bones:
    """A biped's bones with the joints of each limb built of pieces moved to the seams between them.

    A limb's two long pieces are its upper and lower segments: the middle joint lies between the end of one
    and the start of the other, and the limb starts and ends where they do.
    """
    if len(pieces) < 2:
        return bones
    height = float(np.ptp(points[:, 2]))
    heads = {name: head for name, _, head, _ in bones}
    nearest = np.argmin(distances_to(points, bones), axis=1)
    moved: dict[str, np.ndarray] = {}
    for side in "LR":
        for start, middle, end, own in (
            (f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}", (f"shoulder.{side}", f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}")),
            (f"thigh.{side}", f"shin.{side}", f"foot.{side}", (f"thigh.{side}", f"shin.{side}", f"foot.{side}")),
        ):
            wanted = {number for number, bone in enumerate(bones) if bone[0] in own}
            long = []
            for piece in pieces:
                if np.isin(nearest[piece], list(wanted)).mean() < 0.6:
                    continue
                here = points[piece]
                spread, axes = np.linalg.eigh(np.cov((here - here.mean(axis=0)).T))
                along = (here - here.mean(axis=0)) @ axes[:, -1]
                length = float(np.ptp(along))
                # A boot that runs forward under a leg is its foot, not a second length of it
                if length < 0.07 * height or spread[-1] < 1.7 * spread[-2] or (start.startswith("thigh") and abs(axes[2, -1]) < 0.7):
                    continue
                ends = [here[along < along.min() + 0.05 * length].mean(axis=0), here[along > along.max() - 0.05 * length].mean(axis=0)]
                ends.sort(key=lambda point: float(np.linalg.norm(point - heads[start])))
                long.append((length, ends))
            if len(long) < 2:
                continue
            (_, upper), (_, lower) = sorted(sorted(long, key=lambda one: -one[0])[:2], key=lambda one: float(np.linalg.norm(one[1][0] - heads[start])))
            if np.linalg.norm(upper[1] - lower[0]) < 0.12 * height:
                moved.update({start: upper[0], middle: (upper[1] + lower[0]) / 2, end: lower[1]})
    out = []
    ends_at = {f"shoulder.{s}": f"upper_arm.{s}" for s in "LR"} | {f"upper_arm.{s}": f"forearm.{s}" for s in "LR"}
    ends_at |= {f"forearm.{s}": f"hand.{s}" for s in "LR"} | {f"thigh.{s}": f"shin.{s}" for s in "LR"} | {f"shin.{s}": f"foot.{s}" for s in "LR"}
    for name, parent, head, tail in bones:
        head, tail = moved.get(name, head), moved.get(ends_at.get(name, ""), tail)
        if name.startswith("hand."):
            tail = head + (tail - heads[name])
        out.append((name, parent, head, tail))
    return out


def distances_to(points: np.ndarray, bones: Bones) -> np.ndarray:
    """How far each point is from each bone."""
    out = np.empty((len(points), len(bones)))
    for number, (_, _, head, tail) in enumerate(bones):
        span = tail - head
        t = np.clip((points - head) @ span / max(float(span @ span), 1e-9), 0, 1)
        out[:, number] = np.linalg.norm(points - head - t[:, None] * span, axis=1)
    return out


def sided(points: np.ndarray, bones: Bones, across: int, middle: float) -> np.ndarray:
    """The distances of `distances_to`, with a limb's bone put far from points on the other side of the body."""
    out = distances_to(points, bones)
    for number, (name, _, head, tail) in enumerate(bones):
        if name.endswith((".L", ".R")):
            side = np.sign((head[across] + tail[across]) / 2 - middle)
            out[(points[:, across] - middle) * side < 0, number] *= 4
    return out


def segment_of(name: str) -> str:
    """The segment of the body a bone belongs to: bones of one segment bend as one."""
    stem = name.split(".")[0]
    if stem in ("hips", "spine", "chest", "shoulder"):
        return "trunk"
    if stem in ("neck", "head"):
        return "head"
    if stem == "tail":
        return "tail"
    return ("foot" if stem == "toe" else stem) + name[len(stem) :]


def is_soft(points: np.ndarray, distances: np.ndarray, bones: Bones, size: float) -> bool:
    """Whether a piece runs along the bones of two segments, and so has to bend."""
    nearest = np.argmin(distances, axis=1)
    covered = set()
    for number, (name, _, head, tail) in enumerate(bones):
        here = points[(nearest == number) & (distances[:, number] < NEAR * size)]
        if len(here) < 4:
            continue
        span = tail - head
        t = (here - head) @ span / max(float(span @ span), 1e-9)
        inside = t[(t > 0) & (t < 1)]
        if len(inside) and np.ptp(inside) >= COVERED:
            covered.add(segment_of(name))
    return len(covered) >= 2


def hard_bones(
    points: np.ndarray, pieces: list[np.ndarray], distances: np.ndarray, bones: Bones, across: int, middle: float, size: float,
    may: list[list[int] | None],
) -> tuple[dict[int, int], set[int]]:
    """The one bone each hard piece follows, and the numbers of the soft pieces.

    `may` names the bones each piece is held to, or none. A hard piece follows the bone its middle is nearest, since the surface of a broad one, such as a
    chest, can lie nearer an arm than the spine it sits on.
    Pieces held away from the body are gathered where they touch and follow the bone they come nearest,
    which is never a limb's: a wing does not walk with a leg.
    """
    bound: dict[int, int] = {}
    soft, far = set(), []
    order = sorted(range(len(pieces)), key=lambda one: -float(np.linalg.norm(np.ptp(points[pieces[one]], axis=0))))
    for one in order:
        piece = pieces[one]
        here, near_ = points[piece], distances[piece]
        held = may[one]
        if held is not None:
            kept = np.full_like(near_, np.inf)
            kept[:, held] = near_[:, held]
            if is_soft(here, kept, bones, size):
                distances[piece] = kept
                soft.add(one)
            else:
                center = (here.min(axis=0) + here.max(axis=0))[None] / 2
                bound[one] = held[int(np.argmin(sided(center, bones, across, middle)[0, held]))]
        elif is_soft(here, near_, bones, size):
            soft.add(one)
        # A broad barrel or chest is far from its own spine by its surface, and holds it all the same
        elif np.median(near_.min(axis=1)) > FAR * size and not any(
            ((middle_ >= here.min(axis=0)) & (middle_ <= here.max(axis=0))).all() for middle_ in (((head + tail) / 2) for _, _, head, tail in bones)
        ):
            far.append(one)
        else:
            host = None
            if np.ptp(here, axis=0).max() < SMALL * size:
                host = next((other for other in bound if figure_parts.touches(here, points[pieces[other]], TOUCH * size)), None)
            center = (here.min(axis=0) + here.max(axis=0))[None] / 2
            bound[one] = bound[host] if host is not None else int(np.argmin(sided(center, bones, across, middle)))
    steady = [number for number, bone in enumerate(bones) if segment_of(bone[0]) in ("trunk", "head", "tail")]
    while far:
        group, grown = [far.pop(0)], True
        while grown:
            grown = False
            for other in list(far):
                if any(figure_parts.touches(points[pieces[other]], points[pieces[one]], TOUCH * size) for one in group):
                    group.append(other)
                    far.remove(other)
                    grown = True
        together = np.concatenate([pieces[one] for one in group])
        near_ = distances[together][:, steady]
        bone = steady[int(np.unravel_index(np.argmin(near_), near_.shape)[1])]
        bound.update({one: bone for one in group})
    return bound, soft


def heat(meshes: list[bpy.types.Object], arm: bpy.types.Object) -> bool:
    """Weigh the meshes by Blender's heat diffusion, which keeps each bone to the flesh it lies in; whether every vertex got a weight.

    Diffusion finds no weights on a mesh that runs through itself or is open in places; the meshes are then left as they were.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for thing in meshes:
        thing.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except RuntimeError:
        pass
    done = all(all(vertex.groups for vertex in thing.data.vertices) and any(m.type == "ARMATURE" for m in thing.modifiers) for thing in meshes)
    if not done:
        for thing in meshes:
            world = thing.matrix_world.copy()
            thing.modifiers.clear()
            thing.parent = None
            thing.vertex_groups.clear()
            thing.matrix_world = world
    return done


def bind(
    meshes: list[bpy.types.Object], arm: bpy.types.Object, bones: Bones, points: np.ndarray, pieces: list[np.ndarray], across: int, size: float,
    may: list[list[int] | None], loose: set[int],
) -> None:
    """Skin each piece to the armature: soft ones smoothly, hard ones whole to one bone.

    A soft piece held to certain bones is weighed by nearness to them alone, since diffusion would give it others.
    A small piece sitting on a soft one that nothing names, as a claw does on a paw, moves as the flesh under it.
    """
    middle = float(np.median(points[:, across]))
    distances = sided(points, bones, across, middle)
    bound, soft = hard_bones(points, pieces, distances, bones, across, middle, size, may)
    starts = np.cumsum([0, *[len(thing.data.vertices) for thing in meshes]])
    draped = {int(np.searchsorted(starts, pieces[one][0], side="right")) - 1 for one in loose}
    bound = {one: bone for one, bone in bound.items() if one not in loose}
    soft = [one for one in soft if one not in loose]
    bending = {int(np.searchsorted(starts, pieces[one][0], side="right")) - 1 for one in soft if may[one] is None} - draped
    heated = bool(bending) and heat([meshes[number] for number in sorted(bending)], arm)
    for number, thing in enumerate(meshes):
        if number in draped:
            continue
        for name, _, _, _ in bones:
            thing.vertex_groups.get(name) or thing.vertex_groups.new(name=name)
        if not any(modifier.type == "ARMATURE" for modifier in thing.modifiers):
            thing.modifiers.new("Armature", "ARMATURE").object = arm

    def put(vertex: int, weights: list[tuple[int, float]]) -> None:
        number = int(np.searchsorted(starts, vertex, side="right")) - 1
        thing, at = meshes[number], int(vertex - starts[number])
        for group in thing.vertex_groups:
            group.remove([at])
        for bone, share in weights:
            thing.vertex_groups[bones[bone][0]].add([at], share, "REPLACE")

    for one, bone in bound.items():
        for vertex in pieces[one]:
            put(vertex, [(bone, 1.0)])
    for one in soft:
        if heated and may[one] is None:
            continue
        for vertex in pieces[one]:
            order = np.argsort(distances[vertex])[:FOLLOWS]
            share = (np.maximum(distances[vertex, order], 1e-6).min() / np.maximum(distances[vertex, order], 1e-6)) ** FALLOFF
            put(vertex, [(int(bone), float(part)) for bone, part in zip(order, share / share.sum()) if part > 0.02])
    numbers = {name: number for number, (name, *_) in enumerate(bones)}
    flesh = np.concatenate([pieces[one] for one in sorted(soft)]) if soft else np.empty(0, dtype=int)
    tree = figure_parts.tree_of(points[flesh]) if soft else None

    def weights(vertex: int) -> list[tuple[int, float]]:
        number = int(np.searchsorted(starts, vertex, side="right")) - 1
        thing = meshes[number]
        return [(numbers[thing.vertex_groups[held.group].name], held.weight) for held in thing.data.vertices[int(vertex - starts[number])].groups]

    for one in bound:
        piece = pieces[one]
        if tree is None or may[one] is not None or np.ptp(points[piece], axis=0).max() >= SMALL * size:
            continue
        _, found, away = min((tree.find(point) for point in points[piece]), key=lambda hit: hit[2])
        if away <= TOUCH * size:
            under = weights(int(flesh[found]))
            for vertex in piece:
                put(vertex, under)


def toward(meshes_points: np.ndarray) -> np.ndarray:
    """The turn that brings a figure of unknown front to face -Y: its width along X and its toes ahead."""
    points = meshes_points
    size = np.ptp(points, axis=0)
    turn = np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]) if size[1] > 1.3 * size[0] else np.eye(3)
    read = points @ turn.T
    z = (read[:, 2] - read[:, 2].min()) / float(np.ptp(read[:, 2]))
    if np.median(read[z < 0.04, 1]) > np.median(read[(z > 0.1) & (z < 0.2), 1]):
        turn = np.diag([-1.0, -1.0, 1.0]) @ turn
    return turn


@dataclass
class Read:
    """A figure given a skeleton: its kind, its meshes, what held together at rest, and where its joints came from."""

    kind: str
    meshes: list[bpy.types.Object]
    whole: figure_parts.Whole
    joints: str
    body: drape.Body | None
    draped: list[tuple[bpy.types.Object, str, np.ndarray]]


def soft_words(thing: bpy.types.Object) -> tuple[set[str], str, bool | None]:
    """What tells whether a part drapes: the words of its name and group, its material's kind, and what its script said."""
    material = next((slot.material.name.split()[0] for slot in thing.material_slots if slot.material), "")
    forced = thing.get("asset_soft")
    words = figure_parts.words_of(thing["part"])
    if material.lower() in drape.SOFT:
        words |= figure_parts.words_of(thing["group"])
    return words, material, None if forced is None else bool(forced)


def refine(meshes: list[bpy.types.Object], height: float) -> None:
    """Cut the long edges of the parts that may drape, so that cloth has points enough to lie on what is under it."""
    listed = {word for words in drape.RULES.values() for word in words.split()}
    for thing in meshes:
        words, material, forced = soft_words(thing)
        if forced is False or not (forced or material.lower() in drape.SOFT or words & listed):
            continue
        work = bmesh.new()
        work.from_mesh(thing.data)
        for _ in range(4):
            long = [edge for edge in work.edges if edge.calc_length() > REFINED * height]
            if not long or len(work.verts) > MOST_REFINED:
                break
            bmesh.ops.subdivide_edges(work, edges=long, cuts=1, use_grid_fill=True)
        work.to_mesh(thing.data)
        work.free()


def draping(meshes: list[bpy.types.Object], world: np.ndarray, body: drape.Body) -> list[tuple[bpy.types.Object, str, np.ndarray]]:
    """The parts that hang loose (`drape`): each with its rule and its points at rest."""
    out, start = [], 0
    for thing in meshes:
        count = len(thing.data.vertices)
        points, start = world[start : start + count], start + count
        words, material, forced = soft_words(thing)
        kind = drape.rule(words, material, forced, points, body)
        if kind:
            out.append((thing, kind, points.copy()))
    return out


def head_first(points: np.ndarray, core: np.ndarray, told: dict | None) -> np.ndarray:
    """The quarter turns that bring a four-legged body of the kit's to face -Y."""
    way = np.array([0.0, -1.0, 0.0])
    if told:
        ends = [np.array(told["joints"].get(name, (0.0, 0.0, 0.0))) for name in ("shoulder", "hip")]
        if np.linalg.norm((ends[0] - ends[1])[:2]) > 1e-6:
            way = ends[0] - ends[1]
    elif np.ptp(core[:, 0]) > 1.3 * np.ptp(core[:, 1]):
        along = points[:, 0] - (core[:, 0].max() + core[:, 0].min()) / 2
        far = 0.35 * float(np.ptp(core[:, 0]))
        way = np.array([1.0 if points[along > far, 2].max() >= points[along < -far, 2].max() else -1.0, 0.0, 0.0])
    if abs(way[0]) > abs(way[1]):
        quarter = np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        return quarter if way[0] > 0 else quarter.T
    return np.eye(3) if way[1] < 0 else np.diag([-1.0, -1.0, 1.0])


def rig(body: str | None = None) -> Read:
    """Give what renders an armature and weights.

    `joints` of what it returns is `said` for the model's own, `parts` where read from its parts, and `shape`
    where read from the outline of a figure in one piece.

    Raises:
        Unreadable: where the shape shows no limbs to find.
    """
    root = figure_parts.kit_root()
    told = figure_parts.said()
    front = root is not None and root.get("asset_front")
    frame = np.array(root.matrix_world) if root is not None else np.eye(4)
    meshes = realize()
    if not meshes:
        raise Unreadable("The file shows nothing to pose: build or import the figure, save, and run pose again.")
    refine(meshes, float(np.ptp(points_of(meshes)[:, 2])))
    world, pieces = points_of(meshes), pieces_of(meshes)
    scale = float(np.linalg.norm(frame[:3, 0])) or 1.0
    turn, offset = frame[:3, :3] / scale, frame[:3, 3]
    # The reading is done with the figure facing -Y, in the model's own frame where the kit built it
    points = (world - offset) @ turn
    core = core_of(points, pieces)
    kind = body or (told["kind"] if told else body_of(points, core))
    if told and kind != told["kind"]:
        told = None
    axis = int(np.argmax(np.ptp(core[:, :2], axis=0)))
    if not told and not front and kind == "humanoid":
        more = toward(points)
        points, turn = points @ more.T, turn @ more.T
        core = core_of(points, pieces)
    chains: set[str] = set()
    if kind == "quadruped" and (told or front):
        # An animal may be built along either axis: its joints say which end is its head, else its higher end does
        more = head_first(points, core, told)
        points, turn = points @ more.T, turn @ more.T
        core = core_of(points, pieces)
        if told:
            told = {**told, "joints": {name: more @ value for name, value in told["joints"].items()},
                    "chains": {name: [more @ value for value in chain] for name, chain in told["chains"].items()}}
    if told:
        # The script's meters are the model's own, before `finish` sized it
        given, links = figure_parts.mirrored(told, float(np.ptp(points[:, 2])) / scale)
        given = {name: point * scale for name, point in given.items()}
        links = {name: [point * scale for point in chain] for name, chain in links.items()}
        bones = getattr(figure_parts, kind)(given, points)
        bones = figure_parts.chained(bones, links)
        chains, joints = {name.split(".")[0] for name in links}, "said"
    elif kind == "humanoid":
        read = figure_parts.guess(points, pieces)
        joints = "shape" if read is None else "parts"
        bones = seamed(points, pieces, humanoid_bones(points) if read is None else figure_parts.humanoid(read, points))
    else:
        bones = quadruped_bones(points, 1 if front else axis, -1.0 if front else 0.0)
        joints = "shape"
    across = 1 if kind == "quadruped" and not (told or front) and axis == 0 else 0
    size = float(np.ptp(points[:, 2])) if kind == "humanoid" else float(np.ptp(core[:, 1 - across]))
    starts = np.cumsum([0, *[len(thing.data.vertices) for thing in meshes]])
    owner = [meshes[int(np.searchsorted(starts, piece[0], side="right")) - 1] for piece in pieces]
    may = [figure_parts.allowed(kind, bones, points[piece], (thing["part"], thing["group"]), chains) if len(pieces) > 1 else None
           for piece, thing in zip(pieces, owner)]
    placed = [(name, parent, turn @ head, turn @ tail) for name, parent, head, tail in bones]
    cloth, frame_of = [], None
    if kind == "humanoid" and len(meshes) > 1:
        frame_of = drape.Body({name: (head + offset, tail + offset) for name, _, head, tail in placed}, turn @ np.array([0.0, -1.0, 0.0]),
                              float(np.ptp(world[:, 2])))
        cloth = draping(meshes, world, frame_of)
    held = {thing for thing, _, _ in cloth}
    loose = {number for number, thing in enumerate(owner) if thing in held}

    data = bpy.data.armatures.new("Rig")
    arm = bpy.data.objects.new("Rig", data)
    bpy.context.scene.collection.objects.link(arm)
    arm.location = Vector(offset)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, head, tail in placed:
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = Vector(head), Vector(tail)
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    bind(meshes, arm, bones, points, pieces, across, size, may, loose)
    edges = []
    for thing, start in zip(meshes, starts):
        flat = np.empty(len(thing.data.edges) * 2, dtype=np.int32)
        thing.data.edges.foreach_get("vertices", flat)
        if len(flat) and thing not in held:
            edges.append((thing["part"], flat.reshape(-1, 2).astype(np.int64) + start))
    names = [thing["part"] for thing in owner]
    piece_of = np.empty(len(world), dtype=int)
    for number, piece in enumerate(pieces):
        piece_of[piece] = number
    faces: list[list] = [[] for _ in pieces]
    for thing, start in zip(meshes, starts):
        for polygon in thing.data.polygons:
            face = [int(start) + vertex for vertex in polygon.vertices]
            faces[piece_of[face[0]]].append(face)
    whole = figure_parts.Whole(world, pieces, edges, names, faces, loose)
    return Read(kind, meshes, whole, joints, frame_of, cloth)
