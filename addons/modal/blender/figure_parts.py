# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Where a figure's joints are and which of its parts each one moves, and whether a pose tore it.

**Joints said.** A figure built with the asset kit carries the joints its script
named (`asset_kit.joints`) on its root, in the script's own coordinates, so they
move and scale with the model. One side is mirrored to the other, and what was
not said is filled from what was (`skeleton`).

**Joints read from parts** (`guess`), where nobody said them. The trunk is the
largest middle part that reaches down to the legs; a leg is a run of touching
side parts that stands on the floor; an arm is a run of side parts that hangs
on the trunk; the neck is where the trunk ends, so a hat, big hair, ears, or a
big head are all above the shoulders whatever their size.

**Which bones a part may follow** (`allowed`) comes from what it is named
(`Sleeve`, `Beard`, `Belt`, `Boot`), then the name of its group, then where it
is: a part above the neck follows the head.

**A torn pose** (`Whole.torn`) is one where parts that hung together at rest
no longer do, where a part ends up far off what it covered, or where a surface
is stretched far past its rest shape. Draped parts (`drape`) are placed by
their own rules and are left out.
"""

from __future__ import annotations

import json
import re

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

# The joints of each body, the ones on a side given once for both
CENTRAL = {"humanoid": ("hips", "chest", "neck", "head", "top"), "quadruped": ("hips", "chest", "neck", "head", "nose")}
SIDED = {
    "humanoid": ("shoulder", "elbow", "wrist", "hand", "hip", "knee", "ankle", "toe"),
    "quadruped": ("shoulder", "elbow", "wrist", "paw", "hip", "knee", "ankle", "toe"),
}
# The words of a part's name that say what moves it, each said in the singular
WORDS = {
    "wing": "wing membrane",
    "head": "head face hair beard mustache moustache nose glasses goggle eye eyebrow brow mouth lip teeth tooth tongue cheek chin hat cap helmet "
            "crown hood horn antler snout muzzle beak bill forelock spike whisker visor pupil ear antenna",
    "mane": "mane",
    "neck": "neck throat collar scarf",
    "hips": "belt buckle",
    "hand": "hand mitten glove paw finger thumb",
    "arm": "arm sleeve flipper elbow cuff",
    "foot": "boot shoe foot feet toe sock hoof hooves",
    "leg": "leg thigh shin trouser pant knee ankle",
    "tail": "tail",
}
# Shares of the figure's height: how near parts touch, how far off the middle a side part lies, how near the floor a leg ends,
# and how near the trunk an arm hangs
TOUCH, ASIDE_BY, FLOORED, HANGS = 0.02, 0.005, 0.07, 0.04
# A torn pose: parts apart by more than `APART` shares of the height, and edges longer than `STRETCH` times their rest
# by more than `LONGER` of the height, over `MANY` of a mesh's edges and at least `FEW` of them
# How much farther from what it covered a part may end up, as a share of the height
OFF = 0.1
APART, STRETCH, LONGER, MANY, FEW = 0.04, 2.0, 0.015, 0.02, 12
# A part named by its group alone lies within this share of the height of the bones that name gives it
NEAR_GROUP = 0.15


class Unknown(ValueError):
    """Joints said wrongly, as a sentence that says how to say them."""


def checked(kind: str, named: dict, chains: dict | None) -> str:
    """The joints a script said, checked and written as JSON.

    Raises:
        Unknown: for a body, a joint, or a point that is not one.
    """
    if kind not in CENTRAL:
        raise Unknown(f"A body is humanoid or quadruped, not {kind!r}.")
    names = CENTRAL[kind] + SIDED[kind]
    wrong = sorted(set(named) - set(names))
    if wrong:
        raise Unknown(f"A {kind} has no joint {', '.join(wrong)}: its joints are {', '.join(names)}, and anything else is a chain (chains={{\"wing\": [base, tip]}}).")

    def point(value) -> list[float]:
        out = [float(v) for v in value]
        if len(out) != 3:
            raise Unknown(f"A joint is (x, y, z) in meters, not {value!r}.")
        return out

    links = {name: [point(value) for value in chain] for name, chain in (chains or {}).items()}
    if any(len(chain) < 2 for chain in links.values()):
        raise Unknown("A chain is at least two points, from where it leaves the body outward.")
    return json.dumps({"kind": kind, "joints": {name: point(value) for name, value in named.items()}, "chains": links})


def kit_root() -> bpy.types.Object | None:
    """The root of a model the asset kit built, or none."""
    return next((thing for thing in bpy.context.scene.objects if thing.get("asset_root")), None)


def said() -> dict | None:
    """The joints the model's script named, in its root's space, or none."""
    root = kit_root()
    return json.loads(root["asset_joints"]) if root is not None and root.get("asset_joints") else None


def mirrored(told: dict, height: float) -> tuple[dict[str, np.ndarray], dict[str, list[np.ndarray]]]:
    """Joints and chains for both sides: `shoulder.L` is the one on +X, the figure's own left when it faces -Y.

    A central joint sets the middle; without one it is at x 0. A chain that stands off the middle is one of a pair.
    """
    joints = {name: np.array(value) for name, value in told["joints"].items()}
    central = [point[0] for name, point in joints.items() if name in CENTRAL[told["kind"]]]
    middle = float(np.mean(central)) if central else 0.0

    def on(point: np.ndarray, side: int) -> np.ndarray:
        return np.array([middle + side * abs(point[0] - middle), point[1], point[2]])

    out: dict[str, np.ndarray] = {}
    for name, point in joints.items():
        if name in SIDED[told["kind"]]:
            out[f"{name}.L"], out[f"{name}.R"] = on(point, 1), on(point, -1)
        else:
            out[name] = point
    chains: dict[str, list[np.ndarray]] = {}
    for name, links in told["chains"].items():
        points = [np.array(value) for value in links]
        if np.mean([abs(point[0] - middle) for point in points]) > 0.02 * height:
            chains[f"{name}.L"], chains[f"{name}.R"] = [on(point, 1) for point in points], [on(point, -1) for point in points]
        else:
            chains[name] = points
    return out, chains


def limbed(have: dict[str, np.ndarray], side: str, sign: int, middle: float, depth: float, low: np.ndarray, height: float) -> None:
    """Fill the joints of one side's arm and leg that `have` lacks; `sign` is the side of the middle it is on."""

    def one(name: str, *fallback: float) -> np.ndarray:
        return have.setdefault(f"{name}.{side}", np.array(fallback, dtype=float))

    def up(share: float) -> float:
        return float(low[2] + share * height)

    neck = have["neck"]
    shoulder = one("shoulder", middle + sign * 0.12 * height, neck[1], neck[2] - 0.06 * height)
    wrist = one("wrist", *have.get(f"hand.{side}", shoulder + (sign * 0.07 * height, 0, -0.28 * height)))
    elbow = one("elbow", *((shoulder + wrist) / 2 + (0, 0.008 * height, 0)))
    if f"hand.{side}" not in have or np.linalg.norm(have[f"hand.{side}"] - wrist) < 0.01 * height:
        have[f"hand.{side}"] = wrist + (wrist - elbow) * 0.45
    knee, toe = have.get(f"knee.{side}"), have.get(f"toe.{side}")
    hip = one("hip", middle + sign * 0.06 * height, depth, 2 * knee[2] - low[2] if knee is not None else up(0.45))
    ankle = one("ankle", hip[0], toe[1] + 0.06 * height if toe is not None else hip[1], up(0.06))
    one("knee", *((hip + ankle) / 2 - (0, 0.008 * height, 0)))
    toe = one("toe", ankle[0], ankle[1] - 0.07 * height, up(0.015))
    # A figure faces -Y: its toes are ahead of its ankles whatever was said
    have[f"toe.{side}"] = np.array([toe[0], min(toe[1], ankle[1] - 0.02 * height), toe[2]])


def humanoid(joints: dict[str, np.ndarray], points: np.ndarray) -> list:
    """A biped's bones from the joints known, what is missing filled from them; `points` are the figure's."""
    low, high = points.min(axis=0), points.max(axis=0)
    height = float(high[2] - low[2])
    have = dict(joints)
    middle = float(np.mean([have[name][0] for name in ("hips", "chest", "neck", "head") if name in have] or [0.0]))
    depth = float(np.mean([have[name][1] for name in ("hips", "neck") if name in have] or [(low[1] + high[1]) / 2]))

    def spot(x: float, y: float, z: float) -> np.ndarray:
        return np.array([x, y, z])

    def mean_of(name: str) -> np.ndarray | None:
        found = [have[f"{name}.{side}"] for side in "LR" if f"{name}.{side}" in have]
        return np.mean(found, axis=0) if found else None

    shoulders = mean_of("shoulder")
    if "neck" not in have:
        z = (have["head"][2] - 0.05 * height) if "head" in have else (shoulders[2] + 0.05 * height if shoulders is not None else float(low[2] + 0.75 * height))
        have["neck"] = spot(middle, depth, float(z))
    neck = have["neck"]
    if "head" not in have or have["head"][2] <= neck[2]:
        have["head"] = neck + spot(0, 0, 0.05 * height)
    have.setdefault("top", spot(middle, have["head"][1], max(float(high[2]), have["head"][2] + 0.05 * height)))
    for side, sign in (("L", 1), ("R", -1)):
        limbed(have, side, sign, middle, depth, low, height)
    hips_at = mean_of("hip")
    hips = have.get("hips", spot(middle, hips_at[1], hips_at[2]))
    if hips[2] >= neck[2]:
        hips = spot(middle, depth, neck[2] - 0.2 * height)
    chest = have.get("chest", hips + (neck - hips) * 0.6)
    waist = (hips + chest) / 2
    bones = [("hips", None, hips, waist), ("spine", "hips", waist, chest), ("chest", "spine", chest, neck),
             ("neck", "chest", neck, have["head"]), ("head", "neck", have["head"], have["top"])]
    for side in "LR":
        shoulder, elbow, wrist, hand, hip, knee, ankle, toe = (have[f"{name}.{side}"] for name in SIDED["humanoid"])
        collar = spot(middle + (shoulder[0] - middle) * 0.2, shoulder[1], shoulder[2])
        ball = spot(ankle[0], ankle[1] + (toe[1] - ankle[1]) * 0.7, toe[2])
        bones += [
            (f"shoulder.{side}", "chest", collar, shoulder), (f"upper_arm.{side}", f"shoulder.{side}", shoulder, elbow),
            (f"forearm.{side}", f"upper_arm.{side}", elbow, wrist), (f"hand.{side}", f"forearm.{side}", wrist, hand),
            (f"thigh.{side}", "hips", hip, knee), (f"shin.{side}", f"thigh.{side}", knee, ankle),
            (f"foot.{side}", f"shin.{side}", ankle, ball), (f"toe.{side}", f"foot.{side}", ball, toe),
        ]
    return bones


def quadruped(joints: dict[str, np.ndarray], points: np.ndarray) -> list:
    """A four-legged animal's bones from the joints known, facing -Y, what is missing filled from them."""
    low, high = points.min(axis=0), points.max(axis=0)
    height, length = float(high[2] - low[2]), float(high[1] - low[1])
    have = dict(joints)
    middle = float(np.mean([have[name][0] for name in ("hips", "chest", "neck", "head") if name in have] or [0.0]))
    for end, names, ahead in (("front", ("shoulder", "elbow", "wrist", "paw"), 0.3), ("hind", ("hip", "knee", "ankle", "toe"), 0.75)):
        top, knee, ankle, toe = names
        for side, sign in (("L", 1), ("R", -1)):
            x = middle + sign * 0.12 * height
            start = have.setdefault(f"{top}.{side}", np.array([x, low[1] + ahead * length, low[2] + 0.55 * height]))
            foot = have.setdefault(f"{toe}.{side}", np.array([start[0], start[1] - 0.04 * length, low[2] + 0.02 * height]))
            low_joint = have.setdefault(f"{ankle}.{side}", np.array([foot[0], foot[1] + 0.04 * length, low[2] + 0.09 * height]))
            have.setdefault(f"{knee}.{side}", (start + low_joint) / 2 + np.array([0, (0.03 if end == "front" else -0.04) * length, 0]))
    front = (have["shoulder.L"] + have["shoulder.R"]) / 2
    rear = (have["hip.L"] + have["hip.R"]) / 2
    front[0] = rear[0] = middle
    rear = have.get("hips", rear)
    front = have.get("chest", front)
    neck = have.get("neck", front)
    skull = have.get("head", neck + np.array([0, -0.15 * length, 0.15 * height]))
    nose = have.get("nose", skull + np.array([0, -0.12 * length, -0.02 * height]))
    waist = (rear + front) / 2
    bones = [("hips", None, rear, waist), ("chest", "hips", waist, neck), ("neck", "chest", neck, skull), ("head", "neck", skull, nose)]
    for end, names in (("front", ("shoulder", "elbow", "wrist", "paw")), ("hind", ("hip", "knee", "ankle", "toe"))):
        parent = "chest" if end == "front" else "hips"
        for side in "LR":
            top, knee, ankle, toe = (have[f"{name}.{side}"] for name in names)
            leg = f"{end}_leg"
            bones += [(f"{leg}.{side}", parent, top, knee), (f"{leg}_lower.{side}", f"{leg}.{side}", knee, ankle), (f"{leg}_paw.{side}", f"{leg}_lower.{side}", ankle, toe)]
    return bones


def chained(bones: list, chains: dict[str, list[np.ndarray]]) -> list:
    """The bones with each extra chain added, hung from the bone of the trunk or head its base is nearest."""
    trunk = [bone for bone in bones if bone[0] in ("hips", "spine", "chest", "neck", "head")]
    out = list(bones)
    for name, points in chains.items():
        stem, _, side = name.partition(".")
        base = points[0]
        if stem in ("ear", "antenna", "horn"):
            parent = "head"
        elif stem == "tail":
            parent = "hips"
        else:
            parent = min(trunk, key=lambda bone: away(bone, base))[0]
        for number, (head, tail) in enumerate(zip(points, points[1:]), 1):
            bone = f"{stem}.{number}" + (f".{side}" if side else "")
            out.append((bone, parent, head, tail))
            parent = bone
    return out


def runs(points: np.ndarray, pieces: list[np.ndarray], numbers: list[int], reach: float) -> list[list[int]]:
    """The pieces among `numbers` gathered into runs that touch."""
    left, out = list(numbers), []
    while left:
        run, at = [left.pop(0)], 0
        while at < len(run):
            for other in list(left):
                if touches(points[pieces[run[at]]], points[pieces[other]], reach):
                    run.append(other)
                    left.remove(other)
            at += 1
        out.append(run)
    return out


def tree_of(points: np.ndarray) -> KDTree:
    """A tree of the points."""
    tree = KDTree(len(points))
    for number, point in enumerate(points):
        tree.insert(point, number)
    tree.balance()
    return tree


def touches(first: np.ndarray, second: np.ndarray, reach: float) -> bool:
    """Whether any point of one set lies within `reach` of the other."""
    if (first.min(axis=0) > second.max(axis=0) + reach).any() or (second.min(axis=0) > first.max(axis=0) + reach).any():
        return False
    if len(first) > len(second):
        first, second = second, first
    tree = tree_of(second)
    return any(tree.find(point)[2] <= reach for point in first[:: max(1, len(first) // 600)])


def sunk(points: np.ndarray, first: np.ndarray, faces: list, second: np.ndarray) -> bool:
    """Whether any point of one piece lies inside the other, whose `faces` number all the points."""
    if (points[first].min(axis=0) > points[second].max(axis=0)).any() or (points[second].min(axis=0) > points[first].max(axis=0)).any():
        return False
    at = {int(vertex): number for number, vertex in enumerate(second)}
    tree = BVHTree.FromPolygons(points[second].tolist(), [[at[vertex] for vertex in face] for face in faces])
    for point in points[first[:: max(1, len(first) // 300)]]:
        hit, normal, _, _ = tree.find_nearest(point.tolist())
        if hit is not None and float((point - np.array(hit)) @ np.array(normal)) < 0:
            return True
    return False


def guess(points: np.ndarray, pieces: list[np.ndarray]) -> dict[str, np.ndarray] | None:
    """The joints of a biped of many parts facing -Y, read from them; none where no arm can be told as a part."""
    if len(pieces) < 4:
        return None
    low, high = points.min(axis=0), points.max(axis=0)
    height = float(high[2] - low[2])
    reach = TOUCH * height
    boxes = [(points[piece].min(axis=0), points[piece].max(axis=0)) for piece in pieces]
    volume = [float(np.prod(top - bottom + 1e-3 * height)) for bottom, top in boxes]
    across = [(top[0] + bottom[0]) / 2 for bottom, top in boxes]
    middle = float(np.median([x for x, size in zip(across, volume) if size > 0.02 * max(volume)]))
    side_of = [1 if bottom[0] > middle + ASIDE_BY * height else -1 if top[0] < middle - ASIDE_BY * height else 0 for bottom, top in boxes]
    clusters = {side: runs(points, pieces, [n for n, s in enumerate(side_of) if s == side], reach) for side in (1, -1)}

    def gathered(run: list[int]) -> np.ndarray:
        return points[np.concatenate([pieces[n] for n in run])]

    legs = {side: [run for run in clusters[side] if gathered(run)[:, 2].min() < low[2] + FLOORED * height] for side in (1, -1)}
    leg_top = max((float(gathered(run)[:, 2].max()) for side in (1, -1) for run in legs[side]), default=float(low[2] + 0.1 * height))
    central = [n for n, side in enumerate(side_of) if side == 0]
    if not central:
        return None
    standing = [n for n in central if boxes[n][0][2] < leg_top + 0.08 * height]
    trunk = max(standing or central, key=lambda n: volume[n])
    bottom, top = boxes[trunk]
    above = [n for n in central if n != trunk and (boxes[n][0][2] + boxes[n][1][2]) / 2 > top[2] - 0.05 * height and boxes[n][0][2] < top[2] + 0.05 * height]
    head = max(above, key=lambda n: volume[n], default=None)
    neck_z = float(top[2]) if head is None else float((top[2] + min(boxes[head][0][2], top[2])) / 2)
    flesh = points[pieces[trunk]]
    near_trunk = tree_of(flesh)
    out: dict[str, np.ndarray] = {}
    for side, name in ((1, "L"), (-1, "R")):
        hanging = []
        for run in clusters[side]:
            here = gathered(run)
            if run in legs[side] or here[:, 2].min() > neck_z - 0.02 * height:
                continue
            if any(near_trunk.find(point)[2] <= HANGS * height for point in here[:: max(1, len(here) // 500)]):
                hanging.append(run)
        if not hanging:
            return None
        here = gathered(max(hanging, key=lambda run: float(np.linalg.norm(np.ptp(gathered(run), axis=0)))))
        if np.linalg.norm(np.ptp(here, axis=0)) < 0.1 * height:
            return None
        root = np.array([middle + side * 0.25 * (top[0] - bottom[0]), (bottom[1] + top[1]) / 2, neck_z])
        away = np.linalg.norm(here - root, axis=1)
        start = here[away <= np.quantile(away, 0.12)].mean(axis=0)
        far = np.linalg.norm(here - start, axis=1)
        tip = here[far >= np.quantile(far, 0.95)].mean(axis=0)
        way = (tip - start) / max(float(np.linalg.norm(tip - start)), 1e-9)
        off = here - start - np.outer((here - start) @ way, way)
        radius = float(np.quantile(np.linalg.norm(off, axis=1), 0.6))
        shoulder = start + way * min(radius, 0.25 * float(np.linalg.norm(tip - start)))
        wrist = shoulder + (tip - shoulder) * 0.8
        out.update({f"shoulder.{name}": shoulder, f"wrist.{name}": wrist, f"hand.{name}": tip, f"elbow.{name}": (shoulder + wrist) / 2 + (0, 0.008 * height, 0)})
        if legs[side]:
            leg = gathered(max(legs[side], key=lambda run: float(np.ptp(gathered(run)[:, 2]))))
            x = float((leg[:, 0].min() + leg[:, 0].max()) / 2)
            hip_z = float(min(leg[:, 2].max(), bottom[2] + 0.35 * (top[2] - bottom[2])))
            foot = leg[leg[:, 2] < low[2] + 0.3 * (hip_z - low[2])]
            upper = leg[leg[:, 2] > low[2] + 0.4 * (hip_z - low[2])]
            y = float(np.median(upper[:, 1]) if len(upper) else np.median(leg[:, 1]))
            out[f"ankle.{name}"] = np.array([x, y, low[2] + 0.22 * (hip_z - low[2])])
            out[f"toe.{name}"] = np.array([x, float(foot[:, 1].min()) if len(foot) else y - 0.05 * height, low[2] + 0.015 * height])
        else:
            x = middle + side * 0.25 * float(top[0] - bottom[0])
            hip_z = float(bottom[2] + 0.2 * (top[2] - bottom[2]))
            out[f"ankle.{name}"] = np.array([x, (bottom[1] + top[1]) / 2, low[2] + 0.04 * height])
        out[f"hip.{name}"] = np.array([out[f"ankle.{name}"][0], out[f"ankle.{name}"][1], hip_z])
        out[f"knee.{name}"] = (out[f"hip.{name}"] + out[f"ankle.{name}"]) / 2 - (0, 0.008 * height, 0)
    shoulders = (out["shoulder.L"][2] + out["shoulder.R"][2]) / 2
    neck_z = float(min(max(neck_z, shoulders + 0.03 * height), shoulders + 0.15 * height))
    out["neck"] = np.array([middle, (bottom[1] + top[1]) / 2, neck_z])
    out["head"] = out["neck"] + (0, 0, 0.05 * height)
    return out


def words_of(name: str) -> set[str]:
    """The words of a part's name, singular and plural alike."""
    found = {word.lower() for word in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)}
    return found | {word[:-1] for word in found if word.endswith("s")}


def meant(name: str, chains: set[str]) -> str | None:
    """What a name says a part is: a chain, or a key of `WORDS`."""
    words = words_of(name)
    chain = next((stem for stem in chains if stem in words), None)
    return chain or next((kind for kind, listed in WORDS.items() if words & set(listed.split())), None)


def away(bone: tuple, point: np.ndarray) -> float:
    """How far a point is from a bone."""
    _, _, head, tail = bone
    span = tail - head
    t = np.clip((point - head) @ span / max(float(span @ span), 1e-9), 0, 1)
    return float(np.linalg.norm(point - head - t * span))


def held_to(kind: str, bones: list, here: np.ndarray, meaning: str | None, chains: set[str]) -> list[int] | None:
    """The numbers of the bones a part meant as `meaning` may follow, or none where nothing tells.

    `here` are the part's points in the skeleton's space. A part that runs along two arms, or an arm and a
    leg, is a body in one piece, whatever it is called.
    """
    low, high = here.min(axis=0), here.max(axis=0)
    center = (low + high) / 2
    stems = [bone[0].split(".")[0] for bone in bones]

    def numbered(*wanted: str, side: str = "") -> list[int]:
        return [n for n, (name, *_) in enumerate(bones) if stems[n] in wanted and (not side or not name.endswith((".L", ".R")) or name.endswith(side))]

    def nearest_leg() -> list[int]:
        legs = [(end, side) for end in ("front_leg", "hind_leg") for side in (".L", ".R")]
        mine = {leg: [n for n, (name, *_) in enumerate(bones) if name.startswith((f"{leg[0]}.", f"{leg[0]}_")) and name.endswith(leg[1])] for leg in legs}
        return min(mine.values(), key=lambda held: min(float(np.linalg.norm(center - (bones[n][2] + bones[n][3]) / 2)) for n in held))

    heads = {name: head for name, _, head, _ in bones}
    side = ".L" if center[0] >= heads["hips"][0] else ".R"
    if meaning in chains:
        return numbered(meaning, side=side) or None
    # A wing nobody gave joints rides the trunk whole, its fingers with it
    if meaning == "wing":
        return None
    if kind == "quadruped":
        if meaning == "head":
            return numbered("head")
        if meaning in ("mane", "neck"):
            return numbered("neck", "head")
        if meaning == "tail":
            return numbered("tail") or numbered("hips")
        if meaning in ("leg", "foot", "hand", "arm"):
            return nearest_leg()
        return None
    wide = high[0] - low[0]
    both = low[0] < heads.get("shoulder.R", heads["hips"])[0] < heads.get("shoulder.L", heads["hips"])[0] < high[0]
    one_body = both and wide > 1.5 * abs(heads["upper_arm.L"][0] - heads["upper_arm.R"][0]) and low[2] < heads["thigh.L"][2]
    if one_body:
        return None
    if meaning == "neck":
        return numbered("neck") or numbered("head")
    if meaning in ("head", "mane"):
        return numbered("head")
    if meaning == "hips":
        return numbered("hips", "spine")
    if meaning == "hand":
        return numbered("hand", side=side)
    if meaning == "arm":
        return numbered("upper_arm", "forearm", "hand", side=side)
    if meaning == "foot":
        return numbered("foot", side=side)
    if meaning == "leg":
        return numbered("thigh", "shin", "foot", side=side)
    if meaning == "tail":
        return numbered("tail") or numbered("hips")

    limbs = {(stem, s): numbered(*held, side=s) for stem, held in (("arm", ("upper_arm", "forearm", "hand")), ("leg", ("thigh", "shin", "foot"))) for s in (".L", ".R")}
    spots = here[:: max(1, len(here) // 200)]
    trunk = numbered("hips", "spine", "chest", "neck")
    off = {key: float(np.mean([min(away(bones[n], p) for n in held) for p in spots])) for key, held in limbs.items()}
    best = min(off, key=off.get)
    # Beside the middle and along a limb: that limb's; else above the neck the head's, else the trunk's
    if (low[0] > heads["hips"][0] or high[0] < heads["hips"][0]) and off[best] < float(np.mean([min(away(bones[n], p) for n in trunk) for p in spots])):
        if center[2] < heads["neck"][2]:
            return limbs[best]
    if center[2] > heads["neck"][2]:
        return numbered("head")
    return trunk


def allowed(kind: str, bones: list, here: np.ndarray, names: tuple[str, str], chains: set[str]) -> list[int] | None:
    """The bones a part may follow by its own name, else by its group's, else by where it is.

    A group is named for what is mostly in it (`Wings and spines` may hold claws), so its name counts only
    for a part that lies by the bones it gives.
    """
    own, group = (meant(name, chains) for name in names)
    if own is None and group is not None:
        found = held_to(kind, bones, here, group, chains)
        height = max(float(max(head[2], tail[2])) for _, _, head, tail in bones)
        spots = here[:: max(1, len(here) // 100)]
        if found and min(away(bones[number], point) for number in found for point in spots) < NEAR_GROUP * height:
            return found
    return held_to(kind, bones, here, own, chains)


class Whole:
    """What held together at rest, to say what a pose tore from it.

    `rest` are the meshes' vertices in the world at rest, `pieces` their connected runs, `edges` the vertex
    pairs of each mesh, `names` the name of each piece, and `faces` each piece's. Every contact at rest counts, wherever the
    skeleton put the two parts: a hand that leaves a hip stays on its arm, and an arm bound to the wrong
    joint leaves the body. Parts that run into each other stay joined, however deep one sinks.
    """

    def __init__(self, rest: np.ndarray, pieces: list[np.ndarray], edges: list[tuple[str, np.ndarray]], names: list[str], faces: list[list],
                 loose: set[int] | None = None) -> None:
        self.rest, self.pieces, self.edges, self.names, self.faces = rest, pieces, edges, names, faces
        # Draped parts move by their own rules (`drape`), so only how far off they end up says anything
        self.loose = loose or set()
        self.height = float(np.ptp(rest[:, 2])) or 1.0
        self.held = [(a, b) for a in range(len(pieces)) for b in range(a + 1, len(pieces))
                     if a not in self.loose and b not in self.loose and touches(rest[pieces[a]], rest[pieces[b]], TOUCH * self.height)]

    def groups(self, pairs: list[tuple[int, int]]) -> list[set[int]]:
        """The pieces gathered by the pairs that join them."""
        above = list(range(len(self.pieces)))

        def root(one: int) -> int:
            while above[one] != one:
                above[one] = above[above[one]]
                one = above[one]
            return one

        for a, b in pairs:
            above[root(a)] = root(b)
        found: dict[int, set[int]] = {}
        for one in range(len(self.pieces)):
            found.setdefault(root(one), set()).add(one)
        return list(found.values())

    def covering(self, one: int) -> list[int]:
        """The pieces a piece lay against at rest."""
        return [b if a == one else a for a, b in self.held if one in (a, b)]

    def stands_off(self, one: int, posed: np.ndarray) -> bool:
        """Whether a piece now stands far from what it lay against, as a stiff skirt does from legs that left it."""
        partners = self.covering(one)
        # A limb leaves the body it hung beside whenever it is raised
        if not partners or meant(self.names[one], set()) in ("arm", "hand", "leg", "foot", "tail", "wing"):
            return False
        near = np.concatenate([self.pieces[n] for n in partners])
        spots = self.pieces[one][:: max(1, len(self.pieces[one]) // 120)]

        def gap(points: np.ndarray) -> float:
            tree = tree_of(points[near])
            return float(np.quantile([tree.find(point)[2] for point in points[spots]], 0.9))

        return gap(posed) - gap(self.rest) > OFF * self.height

    def torn(self, posed: np.ndarray) -> list[str]:
        """What a pose pulled off or stretched, in sentences; none where it held."""
        def joined(a: int, b: int) -> bool:
            return (touches(posed[self.pieces[a]], posed[self.pieces[b]], APART * self.height)
                    or sunk(posed, self.pieces[a], self.faces[b], self.pieces[b]) or sunk(posed, self.pieces[b], self.faces[a], self.pieces[a]))

        still = [(a, b) for a, b in self.held if joined(a, b)]
        now = self.groups(still)
        off: list[str] = []
        for group in self.groups(self.held):
            parts = sorted((part for part in now if part <= group), key=lambda part: -sum(len(self.pieces[n]) for n in part))
            off += [self.names[n] for part in parts[1:] for n in part]
        out = [f"{', '.join(sorted(set(off))[:6])} came away from the body"] if off else []
        far = sorted({self.names[one] for one in range(len(self.pieces)) if one not in self.loose and self.stands_off(one, posed)} - set(off))
        if far:
            out.append(f"{', '.join(far[:6])} stands far off the body it covered")
        stretched = []
        for name, pairs in self.edges:
            before = np.linalg.norm(self.rest[pairs[:, 0]] - self.rest[pairs[:, 1]], axis=1)
            after = np.linalg.norm(posed[pairs[:, 0]] - posed[pairs[:, 1]], axis=1)
            long = int(((after > STRETCH * before) & (after - before > LONGER * self.height)).sum())
            if long > max(FEW, MANY * len(pairs)):
                stretched.append(name)
        if stretched:
            out.append(f"{', '.join(sorted(set(stretched))[:6])} stretched far past its shape")
        return out
