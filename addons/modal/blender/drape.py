# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How loose clothes, long hair, and beards hang on a posed figure, without a cloth simulation.

A part is **soft** where its script said so (`k.soft`), else where its material
is fabric or leather or its name says what it is; `k.hard` keeps a part rigid.
A soft part that hangs over several bones is not skinned: its shape is worked
out from the posed skeleton, by one of three rules.

- **skirt** (skirt, robe, gown, apron, kilt, coat tails): each side follows its
  own leg as a bent tube, blended across the middle, so it lies over both
  thighs when the figure sits and falls from the knees; where a thigh is level
  the section is pressed onto it. The nearer a thigh is to upright, the less it
  carries, so a gown drops with the hips in a curtsy.
- **hang** (cape, cloak, long hair, veil): it is held where it starts, at the
  shoulders or the head, and falls from there by its own weight, swept back by
  the pose's `wind`.
- **lie** (beard, scarf): its top goes with the head and the rest with the
  chest, so it lies on the chest when the head bows.

The caller then pushes every point out of the body and the seat (`pose_kit`),
which keeps cloth from sinking into them. Everything here is NumPy on points
and bone turns in the world, so it is tested without Blender.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

UP = np.array([0.0, 0.0, 1.0])
# The kinds of material that drape
SOFT = ("fabric", "leather", "cloth", "silk", "wool", "velvet", "hair", "fur")
# What a soft part's name says it does
RULES = {
    "skirt": "skirt robe gown dress kilt apron hem tunic sarong tails coattail coattails",
    "hang": "cape cloak hair mane veil ponytail braid tresses",
    "lie": "beard scarf necktie",
}
# How far below where it starts a part has to reach to hang, lie, or swing, as a share of the figure's height
LONG = 0.08
# Over what share of a thigh a skirt's bend at the knee and its join at the hip are rounded
ROUND = 0.3
# The angles off upright, in degrees, from which a thigh starts to carry a skirt and at which it carries it wholly
SWINGS = (10.0, 70.0)


@dataclass
class Body:
    """The figure's bones at rest, as (head, tail) in the world, and which way it faces."""

    bones: dict[str, tuple[np.ndarray, np.ndarray]]
    forward: np.ndarray
    height: float

    def head(self, name: str) -> np.ndarray:
        """Where a bone starts."""
        return self.bones[name][0]

    @property
    def left(self) -> np.ndarray:
        """The figure's own left."""
        return np.cross(UP, self.forward)


def smooth(value: np.ndarray) -> np.ndarray:
    """0 to 1 with a level start and end."""
    value = np.clip(value, 0.0, 1.0)
    return value * value * (3 - 2 * value)


def moved(turn: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Points carried by a bone's 4x4 turn from rest."""
    return points @ turn[:3, :3].T + turn[:3, 3]


def rule(words: set[str], material: str, forced: bool | None, points: np.ndarray, body: Body) -> str | None:
    """Which way a part drapes, or none where it is skinned as the rest.

    `words` are those of its name and group, `material` the first word of its material's name, and `forced` what
    its script said. A part that reaches the chest and both hands is a body in one piece, whatever it is made of.
    """
    if forced is False:
        return None
    named = next((kind for kind, listed in RULES.items() if words & set(listed.split())), None)
    if not (forced or material.lower() in SOFT or named):
        return None
    size = body.height
    low, high = points.min(axis=0), points.max(axis=0)
    spots = points[:: max(1, len(points) // 1500)]
    hands = [body.head(f"hand.{side}") for side in "LR"]
    hip = (body.head("thigh.L") + body.head("thigh.R")) / 2
    chest, neck = body.head("chest"), body.head("neck")
    if named != "hang" and high[2] > chest[2] and all(np.linalg.norm(spots - hand, axis=1).min() < 0.05 * size for hand in hands):
        return None
    if named == "skirt" or (named is None and surrounds(spots, body) and high[2] < chest[2]):
        return "skirt" if low[2] < hip[2] - LONG * size and low[2] < high[2] - LONG * size else None
    if named is None:
        behind = float(((spots - chest) @ body.forward).max()) < 0.02 * size
        if behind and high[2] > chest[2] and low[2] < hip[2] + LONG * size:
            named = "hang"
        elif forced and low[2] < hip[2] - LONG * size:
            named = "skirt"
        elif forced and high[2] > neck[2]:
            named = "lie" if float(((spots - neck) @ body.forward).max()) > 0 else "hang"
    if named == "hang":
        return named if low[2] < min(high[2], neck[2] + 0.1 * size) - LONG * size else None
    if named == "lie":
        return named if low[2] < neck[2] - 0.03 * size else None
    return None


def surrounds(points: np.ndarray, body: Body) -> bool:
    """Whether a part closes round both legs together: its lower end has points before and behind the gap between them."""
    low = points[:, 2].min()
    hip = (body.head("thigh.L") + body.head("thigh.R")) / 2
    apart = abs(float((body.head("thigh.L") - hip) @ body.left))
    ring = points[points[:, 2] < low + 0.1 * body.height]
    middle = ring[np.abs((ring - hip) @ body.left) < 0.5 * apart]
    if not len(middle):
        return False
    ahead = (middle - hip) @ body.forward
    return bool(ahead.max() > 0.04 * body.height and ahead.min() < -0.04 * body.height)


def between(one: np.ndarray, other: np.ndarray) -> np.ndarray:
    """The smallest rotation taking the direction `one` to `other`, for each row."""
    one = one / np.linalg.norm(one, axis=-1, keepdims=True)
    other = other / np.linalg.norm(other, axis=-1, keepdims=True)
    one = np.broadcast_to(one, other.shape)
    axis = np.cross(one, other)
    cos = np.clip((one * other).sum(axis=-1), -0.999999, 1.0)
    cross = np.zeros((len(other), 3, 3))
    cross[:, 0, 1], cross[:, 0, 2], cross[:, 1, 2] = -axis[:, 2], axis[:, 1], -axis[:, 0]
    cross -= cross.transpose(0, 2, 1)
    return np.eye(3) + cross + cross @ cross / (1 + cos)[:, None, None]


def along_leg(points: np.ndarray, body: Body, turns: dict, side: str, radius: float) -> np.ndarray:
    """The part of a skirt below the hips bent along one leg, pressed onto the thigh where it lies level."""
    hip, knee, ankle = body.head(f"thigh.{side}"), body.head(f"shin.{side}"), body.head(f"foot.{side}")
    hip_now = moved(turns[f"thigh.{side}"], hip)
    knee_now = moved(turns[f"thigh.{side}"], knee)
    ankle_now = moved(turns[f"shin.{side}"], ankle)

    def unit(vector: np.ndarray) -> np.ndarray:
        return vector / max(float(np.linalg.norm(vector)), 1e-9)

    thigh, shin = float(np.linalg.norm(knee - hip)), float(np.linalg.norm(ankle - knee))
    depth = np.maximum(hip[2] - points[:, 2], 0.0) * thigh / max(float(hip[2] - knee[2]), 1e-6)
    band = ROUND * thigh
    one, two = unit(knee_now - hip_now), unit(ankle_now - knee_now)
    at = smooth((depth - (thigh - band)) / (2 * band))[:, None]
    tangent = one * (1 - at) + two * at
    place = np.where(depth[:, None] < thigh, hip_now + one * depth[:, None], knee_now + two * (depth - thigh)[:, None])
    # Round the corner at the knee
    near = np.clip(1 - np.abs(depth - thigh) / band, 0.0, 1.0)[:, None]
    place += (two - one) * band * near * near / 4
    rest_one, rest_two = unit(knee - hip), unit(ankle - knee)
    rest = np.where(depth[:, None] < thigh, hip + rest_one * depth[:, None], knee + rest_two * ((depth - thigh) * min(shin / max(thigh, 1e-6), 1.0))[:, None])
    rest[:, 2] = points[:, 2]
    offset = points - rest
    yaw = turns["hips"][:3, :3]
    carried = offset @ yaw.T
    turn = between(yaw @ rest_one, tangent)
    carried = np.einsum("nij,nj->ni", turn, carried)
    tangent = tangent / np.linalg.norm(tangent, axis=1, keepdims=True)
    lie = 1 - np.abs(tangent[:, 2])
    above = UP - tangent * tangent[:, 2:3]
    above /= np.maximum(np.linalg.norm(above, axis=1, keepdims=True), 1e-9)
    high = (carried * above).sum(axis=1)
    pressed = np.clip(high, -radius, radius)
    return place + carried + above * ((pressed - high) * lie)[:, None]


def skirt(points: np.ndarray, body: Body, turns: dict, radius: float) -> np.ndarray:
    """A skirt, robe, or apron: by the trunk above the hips, by both legs below."""
    hip = (body.head("thigh.L") + body.head("thigh.R")) / 2
    apart = max(abs(float((body.head("thigh.L") - hip) @ body.left)), 1e-6)
    sideways = (points - hip) @ body.left
    share = smooth(sideways / (2 * apart) + 0.5)[:, None]
    trunk = moved(turns["hips"], points)
    sides = []
    for side in "LR":
        thigh = body.bones[f"thigh.{side}"]
        now = turns[f"thigh.{side}"][:3, :3] @ (thigh[1] - thigh[0])
        raised = math.degrees(math.acos(float(np.clip(-now[2] / max(float(np.linalg.norm(now)), 1e-9), -1.0, 1.0))))
        # A thigh that is nearly upright stirs a skirt without carrying it
        carries = float(smooth(np.array((raised - SWINGS[0]) / (SWINGS[1] - SWINGS[0]))))
        sides.append(trunk + (along_leg(points, body, turns, side, radius) - trunk) * carries)
    legs = sides[0] * share + sides[1] * (1 - share)
    for upper in ("spine", "chest"):
        if upper in turns:
            start, end = body.head(upper)[2], body.head(upper)[2] + 0.06 * body.height
            weight = smooth((points[:, 2] - start) / max(end - start, 1e-6))[:, None]
            trunk = trunk * (1 - weight) + moved(turns[upper], points) * weight
    band = ROUND * float(np.linalg.norm(body.head("shin.L") - body.head("thigh.L")))
    below = smooth((hip[2] + 0.3 * band - points[:, 2]) / (1.3 * band))[:, None]
    return trunk * (1 - below) + legs * below


def hang(points: np.ndarray, body: Body, turns: dict, wind: float) -> np.ndarray:
    """A cape or long hair: held where it starts and fallen from there, swept back by `wind` degrees."""
    top = points[:, 2].max()
    neck = body.head("neck")
    bone = "head" if top > neck[2] + 0.05 * body.height else "chest"
    start = min(top - 0.04 * body.height, neck[2] + (0.05 if bone == "head" else 0.0) * body.height)
    near = points[points[:, 2] > start - 0.03 * body.height]
    anchor = points.copy()
    anchor[:, 2] = start
    back = -body.forward
    rest_back = float(np.median((near - neck) @ back)) if len(near) else 0.0
    anchor += back * (rest_back - (points - neck) @ back)[:, None]
    held = turns[bone]
    anchored = moved(held, anchor)
    facing = held[:3, :3] @ body.forward
    facing[2] = 0.0
    size = float(np.linalg.norm(facing))
    facing = body.forward if size < 1e-6 else facing / size
    offset = ((points - anchor) @ back)[:, None] * -facing
    depth = np.maximum(start - points[:, 2], 0.0)
    angle = np.radians(wind)
    fall = -UP * np.cos(angle) - facing * np.sin(angle)
    loose = anchored + offset + depth[:, None] * fall
    weight = smooth((start - points[:, 2]) / (0.18 * body.height))[:, None]
    return moved(held, points) * (1 - weight) + loose * weight


def lie(points: np.ndarray, body: Body, turns: dict) -> np.ndarray:
    """A beard or a scarf: its top with the head, the rest on the chest."""
    neck = body.head("neck")[2]
    weight = smooth((points[:, 2] - (neck - 0.07 * body.height)) / (0.12 * body.height))[:, None]
    return moved(turns["chest"], points) * (1 - weight) + moved(turns["head"], points) * weight


def posed(kind: str, points: np.ndarray, body: Body, turns: dict, radius: float = 0.0, wind: float = 0.0) -> np.ndarray:
    """A draped part's points for a pose. `turns` are each bone's 4x4 turn from rest, `radius` a thigh's with the cloth on it."""
    if kind == "skirt":
        return skirt(points, body, turns, radius)
    if kind == "hang":
        return hang(points, body, turns, wind)
    return lie(points, body, turns)
