# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A pose said in body terms, turned into a rig's bone rotations: a humanoid's or a four-legged animal's.

A **pose** is what a person would say, as a small table (`poses.json` holds
named ones, each only a place to start):

    {"hips":  {"height": 0.6, "forward": 0, "side": 0, "lean": 20, "roll": 0, "turn": 0},
     "torso": {"bend": 15, "side": 0, "twist": 30},
     "head":  {"look": "up left"}  or  {"nod": 10, "turn": 40, "tilt": 0},
     "left_hand":  {"to": "right_shoulder"}  or  {"at": [out, forward, up]},  "shape": "fist", "palm": "down", "elbow": "out",
     "right_foot": {"at": [out, forward, up], "turn": 15, "point": 20, "knee": "out"},
     "weight": "left", "air": false, "seat": false, "wind": 0}

**Measures.** `height` is the hips' as a share of their standing height;
`forward` and `side` (to the character's left) are shares of the body's
height. A hand's `at` is from its shoulder in arm lengths, a foot's from the
floor under its hip in leg lengths, each `[out, forward, up]` with out away
from the body's middle, so one table means the same on a child, a giant, a
left hand, and a right. Angles are degrees: `lean` and `bend` and `nod` go
forward and down, `side`, `roll`, `tilt`, and `turn` to the character's left.

**Solving** is direct, with no search, so it is the same every time and takes
milliseconds. Every bone's turn is set against the character's own axes, so
a rig's rest pose (T, A, or arms down) and its bones' own axes do not matter.
The trunk turns first; each limb is then solved as two segments reaching a
place, its joint toward a pole, never past straight nor folded flat, which is
what keeps elbows and knees bending the right way. A hand or foot left unsaid
hangs or stands. The body is set down on its lowest part unless it is in the
air or on a seat, `seat` says something holds it up, `wind` is how far back, in degrees, long hair and capes are swept, and a hand that would pass through the trunk, the head, or a leg is moved
out until it does not.

A **four-legged** body (`quadruped`) is read from the shape of its skeleton
alone: the four chains that reach the floor, the spine between them, the neck
and head at the end away from the tail. Its pose has `body`
(`height`, `pitch` nose down, `roll`), `head`, `tail` (`lift`, `sway`), and
`front_left`, `front_right`, `hind_left`, `hind_right` paws, each `at`
`[out, forward, up]` from where it stands, in leg lengths.

Everything here is NumPy on `pose_math`'s skeleton, so it is tested without
Blender; `pose_kit.py` reads the rig and writes the answer back.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import pose_math
from pose_math import rotation, unit

NAMED = Path(__file__).with_name("poses.json")
SIDE_NAMES = {"L": "left", "R": "right"}
QUADRUPED_LEGS = ("front_left", "front_right", "hind_left", "hind_right")
# The most a trunk bends each way, and a head and neck together turn, in degrees
TRUNK_MOST, HEAD_MOST = (90.0, 45.0, 70.0), (60.0, 80.0, 40.0)
# The least of a limb's two lengths' sum that lies between its ends: the joint folds to about 150 degrees
FOLDED = 0.27
# How many times a hand is moved out of what it runs into, and how far each time, as a share of the body's height
PUSHES, PUSH = 10, 0.012
# How deep a hand may be in what it was not asked to touch, and in what it was, as shares of the body's height
BRUSHES, RESTS = 0.012, 0.03
# The share of a hand's roll that its forearm takes, as a wrist cannot roll alone
FOREARM_ROLL = 0.75
# How high above the floor a tail is kept, as a share of the standing height; how far it is raised at a time, in degrees, and how often
TAIL_CLEAR, TAIL_STEP, TAIL_TRIES = 0.08, 8.0, 14
# A look's words as (nod, turn)
LOOKS = {"up": (-30.0, 0.0), "down": (30.0, 0.0), "left": (0.0, 45.0), "right": (0.0, -45.0), "ahead": (0.0, 0.0)}
# Where a hand touches: a mark of the rig, and which way off it the hand stays (out, forward, up of the toucher's side)
TOUCHES = {
    "head": ("head", (0.6, 0.5, 0.6)), "face": ("nose", (0.0, 1.0, 0.0)), "chin": ("chin", (0.0, 1.0, -0.2)), "forehead": ("head_top", (0.0, 1.0, -0.4)),
    "ear": ("ear", (1.0, 0.2, 0.0)), "chest": ("chest", (0.0, 1.0, 0.0)), "belly": ("pelvis", (0.0, 1.0, 0.5)), "shoulder": ("shoulder", (0.0, 1.0, 0.5)),
    "elbow": ("elbow", (0.0, 1.0, 0.0)), "hip": ("hip", (1.0, 0.0, 1.0)), "knee": ("knee", (0.0, 1.0, 0.3)), "ankle": ("ankle", (0.3, 1.0, 0.3)),
    "hand": ("wrist", (0.0, 1.0, 0.0)), "thigh": ("hip", (0.3, 1.0, 0.3)),
}


class Unknown(ValueError):
    """What a pose says that this does not know, as a sentence."""


def named() -> dict:
    """The named poses, by kind of body."""
    return json.loads(NAMED.read_text())


def merged(base: dict, over: dict) -> dict:
    """`base` with what `over` says in its place, part by part."""
    out = dict(base)
    for key, value in over.items():
        out[key] = merged(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def resolved(asked: object, kind: str) -> dict:
    """A pose asked for by name, as a table, or as a table over a named one (`{"pose": "sprint", ...}`).

    Raises:
        Unknown: for a name the kind of body has no pose of, or a key it does not know.
    """
    library = named()[kind]
    table = {"pose": asked} if isinstance(asked, str) else dict(asked)
    name = table.pop("pose", None)
    if name is not None and name not in library:
        raise Unknown(f"There is no {kind} pose called {name!r}. The named ones are {', '.join(library)}; or give a table of the body's parts.")
    pose = merged(library.get(name, {}), table)
    known = {"body", "head", "tail", "air", "wind", *QUADRUPED_LEGS} if kind == "quadruped" else {"hips", "torso", "head", "air", "weight", "seat", "wind"} | {
        f"{side}_{part}" for side in SIDE_NAMES.values() for part in ("hand", "foot")
    }
    if set(pose) - known:
        raise Unknown(f"A {kind} pose has {', '.join(sorted(known))}, not {', '.join(sorted(set(pose) - known))}.")
    return pose


def frame(along: np.ndarray, toward: np.ndarray) -> np.ndarray:
    """The axes of a direction and the side of it that `toward` is on, as a rotation's columns."""
    first = unit(along)
    second = toward - first * float(toward @ first)
    if np.linalg.norm(second) < 1e-6:
        spare = np.array([1.0, 0.0, 0.0]) if abs(first[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        second = spare - first * float(spare @ first)
    second = unit(second)
    return np.stack([first, second, np.cross(first, second)], axis=1)


def aimed(rest_along: np.ndarray, rest_side: np.ndarray, along: np.ndarray, side: np.ndarray) -> np.ndarray:
    """The turn from rest that points `rest_along` to `along` with `rest_side` on `side`'s half."""
    return frame(along, side) @ frame(rest_along, rest_side).T


def reach(root: np.ndarray, target: np.ndarray, one: float, two: float, pole: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where the middle and end of a two-segment limb fall when its end reaches for `target`, its joint toward `pole`."""
    way = target - root
    distance = min(max(float(np.linalg.norm(way)), FOLDED * (one + two)), 0.999 * (one + two))
    first = unit(way) if np.linalg.norm(way) > 1e-9 else unit(-pole)
    along = (one * one - two * two + distance * distance) / (2 * distance)
    off = math.sqrt(max(0.0, one * one - along * along))
    side = pole - first * float(pole @ first)
    if np.linalg.norm(side) < 1e-6:
        side = frame(first, np.array([0.3, 0.5, 0.8]))[:, 1]
    return root + first * along + unit(side) * off, root + first * distance


@dataclass
class Posed:
    """A solved pose: the basis of each bone, what each limb was asked to reach, and what could not be met."""

    basis: list[np.ndarray]
    reached: dict[str, tuple[np.ndarray, np.ndarray]] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


class Turns:
    """A skeleton being posed by each bone's turn from rest, in the armature's space."""

    def __init__(self, skeleton: pose_math.Skeleton, along: list[np.ndarray]) -> None:
        self.skeleton = skeleton
        self.rest = [pose_math.orthonormal(matrix[:3, :3]) for matrix in skeleton.rest]
        # Each bone's direction at rest, and each one's turn and the shift of its head where the pose says
        self.along = [self.rest[i] @ along[i] for i in range(len(skeleton.names))]
        self.turns: dict[int, np.ndarray] = {}
        self.shifts: dict[int, np.ndarray] = {}

    def solved(self) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """The posed matrices and the basis that gives them; a bone the pose does not say follows its parent."""
        skeleton = self.skeleton
        posed: list = [None] * len(skeleton.names)
        basis = skeleton.rest_basis()
        for bone in skeleton.order:
            parent = skeleton.parents[bone]
            base = skeleton.local[bone] if parent < 0 else posed[parent] @ skeleton.local[bone]
            matrix = base.copy()
            if bone in self.turns:
                matrix[:3, :3] = self.turns[bone] @ skeleton.rest[bone][:3, :3]
            if bone in self.shifts:
                matrix[:3, 3] += self.shifts[bone]
            posed[bone] = matrix
            basis[bone] = np.linalg.inv(base) @ matrix
        return posed, basis

    def head(self, bone: int) -> np.ndarray:
        """Where a bone's head is under the turns set so far."""
        return self.solved()[0][bone][:3, 3]


class Humanoid:
    """Poses a two-legged rig that `pose_math.classify` named."""

    def __init__(self, solver: pose_math.Solver) -> None:
        self.solver, self.skeleton, self.rig = solver, solver.skeleton, solver.rig
        self.up, self.forward, self.left = self.rig.up, self.rig.forward, self.rig.left
        self.rest = self.skeleton.pose(self.skeleton.rest_basis())
        missing = [role for role in ("hips", *(f"{part}.{side}" for part in ("upper_arm", "forearm", "hand", "thigh", "shin", "foot") for side in "LR"))
                   if role not in self.rig.roles]
        if missing:
            raise Unknown(f"The rig has no bone for {', '.join(missing)}: delete its armature in a copy of the file and run pose on that, which makes one from the shape.")
        low = [self.at(f"ankle.{side}") @ self.up for side in "LR"] + [self.at(f"toe.{side}") @ self.up for side in "LR"]
        # The floor under the figure at rest, in armature space
        self.floor = float(min(low)) - 0.02 * self.tall()

    def at(self, mark: str, posed: list | None = None) -> np.ndarray:
        """Where a mark of the rig is, in armature space."""
        point = self.solver.marks[mark]
        return ((self.rest if posed is None else posed)[point.bone] @ np.append(point.offset, 1))[:3]

    def tall(self) -> float:
        """The figure's height in armature space."""
        heads = np.array([matrix[:3, 3] for matrix in self.rest]) @ self.up
        return float(np.ptp(heads)) * 1.08

    def bone(self, role: str) -> int | None:
        """The bone of a role, or none."""
        name = self.rig.roles.get(role)
        return None if name is None else self.skeleton.index[name]

    def about(self, lean: float, side: float, turn: float) -> np.ndarray:
        """A turn said the body's way: leaning forward, tipping to the left, and turning to the left, in degrees."""
        return (rotation(self.up * math.radians(turn)) @ rotation(self.forward * math.radians(-side)) @ rotation(self.left * math.radians(lean)))

    def direction(self, side: str, value) -> np.ndarray:
        """`[out, forward, up]` or a word for one side of the body, in armature space."""
        out = self.left if side == "L" else -self.left
        words = {"out": (1, 0, 0), "in": (-1, 0, 0), "forward": (0, 1, 0), "back": (0, -1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}
        if isinstance(value, str):
            chosen = [words.get(word) for word in value.split()]
            if not chosen or None in chosen:
                raise Unknown(f"A direction is {', '.join(words)}, or [out, forward, up], not {value!r}.")
            value = np.sum(chosen, axis=0)
        a, b, c = (float(v) for v in value)
        return out * a + self.forward * b + self.up * c

    def trunk(self, turns: Turns, pose: dict) -> None:
        """The hips, spine, neck, and head."""
        hips_said, torso, head = pose.get("hips", {}), pose.get("torso", {}), dict(pose.get("head", {}))
        hips = self.bone("hips")
        base = self.about(hips_said.get("lean", 0), hips_said.get("roll", 0), hips_said.get("turn", 0))
        turns.turns[hips] = base
        standing = float(self.at("hip.L") @ self.up) - self.floor
        shift = self.up * standing * (float(hips_said.get("height", 1.0)) - 1.0)
        shift += (self.forward * float(hips_said.get("forward", 0)) + self.left * float(hips_said.get("side", 0))) * self.tall()
        weight = pose.get("weight")
        if weight in ("left", "right"):
            under = self.at(f"ankle.{weight[0].upper()}") - self.at("pelvis")
            shift += self.left * float(under @ self.left) * 0.75
        turns.shifts[hips] = shift
        spine = [self.skeleton.index[name] for name in self.rig.spine]
        bend, side, twist = (max(-most, min(most, float(torso.get(key, 0)))) for key, most in zip(("bend", "side", "twist"), TRUNK_MOST))
        chest = base
        for number, bone in enumerate(spine):
            share = (number + 1) / len(spine)
            turns.turns[bone] = chest = base @ self.about(bend * share, side * share, twist * share)
        nod, turn = 0.0, 0.0
        for word in str(head.pop("look", "")).split():
            if word not in LOOKS:
                raise Unknown(f"A look is {', '.join(LOOKS)}, not {word!r}.")
            nod, turn = nod + LOOKS[word][0], turn + LOOKS[word][1]
        nod, turn, tilt = (max(-most, min(most, float(head.get(key, fallback))))
                           for key, fallback, most in zip(("nod", "turn", "tilt"), (nod, turn, 0.0), HEAD_MOST))
        neck, skull = self.bone("neck"), self.bone("head")
        if neck is not None:
            turns.turns[neck] = chest @ self.about(nod * 0.4, tilt * 0.4, turn * 0.4)
        if skull is not None:
            turns.turns[skull] = chest @ self.about(nod, tilt, turn)
        for letter in "LR":
            clavicle = self.bone(f"clavicle.{letter}")
            if clavicle is not None:
                turns.turns[clavicle] = chest

    def limb(self, turns: Turns, bones: tuple[int, int, int], target: np.ndarray, pole: np.ndarray, hinge: np.ndarray) -> np.ndarray:
        """Turn a limb's two long bones so that its end reaches `target` with its joint toward `pole`; where the end falls.

        `hinge` is the direction at rest the lower bone folds toward, which keeps the joint a hinge. What it
        folds toward now is away from the pole for a knee, and toward the hand's side for an elbow.
        """
        upper, lower, end = bones
        posed, _ = turns.solved()
        root = posed[upper][:3, 3]
        one = float(np.linalg.norm(turns.rest[upper].T @ (self.rest[lower][:3, 3] - self.rest[upper][:3, 3])))
        two = float(np.linalg.norm(self.rest[end][:3, 3] - self.rest[lower][:3, 3]))
        joint, tip = reach(root, target, one, two, pole)
        rest_one = self.rest[lower][:3, 3] - self.rest[upper][:3, 3]
        rest_two = self.rest[end][:3, 3] - self.rest[lower][:3, 3]
        fold = -(pole - unit(tip - root) * float(pole @ unit(tip - root)))
        # The bend plane's normal holds the roll: it is never along either segment, as the fold itself can be
        rest_normal, normal = np.cross(rest_one + rest_two, hinge), np.cross(tip - root, fold)
        turns.turns[upper] = aimed(rest_one, rest_normal, joint - root, normal)
        turns.turns[lower] = aimed(rest_two, rest_normal, tip - joint, normal)
        return tip

    def leg(self, turns: Turns, side: str, said: dict) -> tuple[np.ndarray, np.ndarray]:
        """One leg and its foot; where the ankle was asked to be and where it is."""
        thigh, shin, foot = (self.bone(f"{role}.{side}") for role in ("thigh", "shin", "foot"))
        length = float(np.linalg.norm(self.at(f"knee.{side}") - self.at(f"hip.{side}")) + np.linalg.norm(self.at(f"ankle.{side}") - self.at(f"knee.{side}")))
        ankle = self.at(f"ankle.{side}")
        ankle_high = float(ankle @ self.up) - self.floor
        given = said.get("at", [0, 0, 0])
        posed = turns.solved()[0]
        hip = posed[thigh][:3, 3]
        under = hip - self.up * (float(hip @ self.up) - self.floor - ankle_high)
        aside = self.left * float((ankle - self.at(f"hip.{side}")) @ self.left)
        target = under + aside + self.direction(side, given) * length
        pole = self.direction(side, said.get("knee", [0.1, 1, 0]))
        tip = self.limb(turns, (thigh, shin, foot), target, pole, -self.forward)
        yaw = float(said.get("turn", 0)) * (1 if side == "L" else -1)
        flat = self.about(0, 0, yaw) @ self.about(0, 0, self.heading(turns))
        if float(given[2]) > 0.08 and "point" not in said:
            turned = turns.turns[shin]
        else:
            turned = flat @ rotation(self.left * math.radians(float(said.get("point", 0))))
        turns.turns[foot] = turned
        toe = self.bone(f"toe.{side}")
        if toe is not None:
            turns.turns[toe] = turned
        return target, tip

    def heading(self, turns: Turns) -> float:
        """How far the hips are turned to the left, in degrees."""
        ahead = turns.turns[self.bone("hips")] @ self.forward
        if abs(float(ahead @ self.up)) > 0.9:
            return 0.0
        return math.degrees(math.atan2(float(ahead @ self.left), float(ahead @ self.forward)))

    def arm(self, turns: Turns, side: str, said: dict, push: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """One arm and its hand; where the wrist was asked to be and where it is."""
        upper, lower, hand = (self.bone(f"{role}.{side}") for role in ("upper_arm", "forearm", "hand"))
        posed = turns.solved()[0]
        shoulder = posed[upper][:3, 3]
        length = float(np.linalg.norm(self.at(f"elbow.{side}") - self.at(f"shoulder.{side}")) + np.linalg.norm(self.at(f"wrist.{side}") - self.at(f"elbow.{side}")))
        carried = turns.turns.get(turns.skeleton.parents[upper], turns.turns[self.bone("hips")])
        if "point" in said:
            target = np.asarray(said["point"], dtype=float)
        elif "to" in said:
            word = str(said["to"])
            place, _, rest = word.partition("_")
            other = {"left": "L", "right": "R"}.get(place, "")
            part = rest if other else word
            if part == "floor":
                target = shoulder + self.direction(side, [0.2, 0.2, 0]) * length
                target = target - self.up * (float(target @ self.up) - self.floor - 0.03 * self.tall())
            elif part in TOUCHES:
                mark, off = TOUCHES[part]
                mark = f"{mark}.{other or side}" if f"{mark}.{other or side}" in self.solver.marks else mark
                away = self.direction(other or side, off)
                if part in ("chest", "belly", "shoulder", "face", "chin", "forehead"):
                    away = carried @ away
                spot = self.at(mark, posed)
                if part == "thigh":
                    spot = (spot + self.at(f"knee.{other or side}", posed)) / 2
                # The wrist stands a hand's length short of what the fingers touch, a little to its own side so two hands do not meet
                target = spot + unit(away) * 0.07 * self.tall() + self.direction(side, [0.025, 0, 0]) * self.tall()
            else:
                raise Unknown(f"A hand goes to floor, {', '.join(TOUCHES)} (with left_ or right_), not {word!r}.")
        else:
            target = shoulder + carried @ self.direction(side, said.get("at", [0.1, 0.03, -0.98])) * length
        target = target + push
        pole = carried @ self.direction(side, said.get("elbow", [0.55, -0.7, -0.25]))
        tip = self.limb(turns, (upper, lower, hand), target, pole, self.forward)
        along = unit(turns.turns[lower] @ (self.rest[hand][:3, 3] - self.rest[lower][:3, 3]))
        palm = self.solver.rest_direction(f"palm.{side}")
        rest_palm = turns.rest[palm[0]] @ palm[1]
        wanted = self.direction(side, said.get("palm", "in"))
        wanted = wanted if "palm" in said else carried @ wanted
        if np.linalg.norm(np.cross(wanted, along)) < 0.3:
            wanted = -self.up if np.linalg.norm(np.cross(self.up, along)) > 0.3 else self.forward
        turns.turns[hand] = aimed(turns.along[hand], rest_palm, along, wanted)
        relative = turns.turns[hand] @ turns.turns[lower].T
        axis_angle = pose_math.rotation_vector(relative)
        angle = float(np.linalg.norm(axis_angle))
        if angle > 1e-6:
            roll = 2 * math.atan2(math.sin(angle / 2) * float(unit(axis_angle) @ along), math.cos(angle / 2))
            turns.turns[lower] = rotation(along * roll * FOREARM_ROLL) @ turns.turns[lower]
        for finger in pose_math.FINGERS:
            for name in self.rig.fingers.get(f"{finger}.{side}", []):
                turns.turns.pop(self.skeleton.index[name], None)
        return target, tip

    def lowest(self, posed: list[np.ndarray]) -> float:
        """The height of the lowest flesh of the body, in armature space."""
        scale = float(np.linalg.norm(self.solver.world[:3, :3], axis=0).mean())
        low = [float(self.at(f"toe.{side}", posed) @ self.up) - 0.015 * self.tall() for side in "LR"]
        for bone, span in self.solver.spans.items():
            radius = self.solver.radii[bone] / scale
            matrix = posed[bone]
            for end in (matrix[:3, 3], matrix[:3, 3] + matrix[:3, :3] @ span):
                low.append(float(end @ self.up) - radius)
        return min(low)

    def deep(self, posed: list[np.ndarray], side: str) -> float:
        """How far one arm's forearm and hand are inside another part, as a share of the body's height."""
        mine = {f"{SIDE_NAMES[side]} {part}" for part in ("hand", "forearm")}
        pairs = [(a, b) for a, held in self.solver.parts_of.items() if held in mine
                 for b, other in self.solver.parts_of.items() if other not in mine and not pose_math.joined(held, other) and "upper arm" not in other]
        depths = self.solver.clip_depths(posed, pairs)
        return float(depths.max(initial=0.0)) / self.solver.height

    def sit(self, turns: Turns, seat: dict) -> None:
        """Move the hips so that the thighs rest on a seat: `top` is its height in armature space, `radius` a thigh's."""
        hips = self.bone("hips")
        hip = turns.solved()[0][self.bone("thigh.L")][:3, 3]
        turns.shifts[hips] = turns.shifts.get(hips, 0) + self.up * (seat["top"] + seat["radius"] - float(hip @ self.up))

    def seated_foot(self, turns: Turns, side: str) -> dict:
        """Where a foot goes before a seat: on the floor ahead of the knee, or hanging where the seat is too high."""
        hip = turns.solved()[0][self.bone(f"thigh.{side}")][:3, 3]
        thigh = float(np.linalg.norm(self.at(f"knee.{side}") - self.at(f"hip.{side}")))
        shin = float(np.linalg.norm(self.at(f"ankle.{side}") - self.at(f"knee.{side}")))
        drop = float(hip @ self.up) - float(self.at(f"ankle.{side}") @ self.up)
        forward = 0.95 * thigh + 0.6 * math.sqrt(max(0.0, shin * shin - min(max(drop, 0.0), shin) ** 2))
        return {"at": [0.08, forward / (thigh + shin), max(0.0, drop - shin) / (thigh + shin)]}

    def solve(self, pose: dict) -> Posed:
        """The rig's basis for a pose."""
        turns = Turns(self.skeleton, self.solver.along)
        self.trunk(turns, pose)
        out = Posed([])
        seat = pose.get("seat")
        sat = isinstance(seat, dict)
        if sat:
            self.sit(turns, seat)
        for side in "LR":
            said = pose.get(f"{SIDE_NAMES[side]}_foot", {})
            if sat:
                said = {**said, **self.seated_foot(turns, side)}
            out.reached[f"{SIDE_NAMES[side]}_foot"] = self.leg(turns, side, said)
        if not pose.get("air") and not sat:
            turns.shifts[self.bone("hips")] += self.up * (self.floor - self.lowest(turns.solved()[0]))
        # The hand that rests on the other is solved after it
        order = sorted("LR", key=lambda side: any(word in str(pose.get(f"{SIDE_NAMES[side]}_hand", {}).get("to", "")) for word in ("hand", "elbow")))
        for side in order:
            said = pose.get(f"{SIDE_NAMES[side]}_hand", {})
            push = np.zeros(3)
            for attempt in range(PUSHES + 1):
                target, tip = self.arm(turns, side, said, push)
                posed = turns.solved()[0]
                if self.deep(posed, side) <= (RESTS if "to" in said else BRUSHES) or attempt == PUSHES:
                    break
                chest = turns.turns.get(turns.skeleton.parents[self.bone(f"upper_arm.{side}")], np.eye(3))
                push += chest @ self.direction(side, [0.6, 1.0, 0.15]) * PUSH * self.tall()
            out.reached[f"{SIDE_NAMES[side]}_hand"] = target, tip
        _, out.basis = turns.solved()
        for side in "LR":
            shape = pose.get(f"{SIDE_NAMES[side]}_hand", {}).get("shape", "relaxed")
            out.basis = self.solver.curl(out.basis, side, {"hold": "grip"}.get(shape, shape))
        return out


# Chains that ride the body and are no part of the neck or tail
APPENDAGES = ("ear", "antenna", "horn", "wing", "mane")


@dataclass
class Beast:
    """A four-legged skeleton as read from its shape: each chain is bone numbers from the body outward."""

    forward: np.ndarray
    left: np.ndarray
    up: np.ndarray
    legs: dict[str, list[int]]
    spine: list[int]
    neck: list[int]
    tail: list[int]


def quadruped(skeleton: pose_math.Skeleton, world: np.ndarray) -> Beast | None:
    """The legs, spine, neck, and tail of a four-legged skeleton, or none where it is not one.

    The legs are the four chains that end lowest, each climbed to where it forks off the body; fore and hind
    are told by where they stand along the body, whose head end is the one away from a bone named tail, else
    the higher of the two ends.
    """
    up = unit(np.linalg.inv(world[:3, :3]) @ np.array([0.0, 0.0, 1.0]))
    count = len(skeleton.names)
    heads = np.array([matrix[:3, 3] for matrix in skeleton.rest])
    tips = np.array([heads[i] + skeleton.rest[i][:3, 1] * skeleton.lengths[i] for i in range(count)])
    children = [[child for child, parent in enumerate(skeleton.parents) if parent == bone] for bone in range(count)]
    height = tips @ up
    span = float(np.ptp(np.concatenate([heads @ up, height]))) or 1.0
    floor = float(min(height.min(), (heads @ up).min()))

    def size(bone: int) -> int:
        return 1 + sum(size(child) for child in children[bone])

    legs = []
    for leaf in sorted((i for i in range(count) if not children[i] and height[i] < floor + 0.15 * span), key=lambda i: height[i]):
        chain = [leaf]
        while skeleton.parents[chain[0]] >= 0 and len(children[skeleton.parents[chain[0]]]) == 1:
            chain.insert(0, skeleton.parents[chain[0]])
        tail = any("tail" in skeleton.names[bone].lower() for bone in chain)
        if not tail and len(chain) >= 2 and heads[chain[0]] @ up > floor + 0.2 * span and size(chain[0]) == len(chain):
            legs.append(chain)
    if len(legs) < 4:
        return None
    # A tail or a trailing wing may reach near the floor too: the legs are the four that reach lowest
    legs = legs[:4]
    roots = np.array([heads[leg[0]] for leg in legs])
    flat = roots - np.outer(roots @ up, up)
    flat -= flat.mean(axis=0)
    used = {bone for leg in legs for bone in leg}
    ends = [i for i in range(count) if not children[i] and i not in used]
    tailed = [i for i in range(count) if "tail" in skeleton.names[i].lower() and i not in used]
    middle = roots.mean(axis=0)
    # Toward the head, roughly: away from the tail, else toward the end that stands highest
    if tailed:
        hint = middle - tips[tailed].mean(axis=0)
    else:
        hint = tips[max(ends, key=lambda i: float((tips[i] - middle) @ up))] - middle if ends else np.zeros(3)
    hint = hint - up * float(hint @ up)
    # The body runs along one of the two axes of where its legs stand; a wide stance makes it the shorter one
    axes = np.linalg.svd(flat)[2][:2]
    ahead = unit(max(axes, key=lambda axis: abs(float(axis @ hint))))
    ahead = -ahead if float(ahead @ hint) < 0 else ahead
    left = np.cross(up, ahead)
    named_legs = {}
    order = sorted(range(4), key=lambda i: -float(roots[i] @ ahead))
    for prefix, pair in (("front", order[:2]), ("hind", order[2:])):
        one, other = sorted(pair, key=lambda i: -float(roots[i] @ left))
        named_legs[f"{prefix}_left"], named_legs[f"{prefix}_right"] = legs[one], legs[other]

    def path(bone: int) -> list[int]:
        chain = [bone]
        while skeleton.parents[chain[0]] >= 0:
            chain.insert(0, skeleton.parents[chain[0]])
        return chain

    front_fork = skeleton.parents[named_legs["front_left"][0]]
    hind_fork = skeleton.parents[named_legs["hind_left"][0]]
    one, other = path(hind_fork), path(front_fork)
    shared = sum(1 for a, b in zip(one, other) if a == b)
    spine = one[shared - 1:][::-1] + other[shared:]
    body = used | set(spine)

    def appendage(bone: int) -> bool:
        return skeleton.names[bone].split(".")[0] in APPENDAGES

    def beyond(start: int, way: np.ndarray) -> list[int]:
        chain = []
        choices = [child for child in children[start] if child not in body and not appendage(child)]
        while choices:
            best = max(choices, key=lambda i: float((tips[i] - heads[start]) @ way) + size(i) * 1e-3 * span)
            if not chain and float((tips[best] - heads[start]) @ way) <= 0:
                break
            chain.append(best)
            choices = [child for child in children[best] if not appendage(child)]
        return chain

    return Beast(ahead, left, up, named_legs, spine, beyond(spine[-1], ahead), beyond(spine[0], -ahead))


class Quadruped:
    """Poses a four-legged rig that `quadruped` read."""

    def __init__(self, skeleton: pose_math.Skeleton, beast: Beast) -> None:
        self.skeleton, self.beast = skeleton, beast
        self.rest = skeleton.pose(skeleton.rest_basis())
        self.along = []
        children = [[child for child, parent in enumerate(skeleton.parents) if parent == bone] for bone in range(len(skeleton.names))]
        for bone in range(len(skeleton.names)):
            place = (np.linalg.inv(skeleton.rest[bone]) @ skeleton.rest[children[bone][0]])[:3, 3] if len(children[bone]) == 1 else None
            self.along.append(unit(place) if place is not None and np.linalg.norm(place) > 1e-6 else np.array([0.0, 1.0, 0.0]))

    def tip(self, bone: int, posed: list) -> np.ndarray:
        """Where a bone ends."""
        return posed[bone][:3, 3] + posed[bone][:3, :3] @ np.array([0.0, self.skeleton.lengths[bone], 0.0])

    def about(self, pitch: float, roll: float, turn: float) -> np.ndarray:
        """Nose down, tipped to the left, and turned to the left, in degrees."""
        beast = self.beast
        return rotation(beast.up * math.radians(turn)) @ rotation(beast.forward * math.radians(-roll)) @ rotation(beast.left * math.radians(pitch))

    def solve(self, pose: dict) -> Posed:
        """The rig's basis for a pose."""
        beast, skeleton = self.beast, self.skeleton
        turns = Turns(skeleton, self.along)
        up, floor = beast.up, min(float(self.tip(leg[-1], self.rest) @ beast.up) for leg in beast.legs.values())
        stand = float(np.mean([self.rest[leg[0]][:3, 3] @ up for leg in beast.legs.values()])) - floor
        said = pose.get("body", {})
        base = self.about(said.get("pitch", 0), said.get("roll", 0), said.get("turn", 0))
        root = beast.spine[0]
        while skeleton.parents[root] >= 0:
            root = skeleton.parents[root]
        middle = np.mean([self.rest[leg[0]][:3, 3] for leg in beast.legs.values()], axis=0)
        turns.turns[root] = base
        # About the body's middle, not the root bone's head
        turns.shifts[root] = (middle + base @ (self.rest[root][:3, 3] - middle)) - self.rest[root][:3, 3] + up * stand * (float(said.get("height", 1.0)) - 1.0)
        for bone in beast.spine:
            turns.turns[bone] = base @ self.about(float(said.get("arch", 0)) * (beast.spine.index(bone) / max(1, len(beast.spine) - 1) - 0.5), 0, 0)
        head = pose.get("head", {})
        for number, bone in enumerate(beast.neck):
            share = (number + 1) / len(beast.neck)
            turns.turns[bone] = base @ self.about(head.get("nod", 0) * share, head.get("tilt", 0) * share, head.get("turn", 0) * share)
        tail = pose.get("tail", {})
        lift = float(tail.get("lift", 0))
        # A tail a sitting body would put through the floor is raised until it lies above it
        for _ in range(TAIL_TRIES):
            for number, bone in enumerate(beast.tail):
                share = 0.5 + 0.5 * (number + 1) / len(beast.tail)
                turns.turns[bone] = base @ self.about(lift * share, 0, float(tail.get("sway", 0)) * share)
            posed = turns.solved()[0]
            if pose.get("air") or not beast.tail or min(float(self.tip(bone, posed) @ up) for bone in beast.tail) > floor + TAIL_CLEAR * stand:
                break
            lift += TAIL_STEP
        out = Posed([])
        targets = {}
        for name, leg in beast.legs.items():
            asked = pose.get(name, {})
            rest_end = self.tip(leg[-1], self.rest)
            length = sum(float(np.linalg.norm(self.tip(bone, self.rest) - self.rest[bone][:3, 3])) for bone in leg)
            out_way = beast.left if name.endswith("left") else -beast.left
            a, b, c = (float(v) for v in asked.get("at", [0, 0, 0]))
            end = rest_end + (out_way * a + beast.forward * b + up * c) * length
            # A raised body lifts the hip, not the paw
            end = end - up * min(0.0, float(end @ up) - floor)
            upper, lower, rest_of = leg[0], leg[1], leg[2:]
            paw = rotation(beast.left * math.radians(float(asked.get("fold", 0))))
            foot_at = self.rest[rest_of[0]][:3, 3] if rest_of else rest_end
            ankle = end - paw @ (rest_end - foot_at)
            posed = turns.solved()[0]
            hip = posed[upper][:3, 3]
            one = float(np.linalg.norm(self.rest[lower][:3, 3] - self.rest[upper][:3, 3]))
            two = float(np.linalg.norm(foot_at - self.rest[lower][:3, 3]))
            rest_one = self.rest[lower][:3, 3] - self.rest[upper][:3, 3]
            rest_two = foot_at - self.rest[lower][:3, 3]
            # The joint keeps to the side of the leg it is on at rest
            line = unit(foot_at - self.rest[upper][:3, 3])
            bent = rest_one - line * float(rest_one @ line)
            pole = unit(bent) if np.linalg.norm(bent) > 0.03 * (one + two) else beast.forward * (-1 if name.startswith("front") else 1)
            joint, tip = reach(hip, ankle, one, two, pole)
            # Legs swing in the body's sagittal plane, so its lateral axis holds their roll
            turns.turns[upper] = aimed(rest_one, beast.left, joint - hip, base @ beast.left)
            turns.turns[lower] = aimed(rest_two, beast.left, tip - joint, base @ beast.left)
            for bone in rest_of:
                turns.turns[bone] = paw
            targets[name] = end
        posed, out.basis = turns.solved()
        for name, leg in beast.legs.items():
            out.reached[name] = targets[name], self.tip(leg[-1], posed)
        if not pose.get("air"):
            trunk = [*beast.spine, *beast.neck]
            low = min(min(float(self.tip(leg[-1], posed) @ up) for leg in beast.legs.values()),
                      min(float(posed[bone][:3, 3] @ up) for bone in trunk) - 0.2 * stand)
            turns.shifts[root] = turns.shifts[root] + up * (floor - low)
            posed, out.basis = turns.solved()
            for name, leg in beast.legs.items():
                out.reached[name] = targets[name] + up * (floor - low), self.tip(leg[-1], posed)
        return out
