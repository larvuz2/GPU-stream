# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The arithmetic of posing a character: which bone is what, how a pose moves the joints, where a camera sees them, and the pose that fits marked points.

Everything here is NumPy on plain arrays, so it is tested without Blender;
`pose_kit.py` reads a rig out of Blender into these shapes and writes the
answer back.

**Skeleton.** A bone is its parent, its rest matrix in armature space, and its
length; a pose is one `basis` matrix per bone, Blender's `matrix_basis`, so a
posed bone is `parent_posed @ parent_rest^-1 @ rest @ basis`. That is Blender
with its default inheritance, which `pose_kit.py` checks on the result.

**Roles.** `classify` names the body's bones from their names (`upper_arm.L`,
`mixamorig:LeftArm`, `calf_r`), and from the shape of the tree where the names
say nothing. Hair, face, cloth, twist, and control bones are accessories: they
follow their parents and are never solved. The character's left is taken from
geometry (up and the way the toes point), and names that disagree are reported.

**Solving.** `Solver.solve` turns marked picture points into rotations by
damped least squares, deterministically, in stages: the body (hips and spine),
then each limb and the head on its own from several seeded starts (a limb seen
from one camera has mirrored answers, and a single start picks one by luck),
then all of them together. Residuals are the picture distance of each marked
joint, its depth where a depth picture gives one (the mapping from gray to
distance is unknown, so it is fitted each step), the directions a palm, a
face, or a toe point, a pull toward the starting pose (stronger on a bone's
roll, which points alone do not show), and the joints' limits. A bone outside
the parts solved keeps the starting pose's basis exactly.

**Bodies in the way.** Each body bone is a capsule whose radius is measured
on the mesh. Two parts that do not join (`JOINED`) are kept from running into
each other, and one picture's depth order is told to the solve: a part named
in front of another, and a hand whose marks the reference all shows, are kept
on the camera's side of what their sight line would cross.

**Outlines.** Joints do not say a part's roll, and marks read by eye are some
pixels off. `raster` draws the silhouette of triangles without a renderer and
`pattern_search` turns a head, a hand, or a foot, or a fitted camera, within
small bounds until it covers what the reference's silhouette does.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

SIDES = ("L", "R")
FINGERS = ("thumb", "index", "middle", "ring", "pinky")

# How far each joint turns from rest, in degrees: the swing of the bone and its roll about itself
LIMITS = {
    "hips": (180.0, 180.0),
    "spine": (40.0, 30.0),
    "neck": (45.0, 45.0),
    "head": (55.0, 60.0),
    "clavicle": (30.0, 15.0),
    "upper_arm": (150.0, 100.0),
    "forearm": (150.0, 100.0),
    "hand": (85.0, 45.0),
    "thigh": (135.0, 50.0),
    "shin": (155.0, 15.0),
    "foot": (65.0, 30.0),
    "toe": (50.0, 10.0),
    "finger": (105.0, 15.0),
}
# What one unit of each residual is: a mark's distance in pixels of a picture 1000 high, a depth and the
# hips' travel as shares of the character's height, a direction as the length between unit vectors, how far
# a bone swings and rolls from where it started, and how far past its limit it goes
SIGMA_PIXELS = 6.0
SIGMA_DEPTH = 0.04
SIGMA_SHIFT = 0.25
SIGMA_DIRECTION = 0.3
SIGMA_SWING = math.radians(45)
SIGMA_ROLL = math.radians(20)
SIGMA_LIMIT = math.radians(4)
# What two parts that should not touch may overlap before it counts, and how deep past that is one unit of
# residual, both as shares of the character's height
CLIP_ALLOWED = 0.004
SIGMA_CLIP = 0.006
# How much of a capsule's radius is solid to another part and to a sight line, and how sharply a sight line's
# crossing fades in toward the capsule's edge, as shares of the radius
SOLID = 0.92
SIGHT_EDGE = 0.3
# Which part of the body a role is, for telling whether parts run into each other, and the parts that always touch
BODY_PARTS = {
    "hips": "torso", "spine": "torso", "clavicle": "torso", "neck": "head", "head": "head", "upper_arm": "upper arm",
    "forearm": "forearm", "hand": "hand", "finger": "hand", "thigh": "thigh", "shin": "shin", "foot": "foot", "toe": "foot",
}
JOINED = {
    frozenset(pair)
    for pair in (("torso", "head"), ("torso", "upper arm"), ("torso", "thigh"), ("upper arm", "forearm"), ("forearm", "hand"), ("thigh", "shin"), ("shin", "foot"))
}
# The zooms a pose is judged in: what each is called, the part whose joints it counts, the marks that place it,
# and its least half side as a share of the picture's height
ZOOMS = (
    ("head", "head", ("head", "head_top", "nose", "chin", "ear.L", "ear.R"), 0.09),
    ("left_hand", "left_arm", ("wrist.L", "hand.L", "thumb.L", "index.L", "middle.L", "pinky.L"), 0.06),
    ("right_hand", "right_arm", ("wrist.R", "hand.R", "thumb.R", "index.R", "middle.R", "pinky.R"), 0.06),
    ("left_foot", "left_leg", ("ankle.L", "toe.L"), 0.06),
    ("right_foot", "right_leg", ("ankle.R", "toe.R"), 0.06),
)
# The body parts a zoom's limb is made of, whose faults its label carries
ZOOM_LIMBS = {
    "head": ("head",),
    "left_hand": ("left hand", "left forearm", "left upper arm"),
    "right_hand": ("right hand", "right forearm", "right upper arm"),
    "left_foot": ("left foot", "left shin", "left thigh"),
    "right_foot": ("right foot", "right shin", "right thigh"),
}
# A mark read by eye, as a share of the picture's height: how far a refinement by outline may leave one
MARK_TOLERANCE = 0.015
# The bones a part's outline is refined with, the end first, and how far each may turn from the solve, in degrees
REFINED = {
    "head": (("head", 30), ("neck", 8)),
    "left_hand": (("hand.L", 30), ("forearm.L", 6), ("upper_arm.L", 6)),
    "right_hand": (("hand.R", 30), ("forearm.R", 6), ("upper_arm.R", 6)),
    "left_foot": (("foot.L", 35), ("shin.L", 8), ("thigh.L", 8)),
    "right_foot": (("foot.R", 35), ("shin.R", 8), ("thigh.R", 8)),
}
# Cells across a zoom and across the whole picture that outlines are compared on, and the most outlines one search
# draws, for a part and for the camera: counted rather than timed, so a busy machine finds the same pose
ZOOM_CELLS = 112
PICTURE_CELLS = 520
PART_TRIES = 360
CAMERA_TRIES = 320
# Starting points tried for a limb beyond the pose given, how many of them are followed to the end, and their seed
STARTS = 20
KEPT = 3
SEED = 7

# Bones no solve poses: hair, the face's own, cloth, helpers, and controls
ACCESSORY = re.compile(
    r"hair|bang|brow|eye|lid|lash|lip|mouth|jaw|tongue|teeth|cheek|nose|ear(?!m)|forehead|skirt|cloth|cape|coat|tail|ribbon|strap|"
    r"tie|breast|belly|twist|roll|pole|ctrl|control|target|^ik|ik$|^mch|^org|headtop|end$|socket|weapon|prop"
)
ROLE_WORDS = (
    ("forearm", r"forearm|lowerarm|elbow"),
    ("upper_arm", r"upperarm|uparm"),
    ("clavicle", r"shoulder|clavicle|collar"),
    ("hand", r"hand|wrist"),
    ("thigh", r"thigh|upleg|upperleg"),
    ("shin", r"shin|calf|lowerleg|knee"),
    ("foot", r"foot|ankle"),
    ("toe", r"toe"),
    ("upper_arm", r"arm"),
    ("leg", r"leg"),
    ("hips", r"hips|hip$|pelvis"),
    ("neck", r"neck"),
    ("head", r"head"),
    ("spine", r"spine|chest|torso|ribcage|abdomen|waist"),
)
FINGER_WORDS = (("thumb", r"thumb"), ("index", r"index"), ("middle", r"middle|mid(?!d)"), ("ring", r"ring"), ("pinky", r"pinky|pinkie|little"))
SIDED_ROLES = ("clavicle", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toe", "leg")


def unit(vector: np.ndarray) -> np.ndarray:
    """The vector at length 1, or zeros where it has none."""
    length = float(np.linalg.norm(vector))
    return vector / length if length > 1e-9 else np.zeros_like(vector)


def rotation(vector: np.ndarray) -> np.ndarray:
    """The 3x3 rotation of a rotation vector (axis times angle in radians)."""
    x, y, z = vector.tolist()
    angle = math.sqrt(x * x + y * y + z * z)
    if angle < 1e-12:
        return np.eye(3)
    x, y, z = x / angle, y / angle, z / angle
    s, c = math.sin(angle), math.cos(angle)
    t = 1 - c
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


def rotation_vector(matrix: np.ndarray) -> np.ndarray:
    """The rotation vector of a 3x3 rotation."""
    cosine = max(-1.0, min(1.0, (float(np.trace(matrix)) - 1) / 2))
    angle = math.acos(cosine)
    if angle < 1e-7:
        return np.zeros(3)
    if math.pi - angle < 1e-4:
        symmetric = (matrix + np.eye(3)) / 2
        return unit(symmetric[:, int(np.argmax(np.diag(symmetric)))]) * angle
    axis = np.array([matrix[2, 1] - matrix[1, 2], matrix[0, 2] - matrix[2, 0], matrix[1, 0] - matrix[0, 1]]) / (2 * math.sin(angle))
    return axis * angle


def degrees_between(a: np.ndarray, b: np.ndarray) -> float:
    """The angle of the rotation that takes one 3x3 rotation to another, in degrees."""
    return math.degrees(float(np.linalg.norm(rotation_vector(a.T @ b))))


def orthonormal(matrix: np.ndarray) -> np.ndarray:
    """The rotation nearest a 3x3 matrix, which drops its scale."""
    (a, b, c), (d, e, f), (g, h, i) = matrix.tolist()
    skew = max(abs(a * a + d * d + g * g - 1), abs(b * b + e * e + h * h - 1), abs(c * c + f * f + i * i - 1), abs(a * b + d * e + g * h), abs(a * c + d * f + g * i), abs(b * c + e * f + h * i))
    # A turn is its own nearest, and most matrices here are one already
    if skew < 1e-9 and a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g) > 0:
        return matrix
    left, _, right = np.linalg.svd(matrix)
    if np.linalg.det(left @ right) < 0:
        left[:, -1] *= -1
    return left @ right


def swing_and_roll(turn: np.ndarray, along: np.ndarray) -> tuple[float, float]:
    """A rotation split into how far it swings the direction `along` and how far it rolls about it, in radians."""
    swung = turn @ along
    (a, b, c), (x, y, z) = along.tolist(), swung.tolist()
    swing = math.acos(max(-1.0, min(1.0, a * x + b * y + c * z)))
    axis = np.array([b * z - c * y, c * x - a * z, a * y - b * x])
    length = math.sqrt(float(axis @ axis))
    if length > 1e-7:
        turn = rotation(axis * (-swing / length)) @ turn
    return swing, float(rotation_vector(turn) @ along)


def joined(first: str, second: str) -> bool:
    """Whether two body parts (`left hand`, `torso`) are one part or meet at a joint, so that they always touch."""
    kinds = frozenset(name.removeprefix("left ").removeprefix("right ") for name in (first, second))
    sides = {name.split()[0] for name in (first, second) if name.startswith(("left ", "right "))}
    return first == second or (kinds in JOINED and len(sides) < 2)


def part_key(name: str) -> str:
    """The body part a name such as `hand.L`, `shin.R`, `head`, or `torso` stands for (`left hand`).

    Raises:
        ValueError: for any other name.
    """
    role, _, side = str(name).partition(".")
    part = BODY_PARTS.get(role, role if role == "torso" else None)
    if part in ("torso", "head") and not side:
        return part
    if part and part not in ("torso", "head") and side in SIDES:
        return f"{'left' if side == 'L' else 'right'} {part}"
    raise ValueError(f"A body part is head, torso, or upper_arm, forearm, hand, thigh, shin, or foot with .L or .R, not {name!r}.")


def to_segments(points: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """How far each point `(n, 3)` is from its own segment, `starts` and `ends` `(n, 3)`."""
    along = ends - starts
    share = np.clip(((points - starts) * along).sum(axis=-1) / np.maximum((along * along).sum(axis=-1), 1e-12), 0, 1)
    return np.linalg.norm(points - starts - along * share[..., None], axis=-1)


def behind(eye: np.ndarray, points: np.ndarray, starts: np.ndarray, ends: np.ndarray, radii: np.ndarray) -> np.ndarray:
    """How far each point `(p, 3)` lies past where its sight line from `eye` enters each capsule, `(p, c)`; 0 where it is in view.

    A line that only grazes a capsule counts in part, so a solve is led out rather than stopped at an edge.
    """
    reach = points - eye
    far = np.linalg.norm(reach, axis=1)
    rays = (reach / np.maximum(far, 1e-9)[:, None])[:, None, :]
    along = ends - starts
    offset = eye - starts
    # The closest points of a sight line and a capsule's segment
    tilt = (rays * along).sum(axis=-1)
    length = np.maximum((along * along).sum(axis=-1), 1e-12)
    ahead, sideways = (rays * offset).sum(axis=-1), (along * offset).sum(axis=-1)
    share = np.clip((sideways - tilt * ahead) / np.maximum(length - tilt * tilt, 1e-12), 0, 1)
    spots = starts + along * share[..., None]
    travel = ((spots - eye) * rays).sum(axis=-1)
    miss = np.linalg.norm(spots - eye - rays * travel[..., None], axis=-1)
    solid = radii * SOLID
    enter = travel - np.sqrt(np.maximum(solid**2 - miss**2, 0))
    weight = np.clip((solid - miss) / np.maximum(SIGHT_EDGE * radii, 1e-9), 0, 1)
    return np.maximum(far[:, None] - enter, 0) * weight


def raster(points: np.ndarray, triangles: np.ndarray, box: tuple[float, float, float, float], cells: tuple[int, int]) -> np.ndarray:
    """The silhouette of triangles (`(m, 3)` indices into pixel `points`) within `box`, on a grid of `cells` (width, height).

    Each triangle is filled a row of cells at a time, at the cells' centers.
    """
    width, height = cells
    scale = np.array([width / (box[2] - box[0]), height / (box[3] - box[1])])
    corners = ((points - np.array(box[:2])) * scale)[triangles]
    low, high = corners[..., 1].min(axis=1), corners[..., 1].max(axis=1)
    first = np.clip(np.ceil(low - 0.5), 0, height).astype(np.int64)
    rows = np.maximum(np.clip(np.floor(high - 0.5) + 1, 0, height).astype(np.int64) - first, 0)
    which = np.repeat(np.arange(len(triangles)), rows)
    row = first[which] + np.arange(len(which)) - np.repeat(np.cumsum(rows) - rows, rows)
    a = corners[which]
    b = np.roll(a, -1, axis=1)
    y = (row + 0.5)[:, None]
    rise = b[..., 1] - a[..., 1]
    crosses = (np.minimum(a[..., 1], b[..., 1]) <= y) & (y <= np.maximum(a[..., 1], b[..., 1])) & (rise != 0)
    x = a[..., 0] + (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / np.where(rise != 0, rise, 1)
    left = np.where(crosses, x, np.inf).min(axis=1)
    right = np.where(crosses, x, -np.inf).max(axis=1)
    start = np.clip(np.ceil(np.nan_to_num(left - 0.5, posinf=width, neginf=0)), 0, width).astype(np.int64)
    stop = np.clip(np.floor(np.nan_to_num(right - 0.5, posinf=width, neginf=-1)) + 1, 0, width).astype(np.int64)
    filled = stop > start
    edges = np.zeros((height, width + 1), dtype=np.int32)
    np.add.at(edges, (row[filled], start[filled]), 1)
    np.add.at(edges, (row[filled], stop[filled]), -1)
    return np.cumsum(edges, axis=1)[:, :width] > 0


def differs(first: np.ndarray, second: np.ndarray) -> float:
    """How much two masks differ, as a share of what either covers."""
    either = int((first | second).sum())
    return int((first ^ second).sum()) / either if either else 0.0


def zoom_box(marks: dict, model: dict, names: tuple[str, ...], least: float, size: tuple[int, int]) -> tuple[int, int, int, int] | None:
    """The square around a part's joints, both marked and posed."""
    here = [source[name] for source in (marks, model) for name in names if name in source]
    if not here:
        return None
    xs, ys = [point[0] for point in here], [point[1] for point in here]
    half = max((max(xs) - min(xs)) * 0.7, (max(ys) - min(ys)) * 0.7, least * size[1])
    x, y = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return round(x - half), round(y - half), round(x + half), round(y + half)


def pattern_search(cost, steps: np.ndarray, bounds: np.ndarray, rounds: int = 4, tries: int = 1000) -> tuple[np.ndarray, float]:
    """The parameters within `+-bounds` that lower `cost` from zero, found by trying each a step either way and halving the steps.

    `cost` may be flat over small changes, as a silhouette's is, so no slope is taken. A step that
    helps is taken again while it goes on helping. It stops after `rounds` halvings or `tries` costs.
    """
    values = np.zeros(len(steps))
    best, used = cost(values), 1
    step = steps.astype(float)
    for _ in range(rounds):
        moved = True
        while moved and used < tries:
            moved = False
            for i in range(len(values)):
                for way in (1.0, -1.0):
                    taken = False
                    while used < tries:
                        tried = values.copy()
                        tried[i] = max(-bounds[i], min(bounds[i], tried[i] + way * step[i]))
                        if tried[i] == values[i]:
                            break
                        now, used = cost(tried), used + 1
                        if now >= best - 1e-4:
                            break
                        values, best, moved, taken = tried, now, True, True
                    if taken:
                        break
        step = step / 2
    return values, best


def overlap_depths(starts: np.ndarray, ends: np.ndarray, radii: np.ndarray, first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """How deep each capsule of `first` is in its partner of `second`, both indices into the capsules; 0 or less where they are apart."""
    solid = SOLID * (radii[first] + radii[second])
    middles, halves = (starts + ends) / 2, np.linalg.norm(ends - starts, axis=1) / 2
    gap = np.linalg.norm(middles[first] - middles[second], axis=1) - halves[first] - halves[second]
    out = np.minimum(solid - gap, 0.0)
    near = np.flatnonzero(gap < solid)
    if len(near):
        a, b = first[near], second[near]
        spots = starts[a] + (ends[a] - starts[a]) * np.linspace(0, 1, 7)[:, None, None]
        out[near] = solid[near] - to_segments(spots, starts[b], ends[b]).min(axis=0)
    return out


@dataclass
class KeepOut:
    """What `Solver.barrier` holds a turn to: the capsules' `bones`, the pairs among them (`first`, `second`) with what each may overlap, and the points that have to be seen, each a bone and an offset, against the capsules marked for it."""

    bones: list[int]
    first: np.ndarray
    second: np.ndarray
    allowed: np.ndarray
    points: list[tuple[int, np.ndarray]]
    against: np.ndarray


@dataclass
class Skeleton:
    """A rig's bones: names, each one's parent (`-1` for none), rest matrices (4x4, armature space), and lengths."""

    names: list[str]
    parents: list[int]
    rest: list[np.ndarray]
    lengths: list[float]

    def __post_init__(self) -> None:
        self.index = {name: i for i, name in enumerate(self.names)}
        self.local = [
            self.rest[i] if parent < 0 else np.linalg.inv(self.rest[parent]) @ self.rest[i] for i, parent in enumerate(self.parents)
        ]
        self.order = sorted(range(len(self.names)), key=self.depth)

    def depth(self, bone: int) -> int:
        """How many bones stand between this one and its root."""
        count = 0
        while self.parents[bone] >= 0:
            bone, count = self.parents[bone], count + 1
        return count

    def chain(self, bones: list[int]) -> list[int]:
        """The bones and every ancestor of theirs, parents before children."""
        wanted: set[int] = set()
        for bone in bones:
            while bone >= 0 and bone not in wanted:
                wanted.add(bone)
                bone = self.parents[bone]
        return [bone for bone in self.order if bone in wanted]

    def pose(self, basis: list[np.ndarray], order: list[int] | None = None) -> list[np.ndarray | None]:
        """Each bone's posed matrix in armature space, for `order` (every bone unless given)."""
        posed: list[np.ndarray | None] = [None] * len(self.names)
        for bone in self.order if order is None else order:
            parent = self.parents[bone]
            matrix = self.local[bone] @ basis[bone]
            posed[bone] = matrix if parent < 0 else posed[parent] @ matrix
        return posed

    def basis_of(self, posed: list[np.ndarray]) -> list[np.ndarray]:
        """The basis matrices that give these posed matrices."""
        result = []
        for bone, parent in enumerate(self.parents):
            base = self.local[bone] if parent < 0 else posed[parent] @ self.local[bone]
            result.append(np.linalg.inv(base) @ posed[bone])
        return result

    def rest_basis(self) -> list[np.ndarray]:
        """The rest pose."""
        return [np.eye(4) for _ in self.names]


@dataclass
class Rig:
    """What `classify` found: the bone of each role (`upper_arm.L`, `hips`), and the way the character stands.

    `spine` is ordered from the hips up, each finger (`index.L`) from its root out. `up`, `forward`, and
    `left` are unit vectors in armature space. `accessories` are the bones no solve moves.
    """

    roles: dict[str, str] = field(default_factory=dict)
    spine: list[str] = field(default_factory=list)
    fingers: dict[str, list[str]] = field(default_factory=dict)
    accessories: list[str] = field(default_factory=list)
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))
    forward: np.ndarray = field(default_factory=lambda: np.array([0.0, -1.0, 0.0]))
    left: np.ndarray = field(default_factory=lambda: np.array([1.0, 0.0, 0.0]))
    warnings: list[str] = field(default_factory=list)

    def body(self) -> set[str]:
        """Every bone a role names."""
        return set(self.roles.values()) | set(self.spine) | {bone for chain in self.fingers.values() for bone in chain}


def side_of(name: str) -> tuple[str, str]:
    """The side a bone's name says (`L`, `R`, or nothing), and the name without it, lowercase."""
    name = name.split(":")[-1]
    name = re.sub(r"(?<=[a-z])(Left|Right|L|R)(?=$|[A-Z_.\- \d])", lambda found: f"_{found[1]}_", name)
    name = re.sub(r"^(Left|Right)(?=[A-Z])", lambda found: f"{found[1]}_", name).lower()
    for side, words, long in (("L", "left|l", "left"), ("R", "right|r", "right")):
        pattern = rf"(^|[._\- ])({words})($|[._\- ])"
        if re.search(pattern, name):
            return side, re.sub(pattern, "_", name).strip("._- ")
        if name.startswith(long) or name.endswith(long):
            return side, name.replace(long, "").strip("._- ")
    return "", name


def role_of(name: str) -> tuple[str, str] | None:
    """The role and side a bone's name stands for: `("upper_arm", "L")`, `("finger.index", "R")`, or `None` for none."""
    side, stem = side_of(name)
    squeezed = re.sub(r"[_\- ]", "", re.sub(r"^def[-_]", "", stem))
    helper = re.search(r"hair|skirt|cloth|cape|tail|ribbon|twist|pole|ctrl|control|target|^mch|^org|headtop|end$", squeezed)
    if helper:
        return None
    for finger, words in FINGER_WORDS:
        if side and re.search(words, squeezed):
            return f"finger.{finger}", side
    if ACCESSORY.search(squeezed):
        return None
    for role, words in ROLE_WORDS:
        if re.search(words, squeezed):
            if role in SIDED_ROLES:
                return (role, side) if side else None
            return role, ""
    return None


def classify(skeleton: Skeleton) -> Rig:
    """Which bones of a skeleton are the body's, and which way the character faces."""
    rig = Rig()
    found: dict[tuple[str, str], list[int]] = {}
    for bone in skeleton.order:
        role = role_of(skeleton.names[bone])
        if role:
            found.setdefault(role, []).append(bone)
    # A bare "leg" is the shin where the rig also has a thigh ("UpLeg"), else the thigh
    for side in SIDES:
        if ("leg", side) in found:
            found.setdefault(("shin" if ("thigh", side) in found else "thigh", side), found.pop(("leg", side)))
    for (role, side), bones in found.items():
        if role == "spine":
            rig.spine = [skeleton.names[bone] for bone in bones]
        elif role.startswith("finger."):
            rig.fingers[f"{role[7:]}.{side}"] = [skeleton.names[bone] for bone in bones]
        else:
            rig.roles[f"{role}.{side}" if side else role] = skeleton.names[bones[0]]
    if not {"upper_arm.L", "upper_arm.R", "thigh.L", "thigh.R"} <= set(rig.roles):
        by_shape(skeleton, rig)
        rig.warnings.append("The bones' names do not say which is which: limbs were told apart by the shape of the tree. Check the picture.")
    if "hips" not in rig.roles and rig.spine:
        rig.roles["hips"] = rig.spine.pop(0)
    orient(skeleton, rig)
    body = rig.body()
    rig.accessories = [name for name in skeleton.names if name not in body]
    return rig


def by_shape(skeleton: Skeleton, rig: Rig) -> None:
    """Fill in limbs from the tree alone, standing along Z: the chains that go down from a fork are legs, those that go sideways higher up are arms."""
    heads = [matrix[:3, 3] for matrix in skeleton.rest]
    children = [[child for child, parent in enumerate(skeleton.parents) if parent == bone] for bone in range(len(skeleton.names))]

    def follow(bone: int) -> list[int]:
        chain = [bone]
        while children[chain[-1]]:
            chain.append(max(children[chain[-1]], key=lambda child: len(children[child]) + float(np.linalg.norm(heads[child] - heads[chain[-1]]))))
        return chain

    span = max(float(np.ptp([head[axis] for head in heads])) for axis in range(3)) or 1.0
    for bone in skeleton.order:
        down = [child for child in children[bone] if len(follow(child)) >= 3 and heads[follow(child)[2]][2] < heads[bone][2] - 0.15 * span]
        if len(down) >= 2:
            rig.roles.setdefault("hips", skeleton.names[bone])
            legs = sorted(down, key=lambda child: -heads[child][0])
            for side, leg in zip(SIDES, (legs[0], legs[-1])):
                for role, part in zip(("thigh", "shin", "foot", "toe"), follow(leg)):
                    rig.roles.setdefault(f"{role}.{side}", skeleton.names[part])
            break
    for bone in skeleton.order:
        out = [
            child
            for child in children[bone]
            if len(follow(child)) >= 3
            and abs(heads[follow(child)[2]][0] - heads[bone][0]) > 0.12 * span
            and heads[follow(child)[2]][2] > heads[bone][2] - 0.2 * span
        ]
        if len(out) >= 2:
            arms = sorted(out, key=lambda child: -heads[child][0])
            for side, arm in zip(SIDES, (arms[0], arms[-1])):
                chain = follow(arm)
                # The hand is where the fingers fork off
                fork = next((i for i, link in enumerate(chain) if len(children[link]) > 1), None)
                chain = chain[: fork + 1] if fork is not None else chain
                roles = ("clavicle", "upper_arm", "forearm", "hand") if len(chain) >= 4 else ("upper_arm", "forearm", "hand")
                for role, part in zip(roles, chain):
                    rig.roles.setdefault(f"{role}.{side}", skeleton.names[part])
            middle = [child for child in children[bone] if child not in out]
            if middle:
                neck = follow(middle[0])
                rig.roles.setdefault("neck", skeleton.names[neck[0]])
                rig.roles.setdefault("head", skeleton.names[neck[min(1, len(neck) - 1)]])
            trunk, step = [], bone
            while step >= 0 and skeleton.names[step] != rig.roles.get("hips"):
                trunk.append(skeleton.names[step])
                step = skeleton.parents[step]
            rig.spine = rig.spine or trunk[::-1]
            break


def orient(skeleton: Skeleton, rig: Rig) -> None:
    """Set which way is up, ahead, and the character's left, and swap the sides of names that disagree with it."""

    def head(role: str) -> np.ndarray | None:
        name = rig.roles.get(role)
        return skeleton.rest[skeleton.index[name]][:3, 3] if name else None

    def mean(*points: np.ndarray | None) -> np.ndarray | None:
        here = [point for point in points if point is not None]
        return sum(here) / len(here) if here else None

    low, high = mean(head("foot.L"), head("foot.R"), head("hips")), mean(head("head"), head("neck"))
    if low is not None and high is not None:
        axis = int(np.argmax(np.abs(high - low)))
        rig.up = np.zeros(3)
        rig.up[axis] = math.copysign(1.0, float((high - low)[axis]))
    ahead = []
    for side in SIDES:
        foot = rig.roles.get(f"foot.{side}")
        if foot:
            bone = skeleton.index[foot]
            toe = head(f"toe.{side}")
            tip = toe if toe is not None else (skeleton.rest[bone] @ np.array([0, skeleton.lengths[bone], 0, 1]))[:3]
            ahead.append(tip - skeleton.rest[bone][:3, 3])
    forward = sum(ahead) if ahead else np.zeros(3)
    forward = forward - rig.up * float(forward @ rig.up)
    if np.linalg.norm(forward) < 1e-6:
        forward = np.array([0.0, -1.0, 0.0]) if abs(rig.up[2]) > 0.5 else np.array([0.0, 0.0, 1.0])
        rig.warnings.append("No toes show which way the character faces: it is taken to face the front view (-Y).")
    rig.forward = unit(forward)
    rig.left = np.cross(rig.up, rig.forward)
    pairs = [(head(f"{role}.L"), head(f"{role}.R")) for role in ("upper_arm", "thigh", "hand")]
    lean = sum(float((a - b) @ rig.left) for a, b in pairs if a is not None and b is not None)
    if lean < 0:
        rig.warnings.append("The names' left and right are the reverse of the character's own: the character's own are used.")
        swap = {".L": ".R", ".R": ".L"}
        rig.roles = {role[:-2] + swap[role[-2:]] if role[-2:] in swap else role: bone for role, bone in rig.roles.items()}
        rig.fingers = {key[:-2] + swap[key[-2:]]: bones for key, bones in rig.fingers.items()}


@dataclass
class Point:
    """A place on the body: a bone and a point in its own space."""

    bone: int
    offset: np.ndarray


def landmarks(skeleton: Skeleton, rig: Rig, head_offsets: dict[str, np.ndarray] | None = None) -> dict[str, Point]:
    """Every joint and tip a picture can be marked with, by name (`wrist.L`, `pelvis`, `nose`).

    `head_offsets` are the face's points in the head bone's space (`head_top`, `nose`, `chin`, `ear.L`,
    `ear.R`), measured on the head's mesh; those not given are placed by the head bone's length.
    """
    marks: dict[str, Point] = {}
    zero = np.zeros(3)

    def tip(bone: int) -> np.ndarray:
        return np.array([0.0, skeleton.lengths[bone], 0.0])

    def at(name: str, role: str, at_tip: bool = False) -> None:
        bone_name = rig.roles.get(role)
        if bone_name:
            bone = skeleton.index[bone_name]
            marks[name] = Point(bone, tip(bone) if at_tip else zero)

    at("pelvis", "hips")
    at("neck", "neck")
    at("head", "head")
    if rig.spine:
        marks["chest"] = Point(skeleton.index[rig.spine[-1]], zero)
    for side in SIDES:
        for name, role in (("shoulder", "upper_arm"), ("elbow", "forearm"), ("wrist", "hand"), ("hip", "thigh"), ("knee", "shin"), ("ankle", "foot")):
            at(f"{name}.{side}", f"{role}.{side}")
        at(f"toe.{side}", f"toe.{side}" if f"toe.{side}" in rig.roles else f"foot.{side}", at_tip=True)
        for finger in FINGERS:
            chain = rig.fingers.get(f"{finger}.{side}")
            if chain:
                bone = skeleton.index[chain[-1]]
                marks[f"{finger}.{side}"] = Point(bone, tip(bone))
        knuckle = rig.fingers.get(f"middle.{side}")
        if knuckle:
            marks[f"hand.{side}"] = Point(skeleton.index[knuckle[0]], zero)
        else:
            at(f"hand.{side}", f"hand.{side}", at_tip=True)
    if "head" in rig.roles:
        bone = skeleton.index[rig.roles["head"]]
        to_bone = np.linalg.inv(skeleton.rest[bone][:3, :3])
        size = skeleton.lengths[bone]
        guesses = {
            "head_top": rig.up * size,
            "nose": rig.forward * size * 0.55 + rig.up * size * 0.4,
            "chin": rig.forward * size * 0.4 + rig.up * size * 0.05,
            "ear.L": rig.left * size * 0.5 + rig.up * size * 0.4,
            "ear.R": -rig.left * size * 0.5 + rig.up * size * 0.4,
        }
        for name, guess in guesses.items():
            offset = (head_offsets or {}).get(name)
            marks[name] = Point(bone, offset if offset is not None else to_bone @ guess)
    return marks


@dataclass
class Camera:
    """A pinhole camera: where it stands, its axes in the world (columns: right, up, back), its focal length in pixels, and its picture."""

    position: np.ndarray
    axes: np.ndarray
    focal: float
    width: int
    height: int
    center: tuple[float, float] | None = None

    def project(self, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The pixels `(n, 2)`, down the picture from its top left, and the distances ahead `(n,)` of world points `(n, 3)`."""
        local = (points - self.position) @ self.axes
        depth = np.maximum(-local[:, 2], 1e-6)
        cx, cy = self.center or (self.width / 2, self.height / 2)
        return np.stack([cx + self.focal * local[:, 0] / depth, cy - self.focal * local[:, 1] / depth], axis=1), depth

    def turned(self, about: np.ndarray, up: np.ndarray, degrees: float) -> Camera:
        """The camera carried `degrees` around the upright line through `about`: what a turntable's frame sees."""
        turn = rotation(unit(up) * math.radians(degrees))
        return Camera(about + turn @ (self.position - about), turn @ self.axes, self.focal, self.width, self.height, self.center)

    def direction(self, word: object, at: np.ndarray) -> np.ndarray:
        """The world direction a word means for a part at `at`: `camera`, `away`, `up`, `down`, `picture_left`, `picture_right`, or `[right, up, toward camera]`.

        Raises:
            ValueError: for anything else.
        """
        right, up, back = self.axes[:, 0], self.axes[:, 1], self.axes[:, 2]
        toward = unit(self.position - at)
        words = {"camera": toward, "away": -toward, "up": up, "down": -up, "picture_left": -right, "picture_right": right}
        if isinstance(word, str) and word in words:
            return words[word]
        if isinstance(word, (list, tuple)) and len(word) == 3:
            return unit(right * word[0] + up * word[1] + back * word[2])
        raise ValueError(f"A direction is one of {', '.join(words)}, or three numbers, not {word!r}.")


def look_at(position: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    """The camera axes (columns right, up, back) that face `target` from `position`, level with `up`."""
    back = unit(position - target)
    right = unit(np.cross(up, back))
    if not right.any():
        right = unit(np.cross(np.array([0.0, 1.0, 0.0]), back))
    return np.stack([right, np.cross(back, right), back], axis=1)


def least_squares(residuals, start: np.ndarray, steps: int = 40) -> tuple[np.ndarray, float]:
    """The parameters that least-square `residuals`, from `start`, by damped Gauss-Newton with a numeric Jacobian; and the sum of squares there."""
    values = start.astype(float)
    error = residuals(values)
    cost, damping = float(error @ error), 1e-2
    for _ in range(steps):
        jacobian = np.empty((len(error), len(values)))
        for column in range(len(values)):
            nudged = values.copy()
            nudged[column] += 1e-5
            jacobian[:, column] = (residuals(nudged) - error) / 1e-5
        normal, gradient = jacobian.T @ jacobian, jacobian.T @ error
        improved = False
        while damping < 1e7:
            step = np.linalg.solve(normal + damping * (np.diag(np.diag(normal)) + np.eye(len(values))), -gradient)
            tried = residuals(values + step)
            if float(tried @ tried) < cost:
                gain = cost - float(tried @ tried)
                values, error, cost, damping = values + step, tried, float(tried @ tried), max(damping / 4, 1e-6)
                improved = gain > 1e-4 * (cost + 1e-3)
                break
            damping *= 8
        if not improved:
            break
    return values, cost


def fit_camera(points: np.ndarray, pixels: np.ndarray, width: int, height: int, up: np.ndarray, forward: np.ndarray, lens: float = 50.0) -> tuple[Camera, float]:
    """The camera that sees world `points` at `pixels`, and its mean miss in pixels.

    Position, aim, roll, and focal length are fitted, from starts all around the character; the focal
    length is held near `lens` (millimeters on a 36 mm sensor), which a handful of points cannot settle.

    Raises:
        ValueError: with fewer than four points.
    """
    if len(points) < 4:
        raise ValueError("A camera is fitted to four marked points or more.")
    middle = points.mean(axis=0)
    size = float(np.linalg.norm(points - middle, axis=1).max()) or 1.0
    focal = lens / 36.0 * max(width, height)
    spread = float(np.linalg.norm(pixels - pixels.mean(axis=0), axis=1).max()) or 1.0
    distance = focal * size / spread
    up, forward = unit(up), unit(forward)
    best: tuple[float, Camera] | None = None
    for around in range(0, 360, 45):
        for above in (0.0, 25.0):
            flat = rotation(up * math.radians(around)) @ forward
            position = middle + (flat * math.cos(math.radians(above)) + up * math.sin(math.radians(above))) * distance
            axes = look_at(position, middle, up)

            def build(values: np.ndarray, position: np.ndarray = position, axes: np.ndarray = axes) -> Camera:
                return Camera(position + values[:3] * distance, rotation(values[3:6]) @ axes, focal * math.exp(values[6]), width, height)

            def residuals(values: np.ndarray, build=build) -> np.ndarray:
                seen, _ = build(values).project(points)
                return np.append(((seen - pixels) / (height / 100)).ravel(), [values[6] / 0.3 * 2])

            values, cost = least_squares(residuals, np.zeros(7), 30)
            if best is None or cost < best[0]:
                best = (cost, build(values))
    camera = best[1]
    return camera, float(np.linalg.norm(camera.project(points)[0] - pixels, axis=1).mean())


def linearized(values: np.ndarray) -> np.ndarray:
    """sRGB-encoded gray as linear light."""
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def fit_depth(gray: np.ndarray, depth: np.ndarray, floor: float = 0.0) -> np.ndarray:
    """The depths a depth picture's grays stand for: the straight line from gray to depth that fits best.

    A joint whose depth is farther from the line than twice the typical miss, and than `floor`, is weighed
    down: something stood in front of it, or its mark is off the body.
    """
    weight = np.ones_like(gray)
    design = np.stack([gray, np.ones_like(gray)], axis=1)
    for _ in range(4):
        line = np.linalg.lstsq(design * np.sqrt(weight)[:, None], depth * np.sqrt(weight), rcond=None)[0]
        miss = np.abs(design @ line - depth)
        weight = np.where(miss > max(2 * float(np.median(miss)), floor) + 1e-6, 0.3, 1.0)
    return design @ line


@dataclass
class Target:
    """What one view's marks ask for: the camera, the marked pixels by landmark, those only guessed at, and the grays under them.

    `free` marks a second view (a turntable frame), whose picture may be cropped or sized any way: the
    pose as projected is scaled and shifted onto its marks before they are compared. `srgb` says the depth picture was saved through the sRGB curve, so its grays are linearized before
    they are read. It is told, not guessed: a free choice of curve lets a wrong pose explain the grays.
    """

    camera: Camera
    pixels: dict[str, np.ndarray]
    guessed: set[str] = field(default_factory=set)
    grays: dict[str, float] = field(default_factory=dict)
    srgb: bool = False
    free: bool = False


def aligned(seen: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """Projected points scaled and shifted, together, to lie as near their marks as they can."""
    a, b = seen - seen.mean(axis=0), pixels - pixels.mean(axis=0)
    size = float((a * a).sum())
    scale = float((a * b).sum()) / size if size > 1e-9 else 1.0
    return a * max(scale, 1e-3) + pixels.mean(axis=0)


# The bones each part moves, by role, and the marks that say where it belongs
PART_ROLES = {
    "torso": ("hips", "spine"),
    "head": ("neck", "head"),
    "left_arm": ("clavicle.L", "upper_arm.L", "forearm.L", "hand.L"),
    "right_arm": ("clavicle.R", "upper_arm.R", "forearm.R", "hand.R"),
    "left_leg": ("thigh.L", "shin.L", "foot.L", "toe.L"),
    "right_leg": ("thigh.R", "shin.R", "foot.R", "toe.R"),
}
PART_MARKS = {
    "torso": ("pelvis", "chest", "neck", "shoulder.L", "shoulder.R", "hip.L", "hip.R"),
    "head": ("head", "head_top", "nose", "chin", "ear.L", "ear.R"),
    "left_arm": ("elbow.L", "wrist.L", "hand.L", "thumb.L", "index.L", "middle.L", "ring.L", "pinky.L"),
    "right_arm": ("elbow.R", "wrist.R", "hand.R", "thumb.R", "index.R", "middle.R", "ring.R", "pinky.R"),
    "left_leg": ("knee.L", "ankle.L", "toe.L"),
    "right_leg": ("knee.R", "ankle.R", "toe.R"),
}
PARTS = tuple(PART_MARKS)
# How far each finger is curled toward the palm in each hand shape, thumb first, from 0 to 1
FINGER_CURLS = {
    "open": (0.0, 0.0, 0.0, 0.0, 0.0),
    "relaxed": (0.15, 0.25, 0.3, 0.35, 0.4),
    "fist": (0.65, 1.0, 1.0, 1.0, 1.0),
    "point": (0.7, 0.0, 1.0, 1.0, 1.0),
    "grip": (0.45, 0.65, 0.65, 0.65, 0.65),
    "peace": (0.8, 0.0, 0.0, 1.0, 1.0),
    "thumbs_up": (0.0, 1.0, 1.0, 1.0, 1.0),
}
CURL_DEGREES = 85.0


def part_of_direction(key: str) -> str:
    """The part that carries a named direction (`head`, `palm.L`, `toe.R`).

    Raises:
        ValueError: for any other name.
    """
    kind, _, side = key.partition(".")
    if key == "head":
        return "head"
    if kind in ("palm", "toe") and side in SIDES:
        return f"{'left' if side == 'L' else 'right'}_{'arm' if kind == 'palm' else 'leg'}"
    raise ValueError(f"A direction is given for head, palm.L, palm.R, toe.L, or toe.R, not {key!r}.")


class Solver:
    """Turns marks into a pose of a skeleton standing at `world` (the armature object's matrix)."""

    def __init__(self, skeleton: Skeleton, rig: Rig, marks: dict[str, Point], world: np.ndarray) -> None:
        self.skeleton, self.rig, self.marks, self.world = skeleton, rig, marks, world
        posed = skeleton.pose(skeleton.rest_basis())
        heads = np.array([self.place(posed[i], np.zeros(3)) for i in range(len(skeleton.names))])
        self.up = unit(world[:3, :3] @ rig.up)
        self.forward = unit(world[:3, :3] @ rig.forward)
        self.height = float(np.ptp(heads @ self.up)) * 1.08 or 1.0
        self.along = [self.direction_in_bone(bone) for bone in range(len(skeleton.names))]
        # Each body bone's part, and the capsule that stands for its flesh: from its head along `spans`
        self.parts_of = self.body_parts()
        self.spans = {bone: self.along[bone] * self.reach_of(bone) for bone in self.parts_of}
        self.radii = {bone: 0.18 * self.reach_of(bone) * float(np.linalg.norm(world[:3, :3], axis=0).mean()) for bone in self.parts_of}

    def direction_in_bone(self, bone: int) -> np.ndarray:
        """Which way a bone runs, in its own space: toward the child that carries the limb on, else its own axis."""
        name = self.skeleton.names[bone]
        roles = self.rig.roles
        chains = [[*self.rig.spine, roles.get("neck"), roles.get("head")], *self.rig.fingers.values()]
        chains += [[roles.get(f"{role}.{side}") for role in ("clavicle", "upper_arm", "forearm", "hand")] for side in SIDES]
        chains += [[roles.get(f"{role}.{side}") for role in ("thigh", "shin", "foot", "toe")] for side in SIDES]
        for chain in chains:
            here = [link for link in chain if link]
            if name in here and here.index(name) + 1 < len(here):
                child = self.skeleton.index[here[here.index(name) + 1]]
                local = (np.linalg.inv(self.skeleton.rest[bone]) @ self.skeleton.rest[child])[:3, 3]
                if np.linalg.norm(local) > 1e-6:
                    return unit(local)
        return np.array([0.0, 1.0, 0.0])

    def body_parts(self) -> dict[int, str]:
        """The part of the body each body bone belongs to (`left hand`, `torso`); an accessory belongs to none."""
        out = {}
        rig = self.rig
        for name in rig.body():
            bone = self.skeleton.index[name]
            side = next((key[-1] for key, held in rig.roles.items() if held == name and key[-2:] in (".L", ".R")), "")
            side = side or next((key[-1] for key, chain in rig.fingers.items() if name in chain), "")
            part = BODY_PARTS[self.role_name(bone)]
            # A collarbone is the torso's, whichever side it is on
            prefix = "" if part in ("torso", "head") else {"L": "left ", "R": "right "}.get(side, "")
            out[bone] = prefix + part
        return out

    def reach_of(self, bone: int) -> float:
        """How long a bone's flesh is: to the child that carries the limb on, else its own length."""
        children = [child for child, parent in enumerate(self.skeleton.parents) if parent == bone]
        for child in children:
            local = (np.linalg.inv(self.skeleton.rest[bone]) @ self.skeleton.rest[child])[:3, 3]
            if np.linalg.norm(local) > 1e-6 and float(unit(local) @ self.along[bone]) > 0.999:
                return float(np.linalg.norm(local))
        return float(self.skeleton.lengths[bone])

    def capsules(self, posed: list[np.ndarray | None], bones: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The starts, ends, and radii of the bones' capsules under a pose, in the world."""
        matrices = self.world @ np.stack([posed[bone] for bone in bones])
        spans = np.stack([self.spans[bone] for bone in bones])
        starts = matrices[:, :3, 3]
        return starts, starts + (matrices[:, :3, :3] * spans[:, None, :]).sum(axis=2), np.array([self.radii[bone] for bone in bones])

    def subtree(self, bones: list[int]) -> set[int]:
        """The bones and every bone that hangs from them."""
        inside = set(bones)
        for bone in self.skeleton.order:
            if self.skeleton.parents[bone] in inside:
                inside.add(bone)
        return inside

    def clip_pairs(self, moved: list[int]) -> list[tuple[int, int]]:
        """The pairs of capsules that a turn of the moved bones could run into each other."""
        carried = self.subtree(moved)
        bones = sorted(self.parts_of)
        return [(a, b) for a in bones if a in carried for b in bones if a != b and not (b in carried and b < a) and not joined(self.parts_of[a], self.parts_of[b])]

    def clip_depths(self, posed: list[np.ndarray | None], pairs: list[tuple[int, int]]) -> np.ndarray:
        """How deep the capsules of each pair are in each other, past nothing: 0 or less where they are apart."""
        if not pairs:
            return np.zeros(0)
        bones = sorted({bone for pair in pairs for bone in pair})
        at = {bone: i for i, bone in enumerate(bones)}
        return overlap_depths(*self.capsules(posed, bones), np.array([at[a] for a, _ in pairs]), np.array([at[b] for _, b in pairs]))

    def part_bones(self, part: str) -> list[int]:
        """The bones of a body part (`left hand`)."""
        return [bone for bone, held in sorted(self.parts_of.items()) if held == part]

    def sight_rules(self, targets: list[Target], in_front: list[tuple[str, str]], hidden: set[str]) -> list[tuple[list[str | int], list[int]]]:
        """What the camera has to see: each rule is the points of one part and the capsules that may not stand before them.

        The pairs named in `in_front` give one rule each, over the near part's whole length. A hand whose
        marks are all seen in the reference (none in `hidden`) gives one over its marks, against every part
        that does not join it.

        Raises:
            ValueError: for a part that is not one, or that this rig does not have.
        """
        rules: list[tuple[list[str | int], list[int]]] = []
        for near, far in in_front:
            front, back = part_key(near), part_key(far)
            own, other = self.part_bones(front), self.part_bones(back)
            if not own or not other:
                raise ValueError(f"This rig has no {front if not own else back} to order.")
            rules.append((list(own), other))
        for side, word in (("L", "left hand"), ("R", "right hand")):
            names = [name for name in PART_MARKS[f"{word.split()[0]}_arm"] if name != f"elbow.{side}" and name in targets[0].pixels and name in self.marks]
            if len(names) >= 2 and not set(names) & hidden:
                rules.append((names, [bone for bone, part in sorted(self.parts_of.items()) if not joined(part, word)]))
        return rules

    def keep_out(self, moved: list[int], rules: list[tuple[list[str | int], list[int]]]) -> KeepOut:
        """What a turn of the moved bones is held out of: the other parts it could run into, and the rules about them.

        A pair may overlap a little, or as far as the rest pose already does.
        """
        carried = self.subtree(moved)
        bones = sorted(self.parts_of)
        at = {bone: i for i, bone in enumerate(bones)}
        pairs = self.clip_pairs(moved)
        first, second = np.array([at[a] for a, _ in pairs], dtype=int), np.array([at[b] for _, b in pairs], dtype=int)
        rest = self.clip_depths(self.skeleton.pose(self.skeleton.rest_basis()), pairs)
        points: list[tuple[int, np.ndarray]] = []
        against: list[np.ndarray] = []
        for names, others in rules:
            here: list[tuple[int, np.ndarray]] = []
            for point in names:
                if isinstance(point, str):
                    here.append((self.marks[point].bone, self.marks[point].offset))
                else:
                    here += [(point, np.zeros(3)), (point, self.spans[point])]
            if {bone for bone, _ in here} & carried or set(others) & carried:
                seen = np.isin(bones, others)
                points += here
                against += [seen] * len(here)
        return KeepOut(bones, first, second, np.maximum(rest, 0) + CLIP_ALLOWED * self.height, points, np.array(against, dtype=bool))

    def barrier(self, posed: list[np.ndarray | None], keep: KeepOut, camera: Camera) -> np.ndarray:
        """The residuals of parts in each other and of parts the camera has to see and does not."""
        starts, ends, radii = self.capsules(posed, keep.bones)
        deep = overlap_depths(starts, ends, radii, keep.first, keep.second)
        out = np.maximum(deep - keep.allowed, 0) / (SIGMA_CLIP * self.height)
        if not keep.points:
            return out
        spots = np.array([self.place(posed[bone], offset) for bone, offset in keep.points])
        unseen = (behind(camera.position, spots, starts, ends, radii) * keep.against).max(axis=1)
        return np.concatenate([out, unseen / (SIGMA_CLIP * 3 * self.height)])

    def place(self, posed: np.ndarray, offset: np.ndarray) -> np.ndarray:
        """A point of a posed bone, in the world."""
        matrix = self.world @ posed
        return matrix[:3, :3] @ offset + matrix[:3, 3]

    def locate(self, basis: list[np.ndarray], names: list[str]) -> np.ndarray:
        """Where the named landmarks are under a pose, `(n, 3)`."""
        posed = self.skeleton.pose(basis, self.skeleton.chain([self.marks[name].bone for name in names]))
        return np.array([self.place(posed[self.marks[name].bone], self.marks[name].offset) for name in names])

    def bones_of(self, part: str) -> list[int]:
        """The bones a part moves."""
        names: list[str] = []
        for role in PART_ROLES[part]:
            if role == "spine":
                names += self.rig.spine
            elif role in self.rig.roles:
                names.append(self.rig.roles[role])
        return [self.skeleton.index[name] for name in names]

    def carrier(self, key: str) -> str | None:
        """The bone that carries a named direction."""
        kind, _, side = key.partition(".")
        return self.rig.roles.get({"palm": f"hand.{side}", "head": "head", "toe": f"foot.{side}"}[kind])

    def rest_direction(self, key: str) -> tuple[int, np.ndarray] | None:
        """The bone that carries a palm, face, or toe direction, and that direction in the bone's own space.

        A palm faces the way the fingers and the thumb say at rest, or down where the rig has no thumb.
        """
        kind, _, side = key.partition(".")
        name = self.carrier(key)
        if not name:
            return None
        bone = self.skeleton.index[name]
        posed = self.skeleton.pose(self.skeleton.rest_basis())
        head = posed[bone][:3, 3]

        def reach(mark: Point) -> np.ndarray:
            return (posed[mark.bone] @ np.append(mark.offset, 1))[:3] - head

        direction = self.rig.forward
        if kind == "palm":
            direction = -self.rig.up
            fingers = self.marks.get(f"middle.{side}") or self.marks.get(f"hand.{side}")
            thumb = self.marks.get(f"thumb.{side}")
            if fingers and thumb:
                normal = unit(np.cross(reach(fingers), reach(thumb))) * (1 if side == "L" else -1)
                if normal.any():
                    direction = normal
        elif kind == "toe" and f"toe.{side}" in self.marks:
            direction = reach(self.marks[f"toe.{side}"])
            direction = unit(direction - self.rig.up * float(direction @ self.rig.up))
        return bone, unit(np.linalg.inv(self.skeleton.rest[bone][:3, :3]) @ direction)

    def curl(self, basis: list[np.ndarray], side: str, shape: object) -> list[np.ndarray]:
        """The pose with one hand's fingers bent toward its palm: a shape of `FINGER_CURLS`, or a share from 0 to 1 for each of the five fingers.

        Raises:
            ValueError: for a shape that is neither.
        """
        curls = FINGER_CURLS.get(shape) if isinstance(shape, str) else shape
        if side not in SIDES or curls is None or len(curls) != len(FINGERS):
            raise ValueError(f"A hand (L or R) is one of {', '.join(FINGER_CURLS)}, or five numbers from 0 to 1, not {side}: {shape!r}.")
        basis = list(basis)
        palm = self.rest_direction(f"palm.{side}")
        if palm is None:
            return basis
        normal = self.skeleton.rest[palm[0]][:3, :3] @ palm[1]
        for finger, share in zip(FINGERS, curls):
            for position, name in enumerate(self.rig.fingers.get(f"{finger}.{side}", [])):
                bone = self.skeleton.index[name]
                turn = self.skeleton.rest[bone][:3, :3]
                axis = unit(np.cross(turn @ self.along[bone], normal))
                degrees = CURL_DEGREES * float(share) * (0.6 if finger == "thumb" and position == 0 else 1.0)
                matrix = np.eye(4)
                matrix[:3, :3] = rotation(np.linalg.inv(turn) @ axis * math.radians(degrees))
                basis[bone] = matrix
        return basis

    def limit_excess(self, bone: int, role: str, turn: np.ndarray) -> np.ndarray:
        """How far past its swing and roll limits a bone's rotation from rest is, in units of `SIGMA_LIMIT`."""
        swing, roll = swing_and_roll(turn, self.along[bone])
        most = LIMITS[role]
        return np.array([max(0.0, swing - math.radians(most[0])), max(0.0, abs(roll) - math.radians(most[1]))]) / SIGMA_LIMIT

    def role_name(self, bone: int) -> str:
        """A bone's role, without its side."""
        name = self.skeleton.names[bone]
        if name in self.rig.spine:
            return "spine"
        return next((role.split(".")[0] for role, held in self.rig.roles.items() if held == name), "finger")

    def hinge_excess(self, posed: list[np.ndarray | None], part: str) -> np.ndarray:
        """How far an elbow or a knee bends the wrong way: seen from the upper bone's rest frame, the lower one goes back at an elbow, or ahead at a knee."""
        side = "L" if part.startswith("left") else "R"
        roles = ("upper_arm", "forearm", "hand") if part.endswith("arm") else ("thigh", "shin", "foot")
        names = [self.rig.roles.get(f"{role}.{side}") for role in roles]
        if not all(names):
            return np.zeros(1)
        a, b, c = (self.skeleton.index[name] for name in names)
        if posed[a] is None or posed[b] is None or posed[c] is None:
            return np.zeros(1)
        # The lower bone's direction, carried back into the rest frame of the upper one
        carried = self.skeleton.rest[a][:3, :3] @ orthonormal(posed[a][:3, :3]).T @ unit(posed[c][:3, 3] - posed[b][:3, 3])
        rest = unit(self.skeleton.rest[c][:3, 3] - self.skeleton.rest[b][:3, 3])
        bend = float((carried - rest) @ self.rig.forward)
        wrong = -bend if part.endswith("arm") else bend
        return np.array([max(0.0, wrong - 0.12) / 0.06])

    def applied(self, basis: list[np.ndarray], moved: list[int], values: np.ndarray) -> list[np.ndarray]:
        """The pose with each moved bone turned by its part of `values`, and the hips moved by what is left over (in character heights)."""
        result = list(basis)
        for position, bone in enumerate(moved):
            matrix = basis[bone].copy()
            matrix[:3, :3] = basis[bone][:3, :3] @ rotation(values[3 * position : 3 * position + 3])
            result[bone] = matrix
        shift = values[3 * len(moved) :]
        hips = self.rig.roles.get("hips")
        if len(shift) == 3 and hips:
            bone = self.skeleton.index[hips]
            parent = self.skeleton.parents[bone]
            frame = self.world[:3, :3] @ (self.skeleton.local[bone][:3, :3] if parent < 0 else self.skeleton.rest[bone][:3, :3])
            matrix = result[bone].copy()
            matrix[:3, 3] = basis[bone][:3, 3] + np.linalg.solve(frame, shift * self.height)
            result[bone] = matrix
        return result

    def residuals(
        self,
        parts: list[str],
        basis: list[np.ndarray],
        targets: list[Target],
        faces: dict[str, object],
        moved: list[int],
        values: np.ndarray,
        keep_out: KeepOut | None = None,
    ) -> np.ndarray:
        """Every residual of one stage: marks, depths, directions, the pull to the start, the limits, and what `keep_out` holds apart and in view."""
        posed_basis = self.applied(basis, moved, values)
        wanted = {name for part in parts for name in PART_MARKS[part]}
        # An arm moves its collarbone, so the shoulder's mark holds it even where the torso stays put
        wanted |= {f"shoulder.{'L' if part.startswith('left') else 'R'}" for part in parts if part.endswith("_arm")}
        names = sorted({name for target in targets for name in target.pixels if name in self.marks and name in wanted})
        # Depth is read against every marked joint, the part's and the rest: a line from gray to depth needs a spread of them
        sounding = sorted({name for target in targets for name in target.grays if name in self.marks and name not in target.guessed})
        framing = sorted({name for target in targets if target.free for name in target.pixels if name in self.marks})
        needed = [self.marks[name].bone for name in names + sounding + framing] + [bone for part in parts for bone in self.bones_of(part)]
        needed += [self.skeleton.index[self.carrier(key)] for key in faces if self.carrier(key)]
        needed += [self.skeleton.index[name] for role, name in self.rig.roles.items() if role.startswith(("hand", "foot"))]
        needed += list(self.parts_of) if keep_out else []
        posed = self.skeleton.pose(posed_basis, self.skeleton.chain(needed))
        world = {name: self.place(posed[self.marks[name].bone], self.marks[name].offset) for name in names + sounding + framing}
        out: list[np.ndarray] = []
        for target in targets:
            here = [name for name in names if name in target.pixels]
            if not here:
                continue
            if target.free:
                every = [name for name in target.pixels if name in self.marks]
                seen, _ = target.camera.project(np.array([world[name] for name in every]))
                seen = aligned(seen, np.array([target.pixels[name] for name in every]))[[every.index(name) for name in here]]
            else:
                seen, _ = target.camera.project(np.array([world[name] for name in here]))
            weight = np.array([0.4 if name in target.guessed else 1.0 for name in here])
            scale = SIGMA_PIXELS * target.camera.height / 1000
            miss = (seen - np.array([target.pixels[name] for name in here])) / scale * weight[:, None]
            # A far miss pulls in proportion to less than its square: one mark read on the wrong side does not bend the rest
            length = np.linalg.norm(miss, axis=1, keepdims=True)
            out.append((miss * np.where(length > 4, np.sqrt(4 / np.maximum(length, 4)), 1.0)).ravel())
            deep = [name for name in sounding if name in target.grays]
            if len(deep) >= 4:
                _, depths = target.camera.project(np.array([world[name] for name in deep]))
                gray = np.array([target.grays[name] for name in deep])
                gray = linearized(gray) if target.srgb else gray
                miss = (fit_depth(gray, depths, 2 * SIGMA_DEPTH * self.height) - depths) / (SIGMA_DEPTH * self.height)
                miss = miss[[i for i, name in enumerate(deep) if name in wanted]]
                out.append(np.where(np.abs(miss) > 2, np.sign(miss) * np.sqrt(np.maximum(4 * np.abs(miss) - 4, 0)), miss))
        for key, word in faces.items():
            carried = self.rest_direction(key)
            if carried is None:
                continue
            bone, local = carried
            have = unit((self.world[:3, :3] @ posed[bone][:3, :3]) @ local)
            out.append((have - targets[0].camera.direction(word, self.place(posed[bone], np.zeros(3)))) / SIGMA_DIRECTION)
        for position, bone in enumerate(moved):
            delta = values[3 * position : 3 * position + 3]
            roll = float(delta @ self.along[bone])
            role = self.role_name(bone)
            # The spine stays near the start more firmly: a lean of its can be traded for one of every limb
            stiff = 0.4 if role in ("spine", "clavicle") else 1.0
            out.append((delta - self.along[bone] * roll) / (SIGMA_SWING * stiff))
            out.append(np.array([roll / (SIGMA_ROLL * stiff * (6 if role == "hips" else 1))]))
            out.append(self.limit_excess(bone, role, orthonormal(posed_basis[bone][:3, :3])))
        if len(values) > 3 * len(moved):
            out.append(values[3 * len(moved) :] / SIGMA_SHIFT)
        for part in parts:
            if part.endswith(("arm", "leg")):
                out.append(self.hinge_excess(posed, part))
        if keep_out:
            out.append(self.barrier(posed, keep_out, targets[0].camera))
        return np.concatenate(out) if out else np.zeros(1)

    def stage(
        self, parts: list[str], basis: list[np.ndarray], targets: list[Target], faces: dict[str, object], starts: int, rules: list | None = None
    ) -> tuple[list[np.ndarray], float, bool]:
        """Solve some parts from `basis`: the pose, its cost, and whether a clearly different pose fits about as well."""
        moved = [bone for part in parts for bone in self.bones_of(part)]
        if not moved:
            return basis, 0.0, False
        size = 3 * len(moved) + (3 if "torso" in parts else 0)

        keep_out = None if parts == ["torso"] else self.keep_out(moved, rules or [])

        def cost_of(values: np.ndarray) -> np.ndarray:
            return self.residuals(parts, basis, targets, faces, moved, values, keep_out)

        random = np.random.default_rng(SEED)
        seeds = [np.zeros(size)]
        for _ in range(starts):
            seed = np.zeros(size)
            for position, bone in enumerate(moved):
                most = math.radians(min(LIMITS[self.role_name(bone)][0], 120))
                seed[3 * position : 3 * position + 3] = random.uniform(-0.7, 0.7, 3) * most
            seeds.append(seed)
        rough = sorted((least_squares(cost_of, seed, 6) for seed in seeds), key=lambda found: found[1]) if starts else [(seeds[0], 0.0)]
        finals = sorted((least_squares(cost_of, values, 50) for values, _ in rough[: KEPT if starts else 1]), key=lambda found: found[1])
        best = self.applied(basis, moved, finals[0][0])
        ambiguous = False
        names = [name for part in parts for name in PART_MARKS[part] if name in self.marks]
        if names:
            here = self.locate(best, names)
            for values, cost in finals[1:]:
                if cost < finals[0][1] * 1.2 + 1.0:
                    far = np.linalg.norm(self.locate(self.applied(basis, moved, values), names) - here, axis=1).max()
                    ambiguous = ambiguous or bool(far > 0.1 * self.height)
        return best, finals[0][1], ambiguous

    def parts_marked(self, targets: list[Target], faces: dict[str, object]) -> list[str]:
        """The parts that marks or directions speak of. The torso is one where the pelvis or chest is marked, or the shoulders and hips are with much else."""
        marked = {name for target in targets for name in target.pixels}
        parts = {part for part, names in PART_MARKS.items() if part != "torso" and marked & set(names)}
        if marked & {"pelvis", "chest"} or (marked & {"neck", "shoulder.L", "shoulder.R", "hip.L", "hip.R"} and len(marked) > 4):
            parts.add("torso")
        parts |= {part_of_direction(key) for key in faces}
        return [part for part in PARTS if part in parts]

    def solve(
        self,
        start: list[np.ndarray],
        targets: list[Target],
        faces: dict[str, object] | None = None,
        fingers: dict[str, object] | None = None,
        parts: list[str] | None = None,
        in_front: list[tuple[str, str]] | None = None,
        hidden: set[str] | None = None,
    ) -> tuple[list[np.ndarray], dict]:
        """The pose that fits the marks, from `start`, with what was moved, which parts are ambiguous, and the cost.

        `parts` are the only ones moved (by default those the marks speak of), and only their hands take a
        shape from `fingers` where `parts` was given. `in_front` pairs body parts (`hand.L`, `shin.L`), the
        first nearer the reference's camera where they cross, and `hidden` are the marks that are a guess.

        Raises:
            ValueError: for a part, direction, or hand shape that is not one.
        """
        faces = faces or {}
        unknown = [part for part in parts or [] if part not in PARTS]
        if unknown:
            raise ValueError(f"No part is named {', '.join(unknown)}: the parts are {', '.join(PARTS)}.")
        for key in faces:
            part_of_direction(key)
        given = parts
        parts = parts or self.parts_marked(targets, faces)
        faces = {key: word for key, word in faces.items() if part_of_direction(key) in parts}
        basis = list(start)
        for side, shape in (fingers or {}).items():
            if given is None or part_of_direction(f"palm.{side}") in parts:
                basis = self.curl(basis, side, shape)
        rules = self.sight_rules(targets, in_front or [], hidden or set())
        ambiguous: list[str] = []
        cost = 0.0
        if "torso" in parts:
            # Hips and spine are solved from the marks alone: a lean is no way to get a hand out of a leg
            basis, cost, unsure = self.stage(["torso"], basis, targets, {}, 6)
            ambiguous += ["torso"] if unsure else []
        # The head and legs before the arms, so that a hand is kept out of where the legs are
        for part in sorted((part for part in parts if part != "torso"), key=lambda part: part.endswith("_arm")):
            own = {key: word for key, word in faces.items() if part_of_direction(key) == part}
            basis, cost, unsure = self.stage([part], basis, targets, own, STARTS, rules)
            ambiguous += [part] if unsure else []
        if len(parts) > 1:
            basis, cost, _ = self.stage(parts, basis, targets, faces, 0, rules)
        moved = [self.skeleton.names[bone] for part in parts for bone in self.bones_of(part)]
        return basis, {"parts": parts, "moved": moved, "ambiguous": ambiguous, "cost": round(cost, 2)}

    def misses(self, basis: list[np.ndarray], target: Target) -> dict[str, float]:
        """How many pixels each marked joint is from its mark under a pose."""
        names = [name for name in target.pixels if name in self.marks]
        if not names:
            return {}
        seen, _ = target.camera.project(self.locate(basis, names))
        if target.free:
            seen = aligned(seen, np.array([target.pixels[name] for name in names]))
        return {name: round(float(np.linalg.norm(pixel - target.pixels[name])), 1) for name, pixel in zip(names, seen)}

    def direction_misses(self, basis: list[np.ndarray], camera: Camera, faces: dict[str, object]) -> dict[str, float]:
        """How many degrees each asked direction is off under a pose."""
        posed = self.skeleton.pose(basis)
        out = {}
        for key, word in faces.items():
            carried = self.rest_direction(key)
            if carried:
                bone, local = carried
                have = unit((self.world[:3, :3] @ posed[bone][:3, :3]) @ local)
                want = camera.direction(word, self.place(posed[bone], np.zeros(3)))
                out[key] = round(math.degrees(math.acos(max(-1.0, min(1.0, float(have @ want))))), 1)
        return out

    def past_limits(self, basis: list[np.ndarray]) -> list[str]:
        """The bones turned or bent past what a joint does."""
        over = []
        for part in PARTS:
            for bone in self.bones_of(part):
                excess = self.limit_excess(bone, self.role_name(bone), orthonormal(basis[bone][:3, :3]))
                if excess.max() > 3:
                    over.append(f"{self.skeleton.names[bone]} ({'twisted' if excess[1] > excess[0] else 'bent too far'})")
        posed = self.skeleton.pose(basis)
        for part in PARTS[2:]:
            if self.hinge_excess(posed, part).max() > 3:
                over.append(f"{part}: the {'elbow' if part.endswith('arm') else 'knee'} bends backward")
        return over


@dataclass
class Shape:
    """A character's mesh under one pose: `points` `(n, 3)` in the world, `triangles` `(m, 3)`, and each point's `bones` and `weights` `(n, 4)` (-1 where none)."""

    points: np.ndarray
    triangles: np.ndarray
    bones: np.ndarray
    weights: np.ndarray

    def carried(self, turns: dict[int, np.ndarray]) -> np.ndarray:
        """The points with each bone in `turns` moved by its world matrix, as far as the bone's weight carries them."""
        moved = self.points.copy()
        for bone, turn in turns.items():
            held, slot = np.nonzero(self.bones == bone)
            there = self.points[held] @ turn[:3, :3].T + turn[:3, 3]
            moved[held] += self.weights[held, slot][:, None] * (there - self.points[held])
        return moved


def silhouette_in(mask: np.ndarray, box: tuple[float, float, float, float], cells: tuple[int, int]) -> np.ndarray:
    """A picture's mask within `box` as `raster` grids it, empty past the picture's edge."""
    xs = np.floor(box[0] + (np.arange(cells[0]) + 0.5) * (box[2] - box[0]) / cells[0]).astype(np.int64)
    ys = np.floor(box[1] + (np.arange(cells[1]) + 0.5) * (box[3] - box[1]) / cells[1]).astype(np.int64)
    inside_x, inside_y = (xs >= 0) & (xs < mask.shape[1]), (ys >= 0) & (ys < mask.shape[0])
    out = np.zeros((cells[1], cells[0]), dtype=bool)
    out[np.ix_(inside_y, inside_x)] = mask[np.ix_(ys[inside_y], xs[inside_x])]
    return out


class Refiner:
    """Turns a solved pose, and a fitted camera, until the mesh's outline covers the reference's.

    The marks stay the authority: a mark may end no farther off than it began, or than a mark read by
    eye is (`MARK_TOLERANCE`), and nothing is turned into another part or out of the camera's view.
    A change is taken only where its own outline gets nearer and no other zoom's gets worse.
    """

    def __init__(
        self,
        solver: Solver,
        shape: Shape,
        basis: list[np.ndarray],
        targets: list[Target],
        mask: np.ndarray,
        rules: list | None = None,
    ) -> None:
        """`shape` is the mesh under `basis`, `targets[0]` the reference's, and `mask` its silhouette at the marks' size."""
        self.solver, self.shape, self.basis, self.targets, self.mask = solver, shape, list(basis), list(targets), mask
        self.rules = rules or []
        self.posed = solver.skeleton.pose(basis)
        self.points = shape.points
        camera = self.camera
        self.size = (camera.width, camera.height)
        model = self.projected(self.posed)
        boxes = {name: zoom_box(self.targets[0].pixels, model, names, least, self.size) for name, _, names, least in ZOOMS}
        self.boxes = {name: box for name, box in boxes.items() if box is not None}
        self.wanted = {name: silhouette_in(mask, box, (ZOOM_CELLS, ZOOM_CELLS)) for name, box in self.boxes.items()}
        self.cells = (PICTURE_CELLS, max(1, round(PICTURE_CELLS * camera.height / camera.width)))
        self.whole = silhouette_in(mask, (0, 0, *self.size), self.cells)

    @property
    def camera(self) -> Camera:
        """The reference's camera as it stands."""
        return self.targets[0].camera

    def projected(self, posed: list[np.ndarray]) -> dict[str, np.ndarray]:
        """Where each mark of the rig falls in the picture."""
        names = list(self.solver.marks)
        marks = self.solver.marks
        seen, _ = self.camera.project(np.array([self.solver.place(posed[marks[name].bone], marks[name].offset) for name in names]))
        return dict(zip(names, seen))

    def zoom(self, name: str, camera: Camera, points: np.ndarray) -> float:
        """How much the outlines differ in one zoom."""
        seen, _ = camera.project(points)
        return differs(raster(seen, self.shape.triangles, self.boxes[name], (ZOOM_CELLS, ZOOM_CELLS)), self.wanted[name])

    def picture(self, camera: Camera, points: np.ndarray) -> float:
        """How much the outlines differ over the whole picture."""
        seen, _ = camera.project(points)
        return differs(raster(seen, self.shape.triangles, (0, 0, *self.size), self.cells), self.whole)

    def outlines(self) -> dict[str, float]:
        """How much the outlines differ in each zoom and over the whole picture, as they stand."""
        here = {name: self.zoom(name, self.camera, self.points) for name in self.boxes}
        return {**here, "whole": self.picture(self.camera, self.points)}

    def misses(self, camera: Camera, posed: list[np.ndarray]) -> np.ndarray:
        """How many pixels each mark of every view is off."""
        out = []
        for number, target in enumerate(self.targets):
            names = [name for name in target.pixels if name in self.solver.marks]
            if not names:
                continue
            marks = self.solver.marks
            view = camera if number == 0 else target.camera
            seen, _ = view.project(np.array([self.solver.place(posed[marks[name].bone], marks[name].offset) for name in names]))
            pixels = np.array([target.pixels[name] for name in names])
            out.append(np.linalg.norm((aligned(seen, pixels) if target.free else seen) - pixels, axis=1))
        return np.concatenate(out) if out else np.zeros(0)

    def strayed(self, misses: np.ndarray, allowed: np.ndarray) -> float:
        """What marks left behind add to a difference of outlines."""
        excess = np.maximum(misses - allowed, 0) / (MARK_TOLERANCE * self.camera.height)
        return float((0.02 * excess + 0.1 * excess**2).sum())

    def run(self, names: list[str], fitted: bool) -> dict[str, tuple[float, float]]:
        """Refine a `fitted` camera and then the zooms in `names`; each zoom's difference, and the whole picture's, before and after.

        A camera's turn may move one zoom's outline away before the parts are refined: where a zoom still
        ends worse than it began, everything is done again with the camera left as it was.
        """
        kept = self.basis, self.posed, self.points, self.targets[0]
        first = self.outlines()
        turned = fitted and self.refine_camera()
        for name in names:
            self.refine_part(name)
        last = self.outlines()
        if turned and any(last[name] > first[name] + 0.01 for name in last):
            self.basis, self.posed, self.points, self.targets[0] = kept
            return self.run(names, False)
        return {name: (first[name], last[name]) for name in first}

    def refine_camera(self) -> bool:
        """Move, turn, and zoom a fitted camera until the whole outline fits; whether it was taken."""
        start = self.camera
        about = self.points.mean(axis=0)
        distance = float(np.linalg.norm(start.position - about)) or 1.0
        allowed = np.maximum(self.misses(start, self.posed), MARK_TOLERANCE * start.height)

        def built(values: np.ndarray) -> Camera:
            axes = rotation(values[3:6]) @ start.axes
            return Camera(start.position + values[:3] * distance, axes, start.focal * math.exp(values[6]), start.width, start.height, start.center)

        def cost(values: np.ndarray) -> float:
            camera = built(values)
            return self.picture(camera, self.points) + self.strayed(self.misses(camera, self.posed), allowed)

        # A turn and a shift that move the figure alike are both offered: each is a small step of the picture
        steps = np.array([0.012, 0.012, 0.03, 0.006, 0.006, 0.012, 0.025])
        values, _ = pattern_search(cost, steps, steps * 6, 5, CAMERA_TRIES)
        camera = built(values)
        if self.picture(camera, self.points) >= self.picture(start, self.points):
            return False
        self.targets[0] = Target(camera, self.targets[0].pixels, self.targets[0].guessed, self.targets[0].grays, self.targets[0].srgb)
        return True

    def refine_part(self, name: str) -> bool:
        """Turn one zoom's head, hand, or foot, and a little the bones that carry it; whether it was taken."""
        roles = self.solver.rig.roles
        chain = [(self.solver.skeleton.index[roles[role]], math.radians(most)) for role, most in REFINED[name] if role in roles]
        if name not in self.boxes or not chain or REFINED[name][0][0] not in roles:
            return False
        moved = [bone for bone, _ in chain]
        carried = self.solver.subtree(moved)
        keep_out = self.solver.keep_out(moved, self.rules)
        bounds = np.repeat([most for _, most in chain], 3)
        before_inverse = {bone: np.linalg.inv(self.solver.world @ self.posed[bone]) for bone in carried}
        allowed = np.maximum(self.misses(self.camera, self.posed), MARK_TOLERANCE * self.camera.height)

        # Only the points and triangles the turn carries are moved and drawn again; the rest are drawn once
        points_held = np.isin(self.shape.bones, list(carried)).any(axis=1)
        turning = points_held[self.shape.triangles].any(axis=1)
        held_points = Shape(self.points[points_held], self.shape.triangles, self.shape.bones[points_held], self.shape.weights[points_held])
        faces = self.shape.triangles[turning]
        still, _ = self.camera.project(self.points)
        rest = raster(still, self.shape.triangles[~turning], self.boxes[name], (ZOOM_CELLS, ZOOM_CELLS))
        order = self.solver.skeleton.chain([*carried, *keep_out.bones])

        def built(values: np.ndarray) -> tuple[list[np.ndarray], list[np.ndarray], np.ndarray]:
            basis = self.solver.applied(self.basis, moved, values)
            posed = self.solver.skeleton.pose(basis, order)
            turns = {bone: self.solver.world @ posed[bone] @ before_inverse[bone] for bone in carried}
            points = self.points.copy()
            points[points_held] = held_points.carried(turns)
            return basis, posed, points

        def cost(values: np.ndarray) -> float:
            basis, posed, points = built(values)
            held = self.solver.barrier(posed, keep_out, self.camera)
            limits = sum(float(self.solver.limit_excess(bone, self.solver.role_name(bone), orthonormal(basis[bone][:3, :3])).sum()) for bone in moved)
            seen, _ = self.camera.project(points[points_held])
            drawn = still.copy()
            drawn[points_held] = seen
            return (
                differs(raster(drawn, faces, self.boxes[name], (ZOOM_CELLS, ZOOM_CELLS)) | rest, self.wanted[name])
                + self.strayed(self.misses(self.camera, posed), allowed)
                + 0.03 * float(np.linalg.norm(held))
                + 0.03 * limits
                + 0.004 * float(((values / bounds) ** 2).sum())
            )

        values, _ = pattern_search(cost, np.minimum(bounds, math.radians(10)), bounds, 4, PART_TRIES)
        basis, posed, points = built(values)
        before = self.outlines()
        if self.zoom(name, self.camera, points) >= before[name] - 0.005:
            return False
        if any(self.zoom(other, self.camera, points) > before[other] + 0.01 for other in self.boxes if other != name):
            return False
        self.basis, self.posed, self.points = basis, self.solver.skeleton.pose(basis), points
        return True
