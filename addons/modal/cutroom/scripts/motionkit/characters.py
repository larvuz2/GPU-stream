# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The one character rig both story styles animate: a jointed puppet, its poses, and its actions.

A character is a skeleton of bones authored in a rest pose (standing,
facing right, y up, one unit an adult's height, the origin at the hip
joint) and a list of parts, each a flat shape fixed to one bone. A pose
is a dictionary of named angles; [`Figure.rotations`] turns it into a
rotation for every bone, and forward kinematics carries each bone's
rotation down its children: a bone's joint lands where its parent's
rotation puts it, and its parts turn with it. Parts are authored once in
rest space, so their cut edges are cut once and keep their shape as the
puppet moves.

**The ground.** After the rotations are applied, the whole figure is
lifted or lowered so that its lowest contact point (a heel, a toe, a
knee, the seat, the back of a figure lying down) rests on the ground
line, and then raised by the pose's `lift` for a jump or the flight of a
run. Feet therefore never sink or float, whatever pose or blend of poses
is shown.

**Walking without sliding.** A walk or run is a cycle of keyed angles
over a phase from 0 to 1. For each figure, the distance its planted foot
travels backward over the cycle is measured once ([`Figure.gait`]), and an
actor's phase is read off that measure from the distance it has covered.
The body then advances exactly as far as the planted foot pushes it, so
the foot stays put on the stage at any speed. A walk's keys keep every
swinging foot above the planted ones until it lands, so its measure
grows through the whole cycle and no frame skips part of a step.

**Actions and blending.** An [`Actor`] is a figure on the stage over time:
a list of actions, each on a frame (`walk` or `run` to a place, `stand`,
`point`, `wave`, `sit`, `jump`, `fall`, `kneel`, `talk`), expressions on
their own frames, and the frames of the spoken words. Its track is
simulated once from the first action to the last, so any frame is
evaluated on its own, in any order, in any worker. When an action
begins, the pose eases from the previous action's (still running) pose
to the new one over a few frames, so nothing jumps; an expression eases
its eyes, brows, and mouth the same way. A figure turns by narrowing to
an edge and widening the other way, as a paper puppet is turned in the
hand.

**Faces.** Eyes, brows, and mouth are drawn from a few numbers (how open
the eyes are, whether they smile, how the brows tilt, the curve and
opening of the mouth), so expressions blend. While an actor talks, its
mouth opens and closes on the syllables of the words being spoken and
rests shut between them.

**Kinds.** A person ([`Person`]) takes an age (child, adult, elder), a
build, a height, a skin tone, a hair style and color, an outfit and its
two colors, and extras (hat, crown, glasses, scarf, beard, bag, cane,
sword, staff). Animals ([`Quadruped`] for dog, cat, fox, and horse,
[`Bird`]) share the rig, the ground, the gait measure, and the action
names, mapped to what each body can do.

The rig makes [`Cut`]s; `stagecraft.paint_paper` and
`stagecraft.paint_silhouette` make them paper or shadow.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from . import core
from .stagecraft import (
    ROLES,
    SKIN,
    Cut,
    capsule,
    ellipse,
    poly,
    rough,
    rounded,
    smooth_poly,
    turned,
)

PERSON_KINDS = ("person",)
ANIMAL_KINDS = ("dog", "cat", "fox", "horse", "bird")
KINDS = PERSON_KINDS + ANIMAL_KINDS
AGES = ("child", "adult", "elder")
BUILDS = ("slim", "average", "broad")
HAIR = ("short", "long", "bun", "curly", "ponytail", "bald")
TOPS = ("shirt", "coat", "dress", "robe", "armor", "suit")
EXTRAS = ("hat", "crown", "glasses", "scarf", "beard", "bag", "cane", "sword", "staff")
ACTIONS = ("stand", "walk", "run", "point", "wave", "sit", "jump", "fall", "kneel", "talk")
EXPRESSIONS = ("neutral", "happy", "sad", "angry", "surprised", "scared")

FACES: dict[str, dict[str, float]] = {
    "neutral": dict(eye=1.0, smile=0.0, white=0.0, raise_=0.0, tilt=0.0, curve=0.25, open_=0.0, wide=1.0),
    "happy": dict(eye=0.9, smile=1.0, white=0.0, raise_=0.35, tilt=-4.0, curve=1.0, open_=0.3, wide=1.2),
    "sad": dict(eye=0.7, smile=0.0, white=0.0, raise_=0.15, tilt=22.0, curve=-0.85, open_=0.0, wide=0.9),
    "angry": dict(eye=0.62, smile=0.0, white=0.0, raise_=-0.45, tilt=-26.0, curve=-0.6, open_=0.12, wide=1.05),
    "surprised": dict(eye=1.25, smile=0.0, white=1.0, raise_=1.0, tilt=4.0, curve=0.0, open_=0.8, wide=0.62),
    "scared": dict(eye=1.15, smile=0.0, white=1.0, raise_=0.65, tilt=20.0, curve=-0.5, open_=0.42, wide=1.15),
}
"""What each expression does to the face: eye openness, smiling eyes, whites showing, brow raise and tilt, mouth."""

BODY_MOOD: dict[str, dict[str, float]] = {
    "neutral": {},
    "happy": dict(lean=-2.0, nod=-5.0, el_n=6.0, el_f=6.0),
    "sad": dict(lean=7.0, nod=13.0, sh_n=-3.0, sh_f=-3.0, el_n=-4.0, el_f=-4.0),
    "angry": dict(lean=6.0, nod=4.0, el_n=22.0, el_f=22.0, sh_n=-6.0, sh_f=-6.0),
    "surprised": dict(lean=-7.0, nod=-7.0, sh_n=12.0, sh_f=14.0, el_n=34.0, el_f=30.0),
    "scared": dict(lean=-4.0, nod=7.0, sh_n=26.0, sh_f=22.0, el_n=78.0, el_f=70.0, knee_n=8.0, knee_f=8.0),
}
"""How each expression carries into the body: a lift of the chin, a slump, raised hands."""

POSE_KEYS = (
    "pitch", "lean", "neck", "nod",
    "sh_n", "el_n", "wr_n", "sh_f", "el_f", "wr_f",
    "hip_n", "knee_n", "ankle_n", "hip_f", "knee_f", "ankle_f",
    "lift", "mouth", "point", "fist", "tool", "hair", "tail", "wag", "jaw", "wing", "ears",
    "eye", "smile", "white", "raise_", "tilt", "curve", "open_", "wide",
)
"""Every number a pose holds; a pose missing one takes its neutral value."""

NEUTRAL: dict[str, float] = {k: 0.0 for k in POSE_KEYS}
NEUTRAL.update(FACES["neutral"])
NEUTRAL["tool"] = 1.0


def blend(a: dict[str, float], b: dict[str, float], t: float) -> dict[str, float]:
    """The pose `t` of the way from `a` to `b`, key by key."""
    if t <= 0:
        return dict(a)
    if t >= 1:
        return dict(b)
    return {k: a.get(k, NEUTRAL[k]) + (b.get(k, NEUTRAL[k]) - a.get(k, NEUTRAL[k])) * t for k in POSE_KEYS}


def cyc(keys: Sequence[tuple[float, float]], p: float) -> float:
    """A periodic Catmull-Rom curve through `(phase, value)` keys (phases rising from 0), read at phase `p`."""
    p %= 1.0
    ph = [k[0] for k in keys]
    vs = [k[1] for k in keys]
    xp = [ph[-2] - 1, ph[-1] - 1, *ph, ph[0] + 1, ph[1] + 1]
    xv = [vs[-2], vs[-1], *vs, vs[0], vs[1]]
    j = 1
    while xp[j + 1] <= p:
        j += 1
    p0, p1, p2, p3 = xp[j - 1 : j + 3]
    v0, v1, v2, v3 = xv[j - 1 : j + 3]
    span = p2 - p1
    t = (p - p1) / span
    m1 = (v2 - v0) / (p2 - p0) * span
    m2 = (v3 - v1) / (p3 - p1) * span
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * v1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * v2 + (t3 - t2) * m2


def sway(t: float, period: float) -> float:
    """A slow idle sine at frame `t` (a breath, a wag, a bob of the head), in steps of a third.

    A figure at rest then cycles through a handful of poses, so the
    painting it holds across several frames is painted once, where an
    unstepped sine makes a new pose, and a new painting, on every frame.
    """
    return round(3.0 * math.sin(2 * math.pi * t / period)) / 3.0


# ------------------------------------------------------------------ the rig


@dataclass(frozen=True)
class Bone:
    """A bone: its name, its parent's name (None at the root), and its joint in rest space."""

    name: str
    parent: str | None
    joint: tuple[float, float]


@dataclass
class Part:
    """A shape fixed to a bone, authored in rest space; `bone` None means already placed on the posed figure."""

    bone: str | None
    points: np.ndarray
    material: str
    edge: str = "cut"
    shadow: bool = True
    shade: float = 0.0
    pins: tuple = ()
    holes: tuple = ()


class Solved:
    """A posed skeleton: each bone's rotation and joint position, with the figure standing on y = 0."""

    def __init__(self, joints: dict[str, tuple[float, float]], angle: dict[str, float], pos: dict[str, np.ndarray]):
        self.joints = joints
        self.angle = angle
        self.pos = pos

    def at(self, bone: str, pts: np.ndarray) -> np.ndarray:
        """Rest-space points of a bone where the pose puts them."""
        a = math.radians(self.angle[bone])
        c, s = math.cos(a), math.sin(a)
        j = self.joints[bone]
        x = pts[:, 0] - j[0]
        y = pts[:, 1] - j[1]
        p = self.pos[bone]
        return np.stack([p[0] + x * c - y * s, p[1] + x * s + y * c], axis=1).astype(np.float32)

    def point(self, bone: str, xy: Sequence[float]) -> np.ndarray:
        """One rest-space point of a bone where the pose puts it."""
        return self.at(bone, np.array([xy], np.float32))[0]


class Figure:
    """What every character shares: a skeleton, parts, contacts, poses, and the gait measure.

    A subclass sets `bones` (parents before children), `contacts`
    (`(bone, point)` pairs that may touch the ground), `cycle` (frames per
    walk and run cycle), and implements [`Figure.rotations`],
    [`Figure.parts`], [`Figure.pose`], and [`Figure.color`].
    """

    bones: list[Bone]
    contacts: list[tuple[str, tuple[float, float]]]
    cycle: dict[str, float]
    planted = ("foot_n", "foot_f")
    """The bones whose contacts carry the figure in a gait: the feet."""
    waver = (0.0016, 0.05)
    """The scissor waver of a part's edge ([`Figure._e`]): its amplitude and wavelength in adult heights at scale `k` 1."""

    def __init__(self, name: str, spec: dict):
        self.name = name
        self.spec = spec
        self.seed = core.seed_of(name)
        self.size = 1.0
        """The figure's standing height, in adult heights."""
        self.k = 1.0
        """The figure's scale, which the waver of its edges follows."""

    def _e(self, pts: np.ndarray, key: str, amp: float | None = None) -> np.ndarray:
        """A rest-space outline with its scissor edge, seeded by the figure and the part; `amp` replaces the figure's own waver."""
        a, wavelength = self.waver
        return rough(pts, (a if amp is None else amp) * self.k, core.seed_of(self.seed, key), wavelength * self.k)

    # -- to subclass
    def rotations(self, pose: dict[str, float]) -> dict[str, float]:
        """Each bone's rotation, counterclockwise in degrees, from the pose's named angles."""
        raise NotImplementedError

    def parts(self, pose: dict[str, float], solved: Solved) -> list[Part]:
        """The figure's parts for a pose, in the order they are laid down (farthest first)."""
        raise NotImplementedError

    def pose(self, action: str, t: float, phase: float, opts: dict) -> dict[str, float]:
        """The pose of an action `t` frames after it began, at gait phase `phase`."""
        raise NotImplementedError

    def color(self, material: str) -> tuple[int, int, int]:
        """The paper a material is cut from, for this figure."""
        raise NotImplementedError

    # -- shared
    def solve(self, pose: dict[str, float]) -> Solved:
        """Forward kinematics, then the figure set on the ground and raised by its lift."""
        rot = self.rotations(pose)
        joints = {b.name: b.joint for b in self.bones}
        angle: dict[str, float] = {}
        pos: dict[str, np.ndarray] = {}
        for b in self.bones:
            if b.parent is None:
                angle[b.name] = rot.get(b.name, 0.0)
                pos[b.name] = np.array(b.joint, np.float32)
                continue
            pa = math.radians(angle[b.parent])
            c, s = math.cos(pa), math.sin(pa)
            pj = joints[b.parent]
            dx, dy = b.joint[0] - pj[0], b.joint[1] - pj[1]
            pp = pos[b.parent]
            pos[b.name] = np.array([pp[0] + dx * c - dy * s, pp[1] + dx * s + dy * c], np.float32)
            angle[b.name] = angle[b.parent] + rot.get(b.name, 0.0)
        solved = Solved(joints, angle, pos)
        low = min(float(solved.point(bone, xy)[1]) for bone, xy in self.contacts)
        lift = pose.get("lift", 0.0) * self.size
        for k in pos:
            pos[k] = pos[k] + np.array([0.0, lift - low], np.float32)
        return solved

    def lowest(self, solved: Solved, bones: Sequence[str] | None = None) -> tuple[str, np.ndarray]:
        """The contact resting on the ground (of `bones` only, if given) and where it is."""
        best = None
        for bone, xy in self.contacts:
            if bones is not None and bone not in bones:
                continue
            p = solved.point(bone, xy)
            if best is None or p[1] < best[1][1]:
                best = (bone, p)
        return best

    def gait(self, action: str) -> tuple[np.ndarray, np.ndarray]:
        """The distance covered against the phase of one gait cycle: `(phases, distance)`.

        Sampled over the cycle, the figure is posed and set on the ground,
        and whichever foot rests lowest is the one that carries it: the
        distance grows by how far that foot moved backward since the last
        sample, while it stays the lowest. Reading the phase off this table
        from the distance an actor has walked keeps its feet still on the
        stage.
        """
        cache = self.__dict__.setdefault("_gaits", {})
        if action in cache:
            return cache[action]
        n = 192
        phases = np.linspace(0.0, 1.0, n + 1)
        dist = np.zeros(n + 1)
        prev = None
        for i, p in enumerate(phases):
            solved = self.solve(blend(NEUTRAL, self.pose(action, 0.0, float(p), {}), 1.0))
            bone, point = self.lowest(solved, self.planted)
            if i and prev is not None and prev[0] == bone:
                now = solved.point(prev[0], prev[2])
                dist[i] = dist[i - 1] + max(0.0, float(prev[1][0] - now[0]))
            elif i:
                dist[i] = dist[i - 1] + (dist[i - 1] - dist[i - 2] if i > 1 else 0.0)
            xy = next(xy for b, xy in self.contacts if b == bone and np.allclose(solved.point(b, xy), point))
            prev = (bone, point, xy)
        cache[action] = (phases, np.maximum.accumulate(dist))
        return cache[action]

    def stride(self, action: str) -> float:
        """How far one cycle of a gait carries the figure, in adult heights."""
        return float(self.gait(action)[1][-1])

    def phase_at(self, action: str, distance: float) -> float:
        """The gait phase after walking `distance` adult heights."""
        phases, dist = self.gait(action)
        total = dist[-1]
        if total <= 1e-6:
            return 0.0
        cycles, rest = divmod(distance, total)
        return float(np.interp(rest, dist, phases))

    def speed(self, action: str) -> float:
        """The natural speed of a gait, adult heights per frame."""
        return self.stride(action) / self.cycle[action]

    def cuts(
        self, pose: dict[str, float], x: float, y: float, px: float, facing: float = 1.0
    ) -> list[Cut]:
        """The posed figure as cuts on the stage: feet on `(x, y)`, `px` pixels an adult height.

        `facing` is 1 for right, -1 for left, and in between while turning:
        the figure narrows to an edge and widens the other way.
        """
        solved = self.solve(pose)
        sx = px * facing
        out = []
        for part in self.parts(pose, solved):
            pts = part.points if part.bone is None else solved.at(part.bone, part.points)
            pins = []
            for pin in part.pins:
                q = np.array([pin], np.float32) if part.bone is None else solved.at(part.bone, np.array([pin], np.float32))
                pins.append((x + q[0, 0] * sx, y - q[0, 1] * px))
            holes = []
            for hole in part.holes:
                hp = hole if part.bone is None else solved.at(part.bone, hole)
                holes.append(np.stack([x + hp[:, 0] * sx, y - hp[:, 1] * px], axis=1).astype(np.float32))
            stage = np.stack([x + pts[:, 0] * sx, y - pts[:, 1] * px], axis=1).astype(np.float32)
            out.append(Cut(stage, part.material, part.edge, part.shadow, part.shade, tuple(pins), tuple(holes)))
        return out


# ------------------------------------------------------------------ people


@dataclass
class Body:
    """A person's measurements in adult heights, from age, build, and height."""

    foot: float
    shin: float
    thigh: float
    torso: float
    neck: float
    head: float
    upper: float
    fore: float
    depth: float
    limb: float
    belly: float
    lean: float
    stoop: float

    @property
    def hip(self) -> float:
        """The hip joint's height above the ground at rest."""
        return self.foot + self.shin + self.thigh


def measure(age: str, build: str, height: float) -> tuple[Body, float]:
    """A person's body for an age, a build, and a height, and its overall scale."""
    if age == "child":
        b = Body(0.042, 0.15, 0.15, 0.26, 0.018, 0.38, 0.13, 0.118, 0.08, 1.3, 0.0, 0.0, 0.0)
        scale = 0.6
    elif age == "elder":
        b = Body(0.035, 0.19, 0.19, 0.295, 0.03, 0.26, 0.15, 0.135, 0.08, 1.16, 0.0, 7.0, 10.0)
        scale = 0.95
    else:
        b = Body(0.035, 0.19, 0.19, 0.29, 0.03, 0.265, 0.152, 0.138, 0.082, 1.2, 0.0, 0.0, 0.0)
        scale = 1.0
    if build == "slim":
        b.depth *= 0.86
        b.limb *= 0.86
    elif build == "broad":
        b.depth *= 1.2
        b.limb *= 1.16
        b.belly = 0.024
    scale *= max(0.5, min(1.6, float(height)))
    for k in ("foot", "shin", "thigh", "torso", "neck", "head", "upper", "fore", "depth", "belly"):
        setattr(b, k, getattr(b, k) * scale)
    b.limb *= scale
    return b, scale


def role(name: str | None, fallback: str) -> tuple[int, int, int]:
    """A palette role's color, or the fallback role's if the name is not one."""
    if isinstance(name, str) and name in ROLES:
        return ROLES[name]
    return ROLES[fallback]


def _hold(extras: Sequence[str]) -> str | None:
    """Which tool a person's near hand carries, if any."""
    for tool in ("staff", "cane"):
        if tool in extras:
            return tool
    return None


class Person(Figure):
    """A person: a parametric body, clothes, hair, a face, and extras, from a cast entry.

    The cast entry is the scene file's: `age`, `build`, `height`, `skin`
    (0..5), `hair` (`style`, `color`), `outfit` (`top`, `colors`), and
    `extras`, each optional. Unknown values fall back to the defaults
    rather than failing, since a scene's cast is written by hand.
    """

    def __init__(self, name: str, spec: dict):
        super().__init__(name, spec)
        self.age = spec.get("age", "adult") if spec.get("age") in AGES else "adult"
        build = spec.get("build", "average") if spec.get("build") in BUILDS else "average"
        self.body, self.size = measure(self.age, build, spec.get("height", 1.0) or 1.0)
        self.k = self.size
        hair = spec.get("hair") or {}
        if isinstance(hair, str):
            hair = {"style": hair}
        default_hair = "bald" if self.age == "elder" and "beard" in (spec.get("extras") or []) else "short"
        self.hair = hair.get("style", default_hair) if hair.get("style") in HAIR else default_hair
        fallback_hair = "white" if self.age == "elder" else ("umber", "charcoal", "ochre", "terracotta")[self.seed % 4]
        self.hair_color = role(hair.get("color"), fallback_hair)
        outfit = spec.get("outfit") or {}
        self.top = outfit.get("top", "shirt") if outfit.get("top") in TOPS else "shirt"
        colors = list(outfit.get("colors") or [])
        defaults = {
            "shirt": ["sky", "deep-blue"], "coat": ["terracotta", "charcoal"], "dress": ["rose", "cream"],
            "robe": ["deep-blue", "ochre"], "armor": ["stone", "terracotta"], "suit": ["charcoal", "terracotta"],
        }[self.top]
        while len(colors) < 2:
            colors.append(defaults[len(colors)])
        self.c0 = role(colors[0], defaults[0])
        self.c1 = role(colors[1], defaults[1])
        skin = spec.get("skin", self.seed % 6)
        try:
            self.skin = SKIN[max(0, min(5, int(skin)))]
        except (TypeError, ValueError):
            self.skin = SKIN[2]
        extras = []
        for e in spec.get("extras") or []:
            name_ = e.get("name") if isinstance(e, dict) else e
            if name_ in EXTRAS:
                extras.append(name_)
        self.extras = tuple(extras)
        self.extra_colors = {
            e["name"]: ROLES[e["color"]] for e in spec.get("extras") or [] if isinstance(e, dict) and e.get("color") in ROLES
        }
        """The colors the cast gives its extras by name; an extra without one keeps its own."""
        self.tool = _hold(self.extras)
        self.cycle = {"walk": 30.0 if self.age != "elder" else 38.0, "run": 18.0}
        if self.age == "child":
            self.cycle = {"walk": 24.0, "run": 15.0}
        self._build()

    # -- geometry
    def _build(self) -> None:
        b = self.body
        hip = b.hip
        self.ground = -hip
        sh = (0.0, b.torso - 0.024 * self.size)
        el = (sh[0], sh[1] - b.upper)
        wr = (el[0], el[1] - b.fore)
        neck = (0.008 * self.size, b.torso)
        head = (neck[0] + 0.004 * self.size, neck[1] + b.neck)
        hn, hf = (0.004 * self.size, -0.012 * self.size), (-0.006 * self.size, -0.012 * self.size)
        kn, kf = (hn[0], hn[1] - b.thigh), (hf[0], hf[1] - b.thigh)
        an, af = (kn[0], kn[1] - b.shin), (kf[0], kf[1] - b.shin)
        self.j = dict(sh=sh, el=el, wr=wr, neck=neck, head=head, hn=hn, hf=hf, kn=kn, kf=kf, an=an, af=af)
        self.bones = [
            Bone("root", None, (0.0, 0.0)),
            Bone("spine", "root", (0.0, 0.0)),
            Bone("neck", "spine", neck),
            Bone("head", "neck", head),
            Bone("arm_f", "spine", sh),
            Bone("fore_f", "arm_f", el),
            Bone("hand_f", "fore_f", wr),
            Bone("arm_n", "spine", sh),
            Bone("fore_n", "arm_n", el),
            Bone("hand_n", "fore_n", wr),
            Bone("thigh_f", "root", hf),
            Bone("shin_f", "thigh_f", kf),
            Bone("foot_f", "shin_f", af),
            Bone("thigh_n", "root", hn),
            Bone("shin_n", "thigh_n", kn),
            Bone("foot_n", "shin_n", an),
            Bone("hair", "head", (head[0] - 0.07 * self.hs, head[1] + 0.15 * self.hs)),
        ]
        s = self.size
        heel, toe = -0.026 * s, 0.062 * s * (1.0 if self.age != "child" else 0.9)
        self.contacts = [
            ("foot_n", (an[0] + heel, an[1] - b.foot)),
            ("foot_n", (an[0] + toe, an[1] - b.foot)),
            ("foot_f", (af[0] + heel, af[1] - b.foot)),
            ("foot_f", (af[0] + toe, af[1] - b.foot)),
            ("shin_n", (kn[0] + 0.03 * s, kn[1])),
            ("shin_f", (kf[0] + 0.03 * s, kf[1])),
            ("root", (0.0, -0.06 * s)),
            ("spine", (-b.depth, b.torso * 0.75)),
            ("head", (head[0] - 0.07 * self.hs, head[1] + 0.1 * self.hs)),
            ("hand_n", (wr[0], wr[1] - 0.05 * s)),
            ("hand_f", (wr[0], wr[1] - 0.05 * s)),
        ]
        self._static = self._static_parts()

    @property
    def hs(self) -> float:
        """The scale of the face's drawing: an adult head is 0.21 tall."""
        return self.body.head / 0.21

    def H(self, pts: Sequence[Sequence[float]] | np.ndarray) -> np.ndarray:
        """Head-drawing points (an adult head, joint at the origin) in rest space."""
        p = np.asarray(pts, np.float32)
        hx, hy = self.j["head"]
        return np.stack([hx + p[:, 0] * self.hs, hy + p[:, 1] * self.hs], axis=1).astype(np.float32)

    def _static_parts(self) -> dict[str, Part]:
        """The parts that do not change with the face or the action, cut once."""
        b, j, s = self.body, self.j, self.size
        L = b.limb
        p: dict[str, Part] = {}
        dressy = self.top in ("dress", "robe")
        sleeve_fore = "skin" if self.top == "dress" else ("top" if self.top != "armor" else "metal")
        legs = "skin" if self.top == "dress" else ("top" if self.top == "suit" else "bottom")
        for side, shade in (("f", 0.2), ("n", 0.0)):
            k, a = j["k" + side], j["a" + side]
            hj = j["h" + side]
            near = side == "n"
            p["thigh_" + side] = Part(
                "thigh_" + side, self._e(capsule(hj, k, 0.046 * L, 0.035 * L), "thigh" + side), legs, shade=shade,
            )
            p["shin_" + side] = Part(
                "shin_" + side, self._e(capsule(k, a, 0.034 * L, 0.025 * L), "shin" + side),
                "metal" if self.top == "armor" else legs, shade=shade,
                pins=(k,) if near and self.top != "robe" else (),
            )
            shoe = smooth_poly(
                [(a[0] - 0.03 * s, a[1] - b.foot), (a[0] + 0.062 * s, a[1] - b.foot),
                 (a[0] + 0.07 * s, a[1] - b.foot + 0.017 * s), (a[0] + 0.044 * s, a[1] - b.foot + 0.036 * s),
                 (a[0] + 0.012 * s, a[1] + 0.012 * s), (a[0] - 0.024 * s, a[1] + 0.012 * s),
                 (a[0] - 0.034 * s, a[1] - b.foot + 0.018 * s)], 5)
            p["foot_" + side] = Part("foot_" + side, self._e(shoe, "foot" + side), "shoe", shade=shade)
            sh, el, wr = j["sh"], j["el"], j["wr"]
            p["arm_" + side] = Part(
                "arm_" + side, self._e(capsule(sh, el, 0.03 * L, 0.024 * L), "arm" + side),
                "top" if self.top != "armor" else "bottom", shade=shade, pins=(sh,) if near else (),
            )
            if self.top == "robe":
                bell = smooth_poly([(el[0] - 0.024 * L, el[1] + 0.01 * s), (el[0] + 0.024 * L, el[1] + 0.01 * s),
                                    (wr[0] + 0.045 * L, wr[1] + 0.004 * s), (wr[0] - 0.035 * L, wr[1] - 0.004 * s)], 4)
                fore = bell
            else:
                fore = capsule(el, wr, 0.024 * L, 0.02 * L)
            p["fore_" + side] = Part("fore_" + side, self._e(fore, "fore" + side), sleeve_fore, shade=shade, pins=(el,) if near else ())
        # the body: a bean in profile, chest forward and back curved, with a waist under a dress
        d, t, belly = b.depth, b.torso, b.belly
        waist = 0.84 if self.top in ("dress", "robe") else 0.95
        torso = smooth_poly([
            (0.95 * d, -0.03 * s), (d + belly, 0.24 * t), (waist * d + belly * 0.5, 0.46 * t),
            (1.02 * d, 0.7 * t), (0.84 * d, 0.9 * t), (0.3 * d, 1.02 * t), (-0.5 * d, 1.0 * t),
            (-0.94 * d, 0.88 * t), (-1.0 * d, 0.64 * t), (-waist * 0.96 * d, 0.38 * t), (-0.96 * d, 0.1 * t),
            (-0.98 * d, -0.03 * s),
        ], 6)
        p["torso"] = Part("spine", self._e(torso, "torso"), "top" if self.top != "armor" else "metal",
                          pins=(j["hn"],) if not dressy else ())
        p["pelvis"] = Part("root", self._e(ellipse(0, -0.012 * s, d * 1.02, 0.056 * s, 24), "pelvis"),
                           "bottom" if self.top not in ("suit", "dress") else ("top" if self.top == "suit" else "skin"))
        p["neck"] = Part("neck", self._e(capsule((j["neck"][0], j["neck"][1] - 0.03 * s), (j["head"][0], j["head"][1] + 0.01 * s), 0.028 * L, 0.026 * L), "neck"),
                         "skin")
        return p

    # -- the face and the head
    def _head(self, pose: dict[str, float], back: bool) -> list[Part]:
        """The head's parts: the hair behind (`back`) or the head, its face, and what sits on it."""
        H = self.H
        parts: list[Part] = []
        style = self.hair
        if back:
            if style == "long":
                parts.append(Part("head", self._e(H(smooth_poly([
                    (0.0, 0.214), (-0.07, 0.192), (-0.102, 0.12), (-0.11, 0.02), (-0.104, -0.08), (-0.112, -0.13),
                    (-0.082, -0.152), (-0.05, -0.136), (-0.032, -0.07), (-0.026, 0.0), (-0.01, 0.07), (0.02, 0.15)], 6)),
                    "hairback"), "hair"))
            elif style == "ponytail":
                parts.append(Part("hair", self._e(H(smooth_poly([
                    (-0.062, 0.176), (-0.1, 0.168), (-0.126, 0.124), (-0.136, 0.05), (-0.128, -0.02), (-0.11, -0.06),
                    (-0.104, -0.012), (-0.098, 0.06), (-0.084, 0.126)], 6)), "tail"), "hair"))
                parts.append(Part("hair", H(ellipse(-0.074, 0.16, 0.016, 0.02, 14)), "accent", edge="clean"))
            elif style == "bun":
                parts.append(Part("head", self._e(H(ellipse(-0.064, 0.196, 0.047, 0.045, 22)), "bun"), "hair"))
            return parts
        # the ear, the head, the nose
        head = smooth_poly([
            (0.01, 0.208), (0.072, 0.18), (0.098, 0.128), (0.1, 0.098), (0.097, 0.058), (0.08, 0.018),
            (0.04, -0.004), (-0.012, 0.008), (-0.058, 0.04), (-0.08, 0.1), (-0.062, 0.168)], 7)
        if self.age == "child":
            head = smooth_poly([
                (0.01, 0.212), (0.076, 0.18), (0.1, 0.12), (0.1, 0.07), (0.088, 0.03), (0.058, 0.004),
                (0.01, -0.002), (-0.04, 0.018), (-0.078, 0.07), (-0.084, 0.13), (-0.06, 0.188)], 7)
        parts.append(Part("head", self._e(H(head), "head"), "skin"))
        parts.append(Part("head", H(ellipse(-0.014, 0.088, 0.015, 0.021, 16)), "skin-dark", edge="clean", shadow=False))
        nose = smooth_poly([(0.093, 0.104), (0.114, 0.079), (0.117, 0.066), (0.104, 0.06), (0.092, 0.066)], 4)
        if self.age == "child":
            nose = smooth_poly([(0.096, 0.088), (0.112, 0.07), (0.107, 0.06), (0.094, 0.062)], 4)
        parts.append(Part("head", self._e(H(nose), "nose", 0.001), "skin"))
        cheek_y = 0.05 if self.age != "child" else 0.045
        parts.append(Part("head", H(ellipse(0.036, cheek_y, 0.017, 0.011, 18)), "blush", edge="clean", shadow=False))
        if "beard" in self.extras:
            parts.append(Part("head", self._e(H(smooth_poly([
                (-0.012, 0.074), (0.0, 0.03), (0.03, -0.012), (0.06, -0.03), (0.088, -0.02), (0.104, 0.012),
                (0.1, 0.042), (0.084, 0.05), (0.062, 0.03), (0.04, 0.038), (0.02, 0.062)], 6)), "beard"), "beard"))
            parts.append(Part("head", self._e(H(smooth_poly([
                (0.05, 0.058), (0.078, 0.064), (0.1, 0.058), (0.104, 0.046), (0.082, 0.05), (0.058, 0.046)], 4)), "stache"), "beard"))
        parts += self._face(pose)
        parts += self._hair_front()
        if "glasses" in self.extras:
            ring = [H(ellipse(0.046, 0.1, 0.021, 0.019, 22)), H(ellipse(0.046, 0.1, 0.015, 0.013, 22))]
            ring2 = [H(ellipse(0.092, 0.1, 0.012, 0.017, 18)), H(ellipse(0.092, 0.1, 0.007, 0.012, 18))]
            parts.append(Part("head", ring[0], "frames", edge="clean", shadow=False, holes=(ring[1],)))
            parts.append(Part("head", ring2[0], "frames", edge="clean", shadow=False, holes=(ring2[1],)))
            parts.append(Part("head", H(poly((0.066, 0.104), (0.082, 0.106), (0.082, 0.1), (0.066, 0.098))), "frames", edge="clean", shadow=False))
            parts.append(Part("head", H(poly((0.026, 0.106), (-0.008, 0.1), (-0.008, 0.094), (0.026, 0.098))), "frames", edge="clean", shadow=False))
        if "hat" in self.extras:
            parts.append(Part("head", self._e(H(smooth_poly([
                (-0.06, 0.18), (-0.058, 0.27), (-0.03, 0.29), (0.04, 0.29), (0.07, 0.272), (0.074, 0.19)], 5)), "hatcrown"), "hat"))
            parts.append(Part("head", H(poly((-0.058, 0.2), (0.073, 0.2), (0.073, 0.222), (-0.058, 0.222))), "hatband", shadow=False, edge="clean"))
            parts.append(Part("head", self._e(H(smooth_poly([
                (-0.12, 0.178), (-0.06, 0.198), (0.06, 0.2), (0.135, 0.19), (0.12, 0.176), (0.0, 0.172)], 4)), "brim"), "hat"))
        if "crown" in self.extras:
            pts = [(-0.068, 0.168), (0.078, 0.176), (0.082, 0.27), (0.058, 0.226), (0.036, 0.284), (0.012, 0.228),
                   (-0.012, 0.284), (-0.034, 0.226), (-0.058, 0.272)]
            parts.append(Part("head", self._e(H(poly(*pts)), "crown"), "gold"))
            for i, (cx, cy) in enumerate(((-0.04, 0.19), (0.006, 0.192), (0.052, 0.194))):
                parts.append(Part("head", H(ellipse(cx, cy, 0.009, 0.011, 12)), ("jewel", "jewel2", "jewel")[i], edge="clean", shadow=False))
        return parts

    def _face(self, pose: dict[str, float]) -> list[Part]:
        """Eyes, brows, and mouth, drawn from the pose's face numbers."""
        H = self.H
        out: list[Part] = []
        child = self.age == "child"
        eye_y = 0.098 if not child else 0.085
        eyes = ((0.046 if not child else 0.04, 1.0), (0.088 if not child else 0.085, 0.72))
        opened = max(0.0, pose.get("eye", 1.0))
        size = 1.0 if not child else 1.18
        for i, (ex, w) in enumerate(eyes):
            if pose.get("smile", 0) > 0.5:
                arc = ellipse(ex, eye_y - 0.006, 0.013 * w * size, 0.011 * size, 9, 20, 160)
                inner = ellipse(ex, eye_y - 0.006, 0.0085 * w * size, 0.0062 * size, 9, 160, 20)
                out.append(Part("head", H(np.concatenate([arc, inner])), "ink", edge="clean", shadow=False))
            elif pose.get("white", 0) > 0.5 and opened > 0.3:
                ry = 0.019 * size * opened
                out.append(Part("head", H(ellipse(ex, eye_y, 0.0165 * w * size, ry, 20)), "eyewhite", edge="clean", shadow=False))
                out.append(Part("head", H(ellipse(ex + 0.004 * w, eye_y + 0.001, 0.0068 * w * size, 0.0085 * size, 14)), "ink", edge="clean", shadow=False))
            elif opened < 0.25:
                out.append(Part("head", H(capsule((ex - 0.011 * w, eye_y - 0.004), (ex + 0.011 * w, eye_y - 0.004), 0.0028, 0.0028, 5)), "ink", edge="clean", shadow=False))
            else:
                ry = 0.0165 * size * min(1.25, opened)
                out.append(Part("head", H(ellipse(ex, eye_y, 0.0122 * w * size, ry, 16)), "ink", edge="clean", shadow=False))
                if opened > 0.55:
                    out.append(Part("head", H(ellipse(ex + 0.004 * w, eye_y + ry * 0.4, 0.0038 * size, 0.0038 * size, 8)), "eyewhite", edge="clean", shadow=False))
                if opened < 0.8:
                    lid = poly((ex - 0.016 * w, eye_y + 0.02), (ex + 0.016 * w, eye_y + 0.02),
                               (ex + 0.016 * w, eye_y + ry * (2 * opened - 1.0)), (ex - 0.016 * w, eye_y + ry * (2 * opened - 1.0)))
                    out.append(Part("head", H(lid), "skin", edge="clean", shadow=False))
            # brows: the inner end is the one toward the nose, the front for both eyes in this view
            tilt = math.radians(pose.get("tilt", 0.0))
            by = eye_y + (0.03 if not child else 0.032) + 0.013 * pose.get("raise_", 0.0)
            half = 0.014 * w
            inner = (ex + half, by + math.tan(tilt) * half) if i == 0 else (ex - half, by + math.tan(tilt) * half)
            outer = (ex - half, by - math.tan(tilt) * half * 0.4) if i == 0 else (ex + half, by - math.tan(tilt) * half * 0.4)
            out.append(Part("head", H(capsule(outer, inner, 0.0042, 0.0048, 5)), "brow", edge="clean", shadow=False))
        # the mouth
        cx, cy = (0.07, 0.036) if not child else (0.066, 0.03)
        w = 0.015 * pose.get("wide", 1.0)
        curve = pose.get("curve", 0.0) * 0.011
        opening = max(pose.get("open_", 0.0), pose.get("mouth", 0.0))
        xs = np.linspace(-w, w, 9)
        top = cy + curve * (xs / w) ** 2 - curve * 0.35
        if opening > 0.08:
            depth = (0.006 + 0.028 * opening) * (1.0 - (xs / w) ** 2) ** 0.7
            upper = np.stack([cx + xs, top + 0.0015], axis=1)
            lower = np.stack([cx + xs[::-1], (top - depth)[::-1]], axis=1)
            out.append(Part("head", H(np.concatenate([upper, lower])), "mouth", edge="clean", shadow=False))
        else:
            th = 0.0026
            upper = np.stack([cx + xs, top + th], axis=1)
            lower = np.stack([cx + xs[::-1], top[::-1] - th], axis=1)
            out.append(Part("head", H(np.concatenate([upper, lower])), "ink", edge="clean", shadow=False))
        return out

    def _hair_front(self) -> list[Part]:
        """The hair over the head: the cap and fringe of each style."""
        H = self.H
        style = self.hair
        if style == "bald":
            if self.age == "elder":
                return [Part("head", self._e(H(smooth_poly([
                    (-0.072, 0.142), (-0.086, 0.09), (-0.07, 0.046), (-0.04, 0.05), (-0.034, 0.09), (-0.05, 0.134)], 5)), "fringe"), "hair")]
            return []
        if style == "curly":
            pts = []
            for k in range(15):
                a = math.radians(-40 + k * 15.5)
                r = 0.118 + (0.012 if k % 2 else 0.0)
                pts.append((0.004 + math.cos(a + math.pi / 2) * r * 0.92, 0.112 + math.sin(a + math.pi / 2) * r))
            pts = [(x, y) for x, y in pts]
            pts += [(-0.045, 0.05), (-0.03, 0.1), (0.02, 0.15), (0.07, 0.16), (0.098, 0.15)]
            return [Part("head", self._e(H(smooth_poly(pts, 4)), "curly", 0.002), "hair")]
        if style == "long":
            cap = [(0.104, 0.13), (0.096, 0.17), (0.06, 0.208), (0.0, 0.226), (-0.06, 0.206), (-0.094, 0.15),
                   (-0.1, 0.07), (-0.078, 0.022), (-0.04, 0.036), (-0.012, 0.07), (0.006, 0.112), (0.03, 0.128),
                   (0.06, 0.122)]
            return [Part("head", self._e(H(smooth_poly(cap, 5)), "cap"), "hair")]
        tight = style in ("bun", "ponytail")
        cap = [(0.098, 0.152), (0.082, 0.194), (0.02, 0.222 - (0.004 if tight else 0)), (-0.05, 0.204),
               (-0.088, 0.142), (-0.084 if not tight else -0.08, 0.07), (-0.066, 0.036),
               (-0.038, 0.062), (-0.024, 0.11), (0.012, 0.14), (0.056, 0.148)]
        out = [Part("head", self._e(H(smooth_poly(cap, 5)), "cap"), "hair")]
        if style == "short":
            out.append(Part("head", self._e(H(smooth_poly([
                (0.044, 0.152), (0.084, 0.168), (0.106, 0.146), (0.09, 0.132), (0.062, 0.136)], 4)), "tuft", 0.001), "hair", shadow=False))
        return out

    # -- the tools and the dynamic clothes
    def _skirt(self, solved: Solved) -> list[Part]:
        """A dress, a robe, or a coat's tails: hung from the waist and spread by the knees."""
        if self.top not in ("dress", "robe", "coat", "armor", "suit"):
            return []
        s = self.size
        d = self.body.depth
        waist_y = {"dress": 0.06, "robe": 0.08, "coat": 0.03, "armor": 0.0, "suit": 0.0}[self.top] * s
        back = solved.point("spine", (-d * 0.98, waist_y))
        front = solved.point("spine", (d + 0.008 * s + self.body.belly, waist_y))
        if self.top == "robe":
            ends = [solved.point("foot_" + k, (self.j["a" + k][0], self.j["a" + k][1] + 0.02 * s)) for k in "nf"]
            flare = 0.07 * s
        elif self.top == "dress":
            ends = [solved.point("shin_" + k, (self.j["k" + k][0], self.j["k" + k][1] - 0.01 * s)) for k in "nf"]
            flare = 0.075 * s
        else:
            frac = {"coat": 0.62, "armor": 0.35, "suit": 0.22}[self.top]
            ends = [solved.point("thigh_" + k, (self.j["h" + k][0], self.j["h" + k][1] - self.body.thigh * frac)) for k in "nf"]
            flare = {"coat": 0.05, "armor": 0.035, "suit": 0.03}[self.top] * s
        lo_x = min(min(e[0] for e in ends) - flare, back[0] - flare * 0.4)
        hi_x = max(max(e[0] for e in ends) + flare, front[0] + flare * 0.4)
        hem_y = min(e[1] for e in ends)
        r = 0.012 * s
        pts = smooth_poly([
            tuple(back), (lo_x + r * 0.4, hem_y + r * 1.6), (lo_x, hem_y + r * 0.4), (lo_x + r, hem_y),
            ((lo_x + hi_x) / 2, hem_y - 0.004 * s), (hi_x - r, hem_y), (hi_x, hem_y + r * 0.4),
            (hi_x - r * 0.4, hem_y + r * 1.6), tuple(front)], 4)
        material = {"armor": "bottom", "suit": "top"}.get(self.top, "top")
        out = [Part(None, rough(pts, 0.0016 * s, self.seed ^ 77, 0.05 * s), material)]
        if self.top == "armor":
            for k in range(3):
                y0 = back[1] - (back[1] - hem_y) * (0.25 + k * 0.25)
                out.append(Part(None, poly((lo_x + 0.01 * s, y0), (hi_x - 0.01 * s, y0), (hi_x - 0.012 * s, y0 - 0.006 * s), (lo_x + 0.012 * s, y0 - 0.006 * s)),
                                "metal-dark", edge="clean", shadow=False))
        return out

    def _torso_details(self) -> list[Part]:
        """What dresses the torso: collars, belts, sashes, buttons, plates, lapels, a tie, all inside the chest's outline."""
        s, d, t, belly = self.size, self.body.depth, self.body.torso, self.body.belly
        out: list[Part] = []

        def flat(points: list[tuple[float, float]], material: str) -> None:
            out.append(Part("spine", poly(*points), material, edge="clean", shadow=False))

        if self.top == "shirt":
            flat([(-0.97 * d, 0.004 * s), (0.97 * d + belly, 0.004 * s), (0.97 * d + belly, 0.028 * s), (-0.97 * d, 0.028 * s)], "belt")
            out.append(Part("spine", smooth_poly([(0.06 * d, 1.0 * t), (0.62 * d, 0.9 * t), (0.84 * d, 0.95 * t), (0.4 * d, 1.03 * t)], 3), "collar", shadow=False))
        elif self.top == "coat":
            flat([(0.3 * d, 1.01 * t), (0.82 * d, 0.9 * t), (1.0 * d + 0.3 * belly, 0.6 * t), (0.66 * d, 0.8 * t)], "top-dark")
            for k in range(3):
                out.append(Part("spine", ellipse(0.8 * d + belly * 0.6, (0.1 + k * 0.17) * t, 0.0065 * s, 0.0065 * s, 10), "button", edge="clean", shadow=False))
        elif self.top == "suit":
            flat([(0.3 * d, 1.01 * t), (0.82 * d, 0.9 * t), (0.99 * d, 0.6 * t)], "collar")
            flat([(0.74 * d, 0.9 * t), (0.86 * d, 0.88 * t), (1.0 * d + 0.3 * belly, 0.58 * t), (0.93 * d + 0.3 * belly, 0.54 * t)], "accent")
            flat([(0.28 * d, 1.0 * t), (0.5 * d, 0.86 * t), (0.99 * d + 0.4 * belly, 0.42 * t), (0.96 * d + 0.4 * belly, 0.52 * t)], "top-dark")
        elif self.top in ("dress", "robe"):
            flat([(-0.9 * d, 0.2 * t), (0.9 * d + belly * 0.6, 0.2 * t), (0.88 * d + belly * 0.6, 0.3 * t), (-0.88 * d, 0.3 * t)], "accent")
            if self.top == "robe":
                flat([(0.3 * d, 1.01 * t), (0.8 * d, 0.9 * t), (0.94 * d, 0.32 * t), (0.8 * d, 0.32 * t)], "accent")
            else:
                out.append(Part("spine", smooth_poly([(0.06 * d, 1.0 * t), (0.62 * d, 0.9 * t), (0.84 * d, 0.95 * t), (0.4 * d, 1.03 * t)], 3), "collar", shadow=False))
        elif self.top == "armor":
            for k in range(3):
                y = (0.3 + k * 0.2) * t
                flat([(-0.94 * d, y), (0.98 * d, y + 0.004 * s), (0.98 * d, y + 0.011 * s), (-0.94 * d, y + 0.007 * s)], "metal-dark")
            flat([(-0.96 * d, 0.0), (0.96 * d + belly, 0.0), (0.96 * d + belly, 0.026 * s), (-0.96 * d, 0.026 * s)], "belt")
        return out

    def _hand(self, side: str, pose: dict[str, float]) -> list[Part]:
        """A mitten hand with a thumb; a pointing finger, or a fist."""
        wr = self.j["wr"]
        s = self.size * self.body.limb
        shade = 0.2 if side == "f" else 0.0
        bone = "hand_" + side
        if pose.get("fist", 0) > 0.5:
            return [Part(bone, self._e(ellipse(wr[0] + 0.002 * s, wr[1] - 0.02 * s, 0.022 * s, 0.022 * s, 18), "fist" + side), "skin", shade=shade)]
        out = [Part(bone, self._e(ellipse(wr[0], wr[1] - 0.026 * s, 0.021 * s, 0.028 * s, 20), "hand" + side), "skin", shade=shade)]
        if side == "n" and pose.get("point", 0) > 0.5:
            out.append(Part(bone, self._e(capsule((wr[0] + 0.004 * s, wr[1] - 0.04 * s), (wr[0] + 0.006 * s, wr[1] - 0.075 * s), 0.0085 * s, 0.007 * s, 6), "finger"), "skin"))
        else:
            out.append(Part(bone, self._e(ellipse(wr[0] + 0.016 * s, wr[1] - 0.016 * s, 0.009 * s, 0.012 * s, 12), "thumb" + side), "skin", shade=shade))
        return out

    def _tools(self, pose: dict[str, float], solved: Solved) -> tuple[list[Part], list[Part]]:
        """The tools a person carries: those behind the body and those in the near hand."""
        s = self.size
        behind: list[Part] = []
        front: list[Part] = []
        wr = self.j["wr"]
        if "sword" in self.extras:
            if pose.get("point", 0) > 0.5:
                g = (wr[0], wr[1] - 0.028 * s)
                front.append(Part("hand_n", self._e(poly((g[0] - 0.008 * s, g[1]), (g[0] + 0.008 * s, g[1]), (g[0] + 0.006 * s, g[1] - 0.3 * s), (g[0], g[1] - 0.33 * s), (g[0] - 0.006 * s, g[1] - 0.3 * s)), "blade"), "blade"))
                front.append(Part("hand_n", rounded(g[0] - 0.03 * s, g[1] - 0.008 * s, g[0] + 0.03 * s, g[1] + 0.006 * s, 0.005 * s), "hilt"))
            else:
                hip = (-0.01 * s, -0.01 * s)
                sheath = capsule((hip[0] + 0.03 * s, hip[1] + 0.02 * s), (hip[0] - 0.2 * s, hip[1] - 0.2 * s), 0.013 * s, 0.01 * s, 6)
                behind.append(Part("root", self._e(sheath, "sheath"), "sheath"))
                behind.append(Part("root", capsule((hip[0] + 0.03 * s, hip[1] + 0.02 * s), (hip[0] + 0.085 * s, hip[1] + 0.07 * s), 0.008 * s, 0.008 * s, 5), "hilt"))
                behind.append(Part("root", capsule((hip[0] + 0.012 * s, hip[1] + 0.05 * s), (hip[0] + 0.05 * s, hip[1] + 0.012 * s), 0.007 * s, 0.007 * s, 5), "hilt"))
        side = "n" if pose.get("tool", 1.0) >= 0 else "f"
        holder = front if side == "n" else behind
        hand = solved.point("hand_" + side, (wr[0], wr[1] - 0.026 * s))
        if self.tool == "cane":
            top = hand + np.array([0.004 * s, 0.03 * s], np.float32)
            bottom = np.array([top[0] + 0.012 * s, min(top[1] - 0.05 * s, 0.0)], np.float32)
            stick = capsule(top, bottom, 0.0085 * s, 0.0075 * s, 5)
            hook = np.concatenate([ellipse(top[0] - 0.026 * s, top[1], 0.034 * s, 0.026 * s, 10, 0, 180),
                                   ellipse(top[0] - 0.026 * s, top[1], 0.019 * s, 0.012 * s, 10, 180, 0)])
            holder.append(Part(None, stick, "wood"))
            holder.append(Part(None, hook, "wood"))
        elif self.tool == "staff":
            rise = max(0.0, 0.48 * s - float(hand[1]))
            top = hand + np.array([0.006 * s, 0.5 * s + rise], np.float32)
            bottom = np.array([hand[0] - 0.006 * s, hand[1] - 0.48 * s + rise], np.float32)
            holder.append(Part(None, rough(capsule(bottom, top, 0.011 * s, 0.013 * s, 5), 0.0016 * s, self.seed ^ 5, 0.05 * s), "wood"))
            holder.append(Part(None, rough(np.concatenate([ellipse(top[0] - 0.03 * s, top[1], 0.042 * s, 0.04 * s, 14, -10, 200),
                                                          ellipse(top[0] - 0.03 * s, top[1], 0.026 * s, 0.024 * s, 14, 200, -10)]),
                                          0.0012 * s, self.seed ^ 6, 0.04 * s), "wood"))
        return behind, front

    def _carry(self) -> tuple[list[Part], list[Part]]:
        """The scarf and the bag: what goes over the torso, and what over the near hip."""
        s, d, t = self.size, self.body.depth, self.body.torso
        over: list[Part] = []
        hip: list[Part] = []
        if "bag" in self.extras:
            over.append(Part("spine", poly((d * 0.2, t - 0.004 * s), (d * 0.62, t - 0.012 * s), (-d * 0.3, 0.02 * s), (-d * 0.62, 0.03 * s)), "strap", edge="clean"))
            bag = rounded(-d * 1.5, -0.1 * s, -d * 0.2, 0.02 * s, 0.018 * s)
            hip.append(Part("spine", self._e(bag, "bag"), "bag"))
            hip.append(Part("spine", self._e(rounded(-d * 1.52, -0.03 * s, -d * 0.18, 0.026 * s, 0.014 * s), "flap"), "bag-dark", shadow=False))
        if "scarf" in self.extras:
            over.append(Part("spine", self._e(rounded(-d * 0.8, t - 0.036 * s, d * 0.95, t + 0.02 * s, 0.024 * s), "scarf"), "scarf"))
            over.append(Part("spine", self._e(poly((d * 0.2, t - 0.02 * s), (d * 0.75, t - 0.02 * s), (d * 0.95, t - 0.15 * s), (d * 0.45, t - 0.16 * s)), "scarftail"), "scarf"))
        return over, hip

    def parts(self, pose: dict[str, float], solved: Solved) -> list[Part]:
        """The person laid down from the far side to the near: far limbs, body, head, near arm."""
        st = self._static
        behind, held = self._tools(pose, solved)
        over, hip = self._carry()
        out: list[Part] = []
        out += self._head(pose, back=True)
        out += [st["arm_f"], st["fore_f"]] + self._hand("f", pose)
        out += [st["thigh_f"], st["shin_f"], st["foot_f"]]
        out += behind
        out += [st["pelvis"], st["thigh_n"], st["shin_n"], st["foot_n"]]
        if self.top in ("dress", "robe", "coat"):
            out += self._skirt(solved)
        out += [st["neck"], st["torso"]]
        out += self._torso_details()
        if self.top in ("armor", "suit"):
            out += self._skirt(solved)
        if self.top == "armor":
            sh = self.j["sh"]
            out.append(Part("arm_f", self._e(ellipse(sh[0], sh[1] - 0.01 * self.size, 0.045 * self.size, 0.036 * self.size, 18, -10, 190), "pauldron_f"), "metal", shade=0.2))
        out += over
        out += self._head(pose, back=False)
        out += hip
        out += [st["arm_n"]]
        if self.top == "armor":
            sh = self.j["sh"]
            out.append(Part("arm_n", self._e(ellipse(sh[0], sh[1] - 0.01 * self.size, 0.047 * self.size, 0.038 * self.size, 18, -10, 190), "pauldron_n"), "metal", pins=(sh,)))
        out += [st["fore_n"]] + self._hand("n", pose)
        out += held
        return out

    def color(self, material: str) -> tuple[int, int, int]:
        """The paper of each of a person's materials."""
        skin = self.skin
        extra = self.extra_colors
        hat = self.c1 if self.top not in ("suit", "coat") else ROLES["charcoal"]
        hat = extra.get("hat", hat if hat != self.c0 else ROLES["charcoal"])
        scarf = extra.get("scarf", ROLES["ochre"] if self.c0 != ROLES["ochre"] else ROLES["terracotta"])
        bag = extra.get("bag", ROLES["umber"] if self.c0 != ROLES["umber"] else ROLES["ochre"])
        light_hair = sum(self.hair_color) > 560
        table = {
            "skin": skin,
            "skin-dark": core.mix(skin, ROLES["terracotta"], 0.22),
            "blush": core.mix(skin, ROLES["rose"], 0.55) if sum(skin) > 400 else core.mix(skin, ROLES["terracotta"], 0.35),
            "hair": self.hair_color,
            "brow": core.mix(self.hair_color, ROLES["charcoal"], 0.3 if not light_hair else 0.15),
            "top": self.c0,
            "top-dark": core.mix(self.c0, ROLES["charcoal"], 0.28),
            "bottom": self.c1 if self.top != "dress" else skin,
            "accent": self.c1,
            "shoe": ROLES["charcoal"] if self.seed % 3 else ROLES["umber"],
            "ink": ROLES["charcoal"],
            "mouth": core.mix(ROLES["charcoal"], ROLES["terracotta"], 0.35),
            "eyewhite": ROLES["white"],
            "metal": ROLES["stone"] if self.top != "armor" else self.c0,
            "metal-dark": core.mix(self.c0 if self.top == "armor" else ROLES["stone"], ROLES["charcoal"], 0.3),
            "gold": extra.get("crown", ROLES["ochre"]),
            "jewel": ROLES["terracotta"],
            "jewel2": ROLES["sky"],
            "wood": extra.get(self.tool or "", ROLES["umber"]),
            "blade": core.mix(ROLES["white"], ROLES["stone"], 0.4),
            "hilt": core.mix(extra.get("sword", ROLES["ochre"]), ROLES["charcoal"], 0.3),
            "sheath": core.mix(extra.get("sword", ROLES["umber"]), ROLES["charcoal"], 0.35),
            "frames": extra.get("glasses", ROLES["charcoal"]),
            "beard": extra.get("beard", self.hair_color),
            "scarf": scarf,
            "bag": bag,
            "bag-dark": core.mix(bag, ROLES["charcoal"], 0.3),
            "strap": core.mix(ROLES["umber"], ROLES["charcoal"], 0.3),
            "hat": hat,
            "hatband": self.c0 if hat != self.c0 else ROLES["cream"],
            "belt": core.mix(ROLES["umber"], ROLES["charcoal"], 0.4),
            "collar": ROLES["white"] if self.c0 != ROLES["white"] else ROLES["cream"],
            "button": ROLES["charcoal"],
        }
        return table.get(material, ROLES["charcoal"])

    # -- poses
    def rotations(self, pose: dict[str, float]) -> dict[str, float]:
        """The pose's named angles as bone rotations; posture (an elder's stoop) is added here."""
        g = pose.get
        return {
            "root": -g("pitch", 0.0),
            "spine": -(g("lean", 0.0) + self.body.lean),
            "neck": -(g("neck", 0.0) + self.body.stoop),
            "head": -g("nod", 0.0) + self.body.stoop * 0.6,
            "arm_n": g("sh_n", 0.0), "fore_n": g("el_n", 0.0), "hand_n": g("wr_n", 0.0),
            "arm_f": g("sh_f", 0.0), "fore_f": g("el_f", 0.0), "hand_f": g("wr_f", 0.0),
            "thigh_n": g("hip_n", 0.0), "shin_n": -g("knee_n", 0.0), "foot_n": g("ankle_n", 0.0),
            "thigh_f": g("hip_f", 0.0), "shin_f": -g("knee_f", 0.0), "foot_f": g("ankle_f", 0.0),
            "hair": g("hair", 0.0),
        }

    def pose(self, action: str, t: float, phase: float, opts: dict) -> dict[str, float]:
        """A person's pose for an action (see [`ACTIONS`]); `opts` carries `seat` and `aim`."""
        p = dict(NEUTRAL)
        breath = sway(t, 84.0)
        base_arm = {"sh_n": 3.0, "el_n": 10.0, "sh_f": 5.0, "el_f": 12.0, "knee_n": 2.0, "knee_f": 3.0}
        if self.tool == "staff":
            base_arm.update(sh_n=24.0, el_n=62.0, wr_n=-6.0)
        elif self.tool == "cane":
            base_arm.update(sh_n=14.0, el_n=16.0)
        if action in ("stand", "talk"):
            p.update(base_arm)
            p.update(lean=0.8 * breath, sh_n=base_arm["sh_n"] + 1.4 * breath, sh_f=base_arm["sh_f"] - 1.2 * breath,
                     hip_f=-4.0, hip_n=3.0, ankle_n=-3.0, ankle_f=4.0, hair=1.5 * breath)
            if action == "talk":
                g1 = math.sin(2 * math.pi * t / 46.0)
                g2 = math.sin(2 * math.pi * t / 29.0 + 1.0)
                if self.tool is None:
                    p.update(sh_n=22.0 + 9.0 * g1, el_n=58.0 + 16.0 * g2, wr_n=-10.0)
                p.update(nod=2.5 * g2, lean=1.5 + 0.8 * breath)
        elif action in ("walk", "run"):
            n, f = phase, (phase + 0.5) % 1.0
            if action == "walk":
                hip = [(0, 24), (0.1, 21), (0.25, 7), (0.4, -9), (0.5, -18), (0.6, -16), (0.7, -1), (0.8, 16), (0.9, 26)]
                knee = [(0, 3), (0.1, 15), (0.25, 7), (0.4, 4), (0.5, 12), (0.6, 36), (0.7, 58), (0.8, 40), (0.9, 9)]
                ankle = [(0, 14), (0.1, 3), (0.25, -1), (0.4, -6), (0.5, -15), (0.6, -30), (0.7, -12), (0.8, 3), (0.9, 12)]
                swing, bend, lean = 20.0, 14.0, 4.0
            else:
                hip = [(0, 38), (0.12, 22), (0.3, -12), (0.42, -30), (0.55, -22), (0.7, 20), (0.85, 50), (0.95, 46)]
                knee = [(0, 18), (0.12, 30), (0.3, 18), (0.42, 22), (0.55, 88), (0.7, 118), (0.85, 70), (0.95, 30)]
                ankle = [(0, 8), (0.12, -2), (0.3, -10), (0.42, -38), (0.55, -40), (0.7, -10), (0.85, 5), (0.95, 10)]
                swing, bend, lean = 52.0, 82.0, 13.0
                p["lift"] = 0.03 * max(0.0, math.cos(4 * math.pi * (phase - 0.47))) ** 3
            p.update(hip_n=cyc(hip, n), knee_n=cyc(knee, n), ankle_n=cyc(ankle, n),
                     hip_f=cyc(hip, f), knee_f=cyc(knee, f), ankle_f=cyc(ankle, f))
            c = math.cos(2 * math.pi * phase)
            p.update(sh_n=-swing * c, sh_f=swing * c,
                     el_n=bend + (8.0 if action == "walk" else 10.0) * (1 - c) / 2,
                     el_f=bend + (8.0 if action == "walk" else 10.0) * (1 + c) / 2,
                     lean=lean, nod=1.5 * math.sin(4 * math.pi * phase), hair=-6.0 - 5.0 * math.sin(4 * math.pi * phase))
            if self.tool == "staff":
                p.update(sh_n=24.0 + 0.3 * p["sh_n"], el_n=62.0, wr_n=-6.0)
            elif self.tool == "cane":
                p.update(sh_n=14.0 + 0.6 * p["sh_n"], el_n=16.0)
        elif action == "point":
            aim = opts.get("aim", 0.0)
            p.update(base_arm)
            p.update(sh_n=86.0 + aim, el_n=4.0, wr_n=-4.0, point=1.0, lean=3.0, nod=-3.0 - aim * 0.15,
                     hip_n=6.0, hip_f=-6.0, knee_f=6.0, sh_f=-6.0 + 2 * breath)
        elif action == "wave":
            p.update(base_arm)
            p.update(sh_n=128.0, el_n=36.0 + 22.0 * math.sin(2 * math.pi * t / 13.0), wr_n=8.0 * math.sin(2 * math.pi * t / 13.0),
                     lean=-2.0, nod=-4.0, hip_f=-3.0)
        if self.tool is not None and action in ("point", "wave"):
            p.update(sh_f=base_arm["sh_n"], el_f=base_arm["el_n"], wr_f=base_arm.get("wr_n", 0.0), tool=-1.0)
        elif action == "sit":
            if opts.get("seat", True):
                p.update(hip_n=86.0, knee_n=84.0, ankle_n=-4.0, hip_f=82.0, knee_f=80.0, ankle_f=-2.0,
                         lean=-4.0 + 0.6 * breath, sh_n=34.0, el_n=46.0, sh_f=30.0, el_f=44.0)
            else:
                p.update(hip_n=78.0, knee_n=128.0, ankle_n=8.0, hip_f=74.0, knee_f=124.0, ankle_f=8.0,
                         lean=10.0 + 0.6 * breath, sh_n=48.0, el_n=50.0, sh_f=44.0, el_f=56.0, nod=4.0)
        elif action == "kneel":
            p.update(hip_f=82.0, knee_f=86.0, ankle_f=-2.0, hip_n=-2.0, knee_n=94.0, ankle_n=-38.0,
                     lean=6.0 + 0.6 * breath, sh_n=12.0, el_n=30.0, sh_f=8.0, el_f=24.0, nod=6.0)
        elif action == "jump":
            u = t / 28.0
            if u < 0.22:
                k = core.smoothstep(u / 0.22)
                p.update(hip_n=34 * k, knee_n=62 * k, ankle_n=-20 * k, hip_f=30 * k, knee_f=58 * k, ankle_f=-18 * k,
                         lean=18 * k, sh_n=-40 * k, sh_f=-34 * k, el_n=20.0, el_f=20.0)
            elif u < 0.8:
                k = (u - 0.22) / 0.58
                p.update(hip_n=10 + 30 * k, knee_n=10 + 60 * k, hip_f=-10 + 22 * k, knee_f=14 + 30 * k,
                         ankle_n=-30.0 + 20 * k, ankle_f=-30.0 + 20 * k, lean=-4.0,
                         sh_n=150 - 80 * k, sh_f=140 - 80 * k, el_n=20.0, el_f=26.0, nod=-8.0)
                p["lift"] = 0.24 * 4 * k * (1 - k)
            elif u < 1.0:
                k = 1 - core.smoothstep((u - 0.8) / 0.2)
                p.update(hip_n=30 * k, knee_n=56 * k, ankle_n=-16 * k, hip_f=26 * k, knee_f=52 * k, ankle_f=-14 * k,
                         lean=14 * k, sh_n=20 * k + 3, sh_f=20 * k + 5, el_n=10.0, el_f=12.0)
            else:
                p.update(base_arm)
        elif action == "fall":
            k = core.smoothstep(t / 16.0)
            flail = math.sin(2 * math.pi * t / 9.0) * (1 - k)
            p.update(pitch=-92 * k, lean=-6 * k, sh_n=60 + 70 * k + 25 * flail, el_n=30.0, sh_f=40 + 80 * k - 25 * flail,
                     el_f=40.0, hip_n=30 * k, knee_n=40 * k, hip_f=10 * k, knee_f=20 * k, nod=-10 * k)
        return p


# ------------------------------------------------------------------ animals


ANIMAL_MOOD: dict[str, dict[str, float]] = {
    "neutral": {},
    "happy": dict(tail=-14.0, ears=10.0, nod=-6.0, neck=4.0),
    "sad": dict(tail=30.0, ears=-26.0, nod=14.0, neck=-8.0),
    "angry": dict(tail=-6.0, ears=-18.0, nod=8.0, neck=-6.0, pitch=-3.0),
    "surprised": dict(tail=-18.0, ears=18.0, nod=-8.0, neck=10.0, pitch=4.0),
    "scared": dict(tail=46.0, ears=-30.0, nod=10.0, neck=-10.0, knee_n=14.0, knee_f=14.0, el_n=10.0, el_f=10.0),
}
"""How each expression carries into an animal: ears, tail, and the carriage of the head."""


@dataclass(frozen=True)
class Species:
    """A four-legged animal's measurements in adult heights, and the shapes of its ears, tail, and muzzle."""

    leg: float
    length: float
    girth: float
    neck: tuple[float, float]
    head: float
    snout: tuple[float, float]
    ears: str
    tail: str
    tail_len: float
    limb: float
    color: str
    head_turn: float = 0.0
    cycle: tuple[float, float] = (34.0, 16.0)


QUAD_GAITS: dict[str, dict[str, list[tuple[float, float]]]] = {
    "walk": {
        "hip": [(0, 18), (0.3, 2), (0.55, -18), (0.7, -10), (0.85, 10)],
        "knee": [(0, 0), (0.4, 4), (0.6, 30), (0.8, 44), (0.94, 6)],
        "ankle": [(0, -2), (0.3, 0), (0.45, -5), (0.55, -14), (0.65, -30), (0.72, 11), (0.78, 39), (0.86, 32)],
        "sh": [(0, 20), (0.3, 4), (0.55, -16), (0.7, -8), (0.85, 12)],
        "el": [(0, 0), (0.45, 0), (0.62, 50), (0.8, 44), (0.94, 6)],
        "wr": [(0, -4), (0.25, -3), (0.4, -2), (0.5, -5), (0.6, -28), (0.66, -35), (0.72, 8), (0.78, 39), (0.86, 29)],
    },
    "run": {
        "hip": [(0, 42), (0.25, 10), (0.45, -40), (0.6, -30), (0.8, 20)],
        "knee": [(0, 10), (0.35, 6), (0.55, 50), (0.7, 70), (0.9, 20)],
        "ankle": [(0, 6), (0.45, -20), (0.6, -50), (0.85, 0)],
        "sh": [(0, 46), (0.25, 10), (0.45, -36), (0.6, -20), (0.8, 30)],
        "el": [(0, 0), (0.4, 0), (0.58, 80), (0.72, 70), (0.9, 6)],
        "wr": [(0, 6), (0.45, -10), (0.6, -60), (0.85, 0)],
    },
}
"""The keyed leg angles of a four-legged walk and run, by joint, over the phase of one leg (0 is the paw reaching forward).

The walk's wrist and ankle keys are set against the joints above them,
so that it is the paw's angle to the ground that follows the step: the
paw lands a little heel first, rolls onto its toe as the leg pushes back,
folds under, and comes forward level before the leg straightens. A long
toe left pointing down while the leg unfolds reaches the ground before
the paw lands and carries the body for part of the step while moving
forward; the gait measure can only skip that part, so the step jumps and
the paw that carried the body slides. Each species' walk cycle is timed
so its natural speed is unchanged by how long its stride is.
"""


SPECIES: dict[str, Species] = {
    "dog": Species(0.2, 0.27, 0.13, (0.07, 0.1), 0.06, (0.072, 0.046), "flop", "up", 0.15, 0.028, "ochre", 0.0, (38.0, 16.0)),
    "cat": Species(0.13, 0.2, 0.085, (0.045, 0.065), 0.05, (0.026, 0.032), "point", "curl", 0.21, 0.018, "stone", 0.0, (40.0, 14.0)),
    "fox": Species(0.15, 0.25, 0.1, (0.06, 0.085), 0.052, (0.078, 0.032), "big", "bush", 0.24, 0.02, "terracotta", 0.0, (43.0, 16.0)),
    "horse": Species(0.56, 0.6, 0.3, (0.17, 0.27), 0.088, (0.17, 0.115), "small", "hang", 0.42, 0.048, "umber", -52.0, (50.0, 22.0)),
}
"""The four-legged kinds: a dog, a cat, a fox, and a horse."""


class Quadruped(Figure):
    """A four-legged animal: a body, a neck and a head with a jaw that talks, a tail, and four two-jointed legs.

    The legs reuse the person's pose names (rear legs `hip`, `knee`, `ankle`;
    front legs `sh`, `el`, `wr`), so blending, the ground, and the gait
    measure work unchanged. The walk is a four-beat gait (rear, front, rear,
    front a quarter apart), the run a bound with a flight between strides.
    """

    planted = ("paw_bn", "paw_bf", "paw_fn", "paw_ff")

    def __init__(self, name: str, spec: dict):
        super().__init__(name, spec)
        self.kind = spec.get("kind", "dog")
        self.sp = SPECIES.get(self.kind, SPECIES["dog"])
        k = max(0.5, min(1.8, float(spec.get("size", spec.get("height", 1.0)) or 1.0)))
        self.k = k
        sp = self.sp
        self.main = role(spec.get("color"), sp.color)
        self.cycle = {"walk": sp.cycle[0], "run": sp.cycle[1]}
        self.size = (sp.leg + sp.girth * 0.55 + sp.neck[1] + sp.head) * k
        L, bl = sp.leg * k, sp.length * k
        self.L, self.bl = L, bl
        rear = {"hip": (0.0, 0.0), "knee": (0.05 * L, -0.42 * L), "hock": (-0.06 * L, -0.76 * L), "paw": (-0.03 * L, -1.0 * L)}
        front = {"sh": (bl, 0.0), "el": (bl - 0.01 * L, -0.46 * L), "wr": (bl + 0.01 * L, -0.86 * L), "paw": (bl + 0.02 * L, -1.0 * L)}
        self.rear, self.front = rear, front
        neck0 = (bl + 0.01 * k, sp.girth * 0.3 * k)
        head = (neck0[0] + sp.neck[0] * k, neck0[1] + sp.neck[1] * k)
        self.neck0, self.head_at = neck0, head
        r = sp.head * k
        self.hinge = (head[0] + 0.3 * r, head[1] - 0.35 * r)
        self.bones = [
            Bone("root", None, (0.0, 0.0)),
            Bone("tail", "root", (-0.035 * k, sp.girth * 0.3 * k)),
            Bone("neck", "root", neck0),
            Bone("head", "neck", head),
            Bone("jaw", "head", self.hinge),
            Bone("ears", "head", (head[0] - 0.1 * r, head[1] + 0.6 * r)),
        ]
        for side in "fn":
            self.bones += [
                Bone("thigh_b" + side, "root", rear["hip"]),
                Bone("shin_b" + side, "thigh_b" + side, rear["knee"]),
                Bone("paw_b" + side, "shin_b" + side, rear["hock"]),
                Bone("arm_f" + side, "root", front["sh"]),
                Bone("fore_f" + side, "arm_f" + side, front["el"]),
                Bone("paw_f" + side, "fore_f" + side, front["wr"]),
            ]
        toe = 0.035 * k * (2.2 if self.kind == "horse" else 1.0)
        self.contacts = []
        for side in "fn":
            self.contacts += [("paw_b" + side, (rear["paw"][0] - 0.01 * k, rear["paw"][1])),
                              ("paw_b" + side, (rear["paw"][0] + toe, rear["paw"][1])),
                              ("paw_f" + side, (front["paw"][0] - 0.01 * k, front["paw"][1])),
                              ("paw_f" + side, (front["paw"][0] + toe, front["paw"][1])),
                              ("shin_b" + side, rear["hock"]), ("fore_f" + side, front["wr"])]
        self.contacts += [("root", (bl * 0.5, -sp.girth * 0.5 * k)), ("root", (-0.02 * k, -sp.girth * 0.35 * k)),
                          ("root", (bl, -sp.girth * 0.45 * k)), ("head", (head[0] + r, head[1] - r))]
        self._static = self._static_parts()

    def _static_parts(self) -> dict[str, list[Part]]:
        """The parts cut once: legs, body, tail, neck, head, ears, jaw."""
        sp, k, bl = self.sp, self.k, self.bl
        g = sp.girth * k
        lr = sp.limb * k
        out: dict[str, list[Part]] = {}
        horse = self.kind == "horse"
        for side, shade in (("f", 0.2), ("n", 0.0)):
            near = side == "n"
            r, f = self.rear, self.front
            # The lower leg's round end and the paw both stop on the contact point, so the paw rests on the line.
            r_end, f_end = (r["paw"][0], r["paw"][1] + lr * 0.72), (f["paw"][0], f["paw"][1] + lr * 0.72)
            legs = [
                Part("thigh_b" + side, self._e(capsule(r["hip"], r["knee"], lr * 1.6, lr * 1.05), "th" + side), "main", shade=shade),
                Part("shin_b" + side, self._e(capsule(r["knee"], r["hock"], lr * 1.0, lr * 0.8), "sh" + side), "main", shade=shade,
                     pins=(r["knee"],) if near else ()),
                Part("paw_b" + side, self._e(capsule(r["hock"], r_end, lr * 0.78, lr * 0.72), "pw" + side), "socks", shade=shade,
                     pins=(r["hock"],) if near else ()),
                Part("paw_b" + side, self._e(ellipse(r["paw"][0] + 0.012 * k * (2 if horse else 1), r["paw"][1] + lr * 0.62, lr * (1.15 if not horse else 0.95), lr * 0.62, 14), "pb" + side),
                     "hoof" if horse else "socks", shade=shade),
            ]
            arms = [
                Part("arm_f" + side, self._e(capsule(f["sh"], f["el"], lr * 1.35, lr * 0.95), "ar" + side), "main", shade=shade,
                     pins=(f["sh"],) if near else ()),
                Part("fore_f" + side, self._e(capsule(f["el"], f["wr"], lr * 0.92, lr * 0.78), "fa" + side), "main", shade=shade,
                     pins=(f["el"],) if near else ()),
                Part("paw_f" + side, self._e(capsule(f["wr"], f_end, lr * 0.78, lr * 0.72), "pf" + side), "socks", shade=shade),
                Part("paw_f" + side, self._e(ellipse(f["paw"][0] + 0.012 * k * (2 if horse else 1), f["paw"][1] + lr * 0.62, lr * (1.15 if not horse else 0.95), lr * 0.62, 14), "pp" + side),
                     "hoof" if horse else "socks", shade=shade),
            ]
            out["legs_" + side] = legs + arms
        body = smooth_poly([
            (-0.06 * k - g * 0.1, g * 0.2), (-0.03 * k, g * 0.5), (bl * 0.45, g * 0.42), (bl * 0.95, g * 0.62),
            (bl + g * 0.42, g * 0.2), (bl + g * 0.3, -g * 0.35), (bl * 0.8, -g * 0.48), (bl * 0.4, -g * 0.4),
            (0.1 * k, -g * 0.38), (-0.04 * k, -g * 0.3)], 6)
        out["body"] = [Part("root", self._e(body, "body"), "main", pins=(self.rear["hip"],))]
        out["chest"] = []
        if self.kind in ("fox", "cat", "dog"):
            out["chest"].append(Part("root", self._e(smooth_poly([
                (bl + g * 0.1, g * 0.15), (bl + g * 0.4, g * 0.1), (bl + g * 0.28, -g * 0.36), (bl * 0.78, -g * 0.47),
                (bl * 0.86, -g * 0.1)], 5), "chest"), "belly", shadow=False))
        neck = smooth_poly([
            (self.neck0[0] - g * 0.45, self.neck0[1] - g * 0.05), (self.neck0[0] - g * 0.2, self.neck0[1] + g * 0.4),
            (self.head_at[0] - sp.head * k * 0.6, self.head_at[1] + sp.head * k * 0.4),
            (self.head_at[0] + sp.head * k * 0.5, self.head_at[1] - sp.head * k * 0.2),
            (self.neck0[0] + g * 0.4, self.neck0[1] - g * 0.4)], 6)
        out["neck"] = [Part("neck", self._e(neck, "neck"), "main")]
        if horse:
            hair = smooth_poly([
                (self.neck0[0] - g * 0.3, self.neck0[1] + g * 0.3), (self.neck0[0] - g * 0.24, self.neck0[1] + g * 0.52),
                (self.head_at[0] - sp.head * k * 0.6, self.head_at[1] + sp.head * k * 0.9),
                (self.head_at[0] - sp.head * k * 0.1, self.head_at[1] + sp.head * k * 0.5),
                (self.head_at[0] - sp.head * k * 0.7, self.head_at[1] + sp.head * k * 0.25)], 6)
            out["neck"].append(Part("neck", self._e(hair, "hair", 0.003), "hair", edge="torn"))
        if self.kind == "dog":
            out["neck"].append(Part("neck", self._e(capsule((self.neck0[0] - g * 0.32, self.neck0[1] + g * 0.42), (self.neck0[0] + g * 0.36, self.neck0[1] - g * 0.2), 0.012 * k, 0.012 * k, 5), "collar"),
                                    "collar", shadow=False))
        out["tail"] = [self._tail()]
        head, jaw, ears_back, ears_front = self._head_parts()
        out["head"], out["jaw"], out["ears_back"], out["ears_front"] = head, jaw, ears_back, ears_front
        return out

    def _tail(self) -> Part:
        """The tail: up and curved (dog), a high curl (cat), a long brush (fox), or hanging hair (horse)."""
        k = self.k
        j = self.bones[1].joint
        n = self.sp.tail_len * k
        if self.sp.tail == "up":
            pts = smooth_poly([(j[0] + 0.012 * k, j[1] + 0.02 * k), (j[0] - n * 0.38, j[1] + n * 0.58), (j[0] - n * 0.56, j[1] + n * 0.98),
                               (j[0] - n * 0.42, j[1] + n * 0.6), (j[0] - n * 0.12, j[1] + n * 0.1), (j[0] + 0.012 * k, j[1] - 0.025 * k)], 6)
            return Part("tail", self._e(pts, "tail"), "main")
        if self.sp.tail == "curl":
            pts = smooth_poly([(j[0] + 0.005 * k, j[1] + 0.01 * k), (j[0] - n * 0.35, j[1] + n * 0.2), (j[0] - n * 0.5, j[1] + n * 0.7),
                               (j[0] - n * 0.3, j[1] + n * 1.0), (j[0] - n * 0.24, j[1] + n * 0.92), (j[0] - n * 0.4, j[1] + n * 0.65),
                               (j[0] - n * 0.26, j[1] + n * 0.2), (j[0] + 0.005 * k, j[1] - 0.01 * k)], 6)
            return Part("tail", self._e(pts, "tail"), "main")
        if self.sp.tail == "bush":
            pts = smooth_poly([(j[0] + 0.01 * k, j[1] + 0.02 * k), (j[0] - n * 0.4, j[1] + n * 0.12), (j[0] - n * 0.85, j[1] - n * 0.05),
                               (j[0] - n * 1.05, j[1] - n * 0.2), (j[0] - n * 0.8, j[1] - n * 0.3), (j[0] - n * 0.4, j[1] - n * 0.26),
                               (j[0] + 0.01 * k, j[1] - 0.03 * k)], 6)
            return Part("tail", self._e(pts, "tail", 0.0025), "main", edge="torn")
        pts = smooth_poly([(j[0] + 0.01 * k, j[1] + 0.02 * k), (j[0] - n * 0.2, j[1] + n * 0.02), (j[0] - n * 0.32, j[1] - n * 0.5),
                           (j[0] - n * 0.3, j[1] - n * 1.0), (j[0] - n * 0.12, j[1] - n * 0.9), (j[0] - n * 0.08, j[1] - n * 0.4),
                           (j[0] + 0.02 * k, j[1] - 0.03 * k)], 6)
        return Part("tail", self._e(pts, "tail", 0.004), "hair", edge="torn")

    def _head_parts(self) -> tuple[list[Part], list[Part], list[Part], list[Part]]:
        """The skull and muzzle, the jaw, and the ears behind and before the head."""
        sp, k = self.sp, self.k
        hx, hy = self.head_at
        r = sp.head * k
        sl, sh = sp.snout[0] * k, sp.snout[1] * k
        T = self._turned
        skull = ellipse(hx + 0.05 * r, hy + 0.05 * r, r * 1.05, r * 0.92, 28)
        muzzle = smooth_poly([(hx + 0.3 * r, hy + 0.25 * r), (hx + 0.5 * r + sl, hy + 0.05 * r), (hx + 0.55 * r + sl, hy - sh * 0.6 + 0.04 * r),
                              (hx + 0.4 * r + sl * 0.8, hy - sh * 0.75), (hx + 0.3 * r, hy - 0.6 * r)], 5)
        head = [Part("head", self._e(T(skull), "skull"), "main"), Part("head", self._e(T(muzzle), "muzzle"), "muzzle")]
        nose_r = max(0.008 * k, sh * 0.22)
        head.append(Part("head", T(ellipse(hx + 0.5 * r + sl, hy + 0.02 * r, nose_r * 1.1, nose_r * 0.85, 14)), "nose", edge="clean", shadow=False))
        if self.kind == "fox":
            head.append(Part("head", self._e(T(smooth_poly([(hx + 0.2 * r, hy - 0.1 * r), (hx + 0.5 * r + sl * 0.6, hy - sh * 0.3),
                                                           (hx + 0.3 * r + sl * 0.5, hy - sh * 0.75), (hx - 0.2 * r, hy - 0.7 * r)], 4)), "cheek"), "belly", shadow=False))
        jaw = [Part("jaw", self._e(T(smooth_poly([(hx + 0.28 * r, hy - 0.3 * r), (hx + 0.4 * r + sl * 0.85, hy - sh * 0.62),
                                                   (hx + 0.35 * r + sl * 0.75, hy - sh * 0.95), (hx + 0.2 * r, hy - 0.72 * r)], 4)), "jaw"), "muzzle")]
        ex, ey = hx + 0.38 * r, hy + 0.3 * r
        self.eye_at = (ex, ey)
        ears_back: list[Part] = []
        ears_front: list[Part] = []
        if sp.ears == "flop":
            ear = smooth_poly([(hx - 0.1 * r, hy + 0.85 * r), (hx - 0.6 * r, hy + 0.55 * r), (hx - 0.72 * r, hy - 0.35 * r),
                               (hx - 0.42 * r, hy - 0.55 * r), (hx - 0.18 * r, hy + 0.3 * r)], 5)
            ears_front.append(Part("ears", self._e(T(ear), "ear"), "dark"))
        else:
            size = {"point": 0.85, "big": 1.25, "small": 0.55}[sp.ears]
            for i, dx in enumerate((-0.32 * r, 0.12 * r)):
                ear = smooth_poly([(hx + dx - 0.3 * r, hy + 0.6 * r), (hx + dx - 0.05 * r, hy + (0.7 + 1.0 * size) * r),
                                   (hx + dx + 0.32 * r, hy + 0.66 * r)], 3)
                inner = smooth_poly([(hx + dx - 0.15 * r, hy + 0.7 * r), (hx + dx - 0.03 * r, hy + (0.7 + 0.7 * size) * r),
                                     (hx + dx + 0.18 * r, hy + 0.72 * r)], 3)
                target = ears_back if i == 0 else ears_front
                target.append(Part("ears", self._e(T(ear), "ear%d" % i), "main" if i else "dark", shade=0.0 if i else 0.1))
                if i:
                    target.append(Part("ears", T(inner), "inner", edge="clean", shadow=False))
        return head, jaw, ears_back, ears_front

    def _turned(self, pts: np.ndarray) -> np.ndarray:
        """Head points turned about the head joint by the species' head turn (a horse's long face hangs down)."""
        turn = self.sp.head_turn
        return turned(pts, turn, *self.head_at) if turn else pts

    def _eye(self, pose: dict[str, float]) -> list[Part]:
        """The one eye an animal shows in profile, with the expression's shape."""
        ex, ey = self.eye_at
        r = self.sp.head * self.k
        sc = r / 0.06 * 0.06
        T = self._turned
        opened = pose.get("eye", 1.0)
        if pose.get("smile", 0) > 0.5:
            arc = np.concatenate([ellipse(ex, ey - 0.1 * sc, 0.2 * sc, 0.17 * sc, 9, 20, 160), ellipse(ex, ey - 0.1 * sc, 0.12 * sc, 0.09 * sc, 9, 160, 20)])
            return [Part("head", T(arc), "ink", edge="clean", shadow=False)]
        if pose.get("white", 0) > 0.5:
            return [Part("head", T(ellipse(ex, ey, 0.24 * sc, 0.27 * sc * opened, 18)), "eyewhite", edge="clean", shadow=False),
                    Part("head", T(ellipse(ex + 0.06 * sc, ey, 0.1 * sc, 0.12 * sc, 12)), "ink", edge="clean", shadow=False)]
        if opened < 0.25:
            return [Part("head", T(capsule((ex - 0.15 * sc, ey), (ex + 0.15 * sc, ey), 0.045 * sc, 0.045 * sc, 5)), "ink", edge="clean", shadow=False)]
        ry = 0.2 * sc * min(1.2, opened)
        out = [Part("head", T(ellipse(ex, ey, 0.17 * sc, ry, 16)), "ink", edge="clean", shadow=False),
               Part("head", T(ellipse(ex + 0.05 * sc, ey + ry * 0.4, 0.055 * sc, 0.055 * sc, 8)), "eyewhite", edge="clean", shadow=False)]
        tilt = pose.get("tilt", 0.0)
        if opened < 0.85 or abs(tilt) > 10:
            lid_y = ey + ry * (2 * min(opened, 0.9) - 1.0)
            slope = math.tan(math.radians(-tilt)) * 0.25 * sc
            lid = poly((ex - 0.3 * sc, lid_y - slope), (ex + 0.3 * sc, lid_y + slope), (ex + 0.3 * sc, ey + 0.4 * sc), (ex - 0.3 * sc, ey + 0.4 * sc))
            out.append(Part("head", T(lid), "main", edge="clean", shadow=False))
        return out

    def parts(self, pose: dict[str, float], solved: Solved) -> list[Part]:
        """The animal laid down far side first: far legs, tail, body, neck, head, near legs."""
        st = self._static
        out = st["legs_f"] + st["tail"] + st["ears_back"] + st["body"] + st["chest"] + st["neck"]
        out += st["jaw"] + st["head"] + self._eye(pose) + st["ears_front"] + st["legs_n"]
        return out

    def color(self, material: str) -> tuple[int, int, int]:
        """The paper of each of an animal's materials, from its one color."""
        main = self.main
        light = core.mix(main, ROLES["cream"], 0.55)
        table = {
            "main": main,
            "dark": core.mix(main, ROLES["charcoal"], 0.3),
            "belly": ROLES["white"] if self.kind == "fox" else light,
            "muzzle": ROLES["white"] if self.kind == "fox" else (light if self.kind in ("dog", "cat") else core.mix(main, ROLES["charcoal"], 0.12)),
            "socks": ROLES["charcoal"] if self.kind == "fox" else main,
            "hoof": ROLES["charcoal"],
            "hair": core.mix(main, ROLES["charcoal"], 0.55),
            "nose": ROLES["charcoal"],
            "inner": core.mix(main, ROLES["rose"], 0.6),
            "collar": ROLES["terracotta"] if main != ROLES["terracotta"] else ROLES["sky"],
            "ink": ROLES["charcoal"],
            "eyewhite": ROLES["white"],
            "mouth": core.mix(ROLES["charcoal"], ROLES["terracotta"], 0.35),
        }
        return table.get(material, main)

    def rotations(self, pose: dict[str, float]) -> dict[str, float]:
        """Body pitch, the neck's raise, the head's nod, the jaw, the tail, the ears, and the legs."""
        g = pose.get
        rot = {"root": g("pitch", 0.0), "neck": g("neck", 0.0), "head": -g("nod", 0.0), "jaw": -28.0 * g("jaw", 0.0),
               "tail": -g("tail", 0.0) + g("wag", 0.0), "ears": g("ears", 0.0) * 0.5}
        for side in "fn":
            rot["thigh_b" + side] = g("hip_" + side, 0.0)
            rot["shin_b" + side] = -g("knee_" + side, 0.0)
            rot["paw_b" + side] = g("ankle_" + side, 0.0)
            rot["arm_f" + side] = g("sh_" + side, 0.0)
            rot["fore_f" + side] = -g("el_" + side, 0.0)
            rot["paw_f" + side] = g("wr_" + side, 0.0)
        return rot

    def pose(self, action: str, t: float, phase: float, opts: dict) -> dict[str, float]:
        """An animal's pose for an action: gaits, sitting, lying, a leap, a fall, a raised paw, a wag.

        A walk holds the body level, without the breathing pitch of
        standing still: the gait measure is taken level, and a pitch would
        tip which of two planted paws carries the body away from the one
        the measure follows, sliding the other.
        """
        p = dict(NEUTRAL)
        breath = sway(t, 70.0)
        wag_rate = 22.0 if self.kind == "dog" else 60.0
        p.update(wag=(10.0 if self.kind == "dog" else 6.0) * sway(t, wag_rate), pitch=0.6 * breath)
        if action in ("walk", "run"):
            keys = QUAD_GAITS[action]
            if action == "walk":
                offs = {"hip_n": 0.0, "sh_n": 0.25, "hip_f": 0.5, "sh_f": 0.75}
                p["nod"] = 3.0 * math.sin(4 * math.pi * phase)
                p["pitch"] = 0.0
            else:
                offs = {"hip_n": 0.0, "hip_f": 0.08, "sh_n": 0.5, "sh_f": 0.58}
                p["pitch"] = 7.0 * math.sin(2 * math.pi * (phase - 0.15))
                p["lift"] = 0.05 * max(0.0, math.cos(2 * math.pi * (phase - 0.35))) ** 4
                p["neck"] = -6.0
                p["tail"] = -30.0
            for key, off in offs.items():
                side = key[-1]
                q = (phase - off) % 1.0
                joints = ("hip", "knee", "ankle") if key.startswith("hip") else ("sh", "el", "wr")
                for joint in joints:
                    p[joint + "_" + side] = cyc(keys[joint], q)
        elif action in ("sit",):
            pitch = 30.0
            p.update(pitch=pitch, hip_n=70.0, knee_n=128.0, ankle_n=-44.0, hip_f=66.0, knee_f=124.0, ankle_f=-42.0,
                     sh_n=-pitch, sh_f=-pitch + 4, neck=-10.0, tail=40.0, nod=-6.0 + breath)
        elif action in ("kneel",):
            p.update(hip_n=76.0, knee_n=140.0, ankle_n=-50.0, hip_f=72.0, knee_f=136.0, ankle_f=-46.0,
                     sh_n=84.0, el_n=0.0, wr_n=-90.0, sh_f=80.0, wr_f=-90.0, neck=-14.0 + breath, tail=24.0)
        elif action == "fall":
            k = core.smoothstep(t / 14.0)
            p.update(hip_n=-60 * k, knee_n=10 * k, hip_f=-40 * k, sh_n=70 * k, sh_f=50 * k, neck=-24 * k, nod=10 * k, tail=20 * k, ears=-20 * k)
        elif action == "jump":
            u = t / 26.0
            if u < 0.25:
                c = core.smoothstep(u / 0.25)
                p.update(hip_n=30 * c, knee_n=60 * c, ankle_n=-30 * c, hip_f=28 * c, knee_f=56 * c, sh_n=20 * c, sh_f=18 * c, el_n=30 * c, pitch=-6 * c)
            elif u < 0.85:
                c = (u - 0.25) / 0.6
                p.update(hip_n=-50 + 40 * c, hip_f=-46 + 40 * c, sh_n=60 - 40 * c, sh_f=56 - 40 * c, el_n=20 * c, el_f=20 * c,
                         pitch=10 - 20 * c, tail=-24.0)
                p["lift"] = 0.2 * 4 * c * (1 - c)
        elif action == "point":
            p.update(sh_n=56.0, el_n=96.0, wr_n=-30.0, neck=8.0, nod=-6.0, tail=-28.0, wag=0.0)
        elif action == "wave":
            p.update(sh_n=60.0 + 12 * math.sin(2 * math.pi * t / 12.0), el_n=70.0, wr_n=-20.0, wag=24.0 * math.sin(2 * math.pi * t / 8.0), neck=6.0)
        elif action == "talk":
            p.update(nod=3.0 * math.sin(2 * math.pi * t / 30.0), neck=3.0)
        return p


class Bird(Figure):
    """A bird: a body, a head with a beak that talks, two wings, a fan of tail, and two thin legs.

    It hops where others walk (both feet together, a hop a cycle), flies
    where others run (wings beating, legs tucked, a little above the
    ground), flutters up and back for a jump, and settles for a sit.
    """

    planted = ("foot_n", "foot_f")
    waver = (0.0012, 0.04)

    def __init__(self, name: str, spec: dict):
        super().__init__(name, spec)
        self.kind = "bird"
        k = max(0.5, min(2.5, float(spec.get("size", spec.get("height", 1.0)) or 1.0)))
        self.k = k
        self.main = role(spec.get("color"), "charcoal")
        self.cycle = {"walk": 16.0, "run": 12.0}
        self.size = 0.22 * k
        leg = 0.07 * k
        self.leg = leg
        self.bones = [
            Bone("root", None, (0.0, 0.0)),
            Bone("head", "root", (0.06 * k, 0.05 * k)),
            Bone("jaw", "head", (0.1 * k, 0.07 * k)),
            Bone("tail", "root", (-0.07 * k, 0.0)),
            Bone("wing_f", "root", (0.01 * k, 0.03 * k)),
            Bone("wing_n", "root", (0.0, 0.03 * k)),
            Bone("leg_f", "root", (0.008 * k, -0.03 * k)),
            Bone("foot_f", "leg_f", (0.008 * k, -0.03 * k - leg)),
            Bone("leg_n", "root", (0.0, -0.03 * k)),
            Bone("foot_n", "leg_n", (0.0, -0.03 * k - leg)),
        ]
        self.contacts = [("foot_n", (-0.01 * k, -0.03 * k - leg)), ("foot_n", (0.03 * k, -0.03 * k - leg)),
                         ("foot_f", (-0.002 * k, -0.03 * k - leg)), ("foot_f", (0.038 * k, -0.03 * k - leg)),
                         ("root", (0.0, -0.05 * k)), ("root", (-0.06 * k, -0.02 * k))]
        self._body = Part("root", self._e(smooth_poly([(-0.075 * k, 0.03 * k), (-0.02 * k, 0.055 * k), (0.05 * k, 0.05 * k), (0.075 * k, 0.01 * k),
                                                  (0.05 * k, -0.035 * k), (-0.01 * k, -0.05 * k), (-0.06 * k, -0.02 * k)], 6), "body"), "main")
        self._belly = Part("root", smooth_poly([(0.06 * k, 0.0), (0.045 * k, -0.034 * k), (-0.005 * k, -0.047 * k), (0.01 * k, -0.01 * k)], 4), "belly", edge="clean", shadow=False)
        self._head = Part("head", self._e(ellipse(0.075 * k, 0.07 * k, 0.04 * k, 0.038 * k, 22), "head"), "main")
        self._beak = Part("head", self._e(poly((0.105 * k, 0.082 * k), (0.15 * k, 0.07 * k), (0.105 * k, 0.064 * k)), "beak"), "beak")
        self._jaw = Part("jaw", poly((0.104 * k, 0.07 * k), (0.14 * k, 0.067 * k), (0.104 * k, 0.058 * k)), "beak-dark", edge="clean")
        self._tail = Part("tail", self._e(poly((-0.06 * k, 0.02 * k), (-0.14 * k, 0.05 * k), (-0.15 * k, 0.02 * k), (-0.135 * k, -0.005 * k), (-0.06 * k, -0.015 * k)), "tail"), "dark")
        wing = smooth_poly([(0.03 * k, 0.04 * k), (-0.02 * k, 0.05 * k), (-0.1 * k, 0.025 * k), (-0.12 * k, 0.005 * k), (-0.04 * k, 0.0), (0.02 * k, 0.01 * k)], 5)
        self._wings = {s_: Part("wing_" + s_, self._e(wing, "wing" + s_), "dark", shade=0.15 if s_ == "f" else 0.0, pins=((0.0, 0.03 * k),) if s_ == "n" else ()) for s_ in "fn"}
        self._legs = {}
        for s_, dx in (("f", 0.008 * k), ("n", 0.0)):
            top, ank = (dx, -0.03 * k), (dx, -0.03 * k - leg)
            self._legs[s_] = [
                Part("leg_" + s_, capsule(top, ank, 0.006 * k, 0.0045 * k, 4), "beak", edge="clean", shade=0.2 if s_ == "f" else 0.0),
                Part("foot_" + s_, poly((ank[0] - 0.012 * k, ank[1] + 0.002 * k), (ank[0] + 0.04 * k, ank[1] + 0.002 * k), (ank[0] + 0.04 * k, ank[1] - 0.004 * k), (ank[0] - 0.012 * k, ank[1] - 0.004 * k)),
                     "beak", edge="clean", shade=0.2 if s_ == "f" else 0.0),
            ]

    def gait(self, action: str) -> tuple[np.ndarray, np.ndarray]:
        """A hop or a wingbeat carries the bird evenly: distance grows linearly with the phase."""
        phases = np.linspace(0.0, 1.0, 33)
        stride = (0.09 if action == "walk" else 0.3) * self.k
        return phases, phases * stride

    def _eye(self, pose: dict[str, float]) -> list[Part]:
        """The bird's one eye in profile: a smiling arc, or a white and a pupil as open as the expression's eyes."""
        k = self.k
        ex, ey = 0.085 * k, 0.078 * k
        if pose.get("smile", 0) > 0.5:
            arc = np.concatenate([ellipse(ex, ey - 0.003 * k, 0.009 * k, 0.008 * k, 9, 20, 160), ellipse(ex, ey - 0.003 * k, 0.0055 * k, 0.0045 * k, 9, 160, 20)])
            return [Part("head", arc, "eyewhite", edge="clean", shadow=False)]
        r = 0.0085 * k * (1.3 if pose.get("white", 0) > 0.5 else 1.0)
        ry = r * max(0.15, min(1.2, pose.get("eye", 1.0)))
        return [Part("head", ellipse(ex, ey, r * 1.35, ry * 1.35, 14), "eyewhite", edge="clean", shadow=False),
                Part("head", ellipse(ex + 0.002 * k, ey, r * 0.8, ry * 0.8, 12), "ink", edge="clean", shadow=False)]

    def parts(self, pose: dict[str, float], solved: Solved) -> list[Part]:
        """The bird far side first: far wing and leg, tail, body, head and beak, near leg, near wing."""
        return ([self._wings["f"], *self._legs["f"], self._tail, self._body, self._belly, *self._legs["n"],
                 self._jaw, self._head, self._beak, *self._eye(pose), self._wings["n"]])

    def color(self, material: str) -> tuple[int, int, int]:
        """The paper of a bird's materials, from its one color."""
        main = self.main
        dark_main = sum(main) < 300
        table = {
            "main": main,
            "dark": core.mix(main, ROLES["charcoal"], 0.35) if not dark_main else core.mix(main, ROLES["deep-blue"], 0.35),
            "belly": core.mix(main, ROLES["cream"], 0.5),
            "beak": ROLES["ochre"],
            "beak-dark": core.mix(ROLES["ochre"], ROLES["terracotta"], 0.5),
            "ink": ROLES["charcoal"],
            "eyewhite": ROLES["white"],
        }
        return table.get(material, main)

    def rotations(self, pose: dict[str, float]) -> dict[str, float]:
        """The pitch of the body, the head's nod, the beak, the wings, the tail, and the legs."""
        g = pose.get
        return {"root": g("pitch", 0.0), "head": -g("nod", 0.0), "jaw": -22.0 * g("jaw", 0.0), "tail": -g("tail", 0.0),
                "wing_n": g("wing", 0.0), "wing_f": g("wing", 0.0) * 0.9 + 6.0 * min(1.0, abs(g("wing", 0.0)) / 30.0),
                "leg_n": g("hip_n", 0.0), "leg_f": g("hip_f", 0.0), "foot_n": g("ankle_n", 0.0), "foot_f": g("ankle_f", 0.0)}

    def pose(self, action: str, t: float, phase: float, opts: dict) -> dict[str, float]:
        """A bird's pose: perched, hopping, flying, fluttering, settled, tumbling, calling, flapping."""
        p = dict(NEUTRAL)
        p.update(nod=4.0 * sway(t, 40.0), tail=2.0 * sway(t, 25.0))
        if action == "walk":
            hop = abs(math.sin(math.pi * phase))
            p.update(lift=0.05 * hop, pitch=-6.0 * hop, hip_n=-10.0 * hop, hip_f=-10.0 * hop, wing=8.0 * hop, tail=-8.0 * hop)
        elif action == "run" or (action == "jump" and t < 26):
            beat = math.sin(2 * math.pi * t / 7.0)
            height = 0.22 if action == "run" else 0.2 * 4 * (t / 26.0) * (1 - t / 26.0)
            p.update(lift=height / max(self.k, 1e-6) * self.k + 0.01 * beat, wing=-50.0 + 70.0 * beat, hip_n=-70.0, hip_f=-70.0,
                     ankle_n=-40.0, ankle_f=-40.0, pitch=-8.0, tail=-10.0)
        elif action == "sit":
            p.update(hip_n=60.0, hip_f=60.0, ankle_n=-60.0, ankle_f=-60.0, pitch=4.0)
        elif action in ("kneel", "fall"):
            k = core.smoothstep(t / 12.0) if action == "fall" else 1.0
            p.update(pitch=-80.0 * k if action == "fall" else 10.0, hip_n=60.0 * k, hip_f=50.0 * k, wing=30.0 * k)
        elif action == "wave":
            p.update(wing=-40.0 + 40.0 * math.sin(2 * math.pi * t / 8.0))
        elif action == "point":
            p.update(wing=-70.0, nod=-8.0)
        elif action == "talk":
            p.update(nod=6.0 * math.sin(2 * math.pi * t / 18.0))
        return p


# ------------------------------------------------------------------ figures


def figure(name: str, spec: dict) -> Figure:
    """The figure a cast entry describes; an unknown kind is a person."""
    kind = spec.get("kind", "person")
    if kind in ("dog", "cat", "fox", "horse"):
        return Quadruped(name, spec)
    if kind == "bird":
        return Bird(name, spec)
    return Person(name, spec)


def moves(action: dict) -> bool:
    """Whether an action ends by itself, so another on its cue can follow it: a walk or run to a place, or a jump."""
    return action.get("do") == "jump" or (action.get("do") in ("walk", "run") and action.get("to") is not None)


def face_of(expression: str) -> dict[str, float]:
    """The face numbers of an expression; an unknown one is neutral."""
    return dict(FACES.get(expression, FACES["neutral"]))



# ------------------------------------------------------------------ actors


@dataclass
class Segment:
    """One action on an actor's track: what, from which frame, its options, and the distance walked when it began."""

    do: str
    start: int
    opts: dict
    walked: float
    until: int | None = None
    walked_end: float | None = None


def moods(figure_: Figure, mood: str) -> dict[str, float]:
    """The body a mood adds to any action, for this kind of figure."""
    if isinstance(figure_, Person):
        return BODY_MOOD.get(mood, {})
    if isinstance(figure_, Bird):
        return {k: v for k, v in ANIMAL_MOOD.get(mood, {}).items() if k in ("nod", "tail")}
    return ANIMAL_MOOD.get(mood, {})


def syllables(f: float, words: Sequence[tuple[int, int]]) -> float:
    """How open a speaking mouth is at frame `f`: open and shut on syllables within a word, shut between words."""
    for start, end in words:
        if start <= f <= end:
            k = (f - start) / 4.6
            env = min(1.0, (f - start + 1) / 2.0, (end - f + 1) / 2.0)
            return env * (0.3 + 0.7 * abs(math.sin(math.pi * k)))
        if start > f:
            break
    return 0.0


class Actor:
    """A figure on the stage over time, its whole track simulated once so any frame stands alone.

    `x` is where its feet first stand, in stage pixels, `px` the pixels of
    an adult height. `actions` are dictionaries already on frames:
    `{"frame", "do", "to", "seat", "aim"}`, `{"frame", "expression"}`, or
    `{"frame", "face"}`, in any order. `words` are the `(first, last)`
    frames of every spoken word, which a talking actor's mouth follows.
    `end` is the last frame the track is simulated to.

    A walk or run with `to` heads there at the figure's natural pace, or
    faster when the next action on a later cue comes sooner (up to twice
    the pace), turns to face the way it goes, and stands when it arrives.
    A walk without `to` goes on the way the actor faces. A jump is a
    single hop (to `to`, if given) and then a stand; a fall ends lying
    down until the next action.

    Actions on one cue play in turn where the first ends by itself
    ([`moves`]): the others wait until the actor arrives or lands, so a
    wave on the cue of a walk to a place is a wave on arrival. Otherwise
    the last action on a cue is the one that plays (the check reports
    two gestures sharing a cue).
    """

    BLEND = 7
    SLOW = 13
    TURN = 5

    def __init__(
        self,
        figure_: Figure,
        x: float,
        px: float,
        facing: str = "right",
        actions: Sequence[dict] = (),
        words: Sequence[tuple[int, int]] = (),
        start: int = 0,
        end: int = 300,
    ):
        self.figure = figure_
        self.px = px
        self.words = sorted((int(a), int(b)) for a, b in words)
        self.start = start
        self.end = max(start, end)
        side = 1.0 if facing != "left" else -1.0
        events = sorted(actions, key=lambda a: (a.get("frame", start), not moves(a)))
        self.segments: list[Segment] = [Segment("stand", start, {}, 0.0)]
        self.expressions: list[tuple[int, str]] = [(start - 100, "neutral")]
        self.turns: list[tuple[int, float]] = [(start - 100, side)]
        n = self.end - start + 1
        self.xs = np.zeros(n, np.float64)
        self.walked = np.zeros(n, np.float64)
        pos, walked = float(x), 0.0
        target: float | None = None
        speed = 0.0
        hop: tuple[int, float, float] | None = None
        pending = list(events)
        cue: int | None = None
        waiting: list[dict] = []
        for i in range(n):
            f = start + i
            while pending and pending[0].get("frame", start) <= f:
                ev = pending.pop(0)
                do = ev.get("do")
                if do in ACTIONS and cue is not None and ev.get("frame", start) == cue:
                    waiting.append(ev)
                    continue
                if ev.get("expression"):
                    self.expressions.append((f, str(ev["expression"])))
                if ev.get("face") in ("left", "right"):
                    self._turn(f, 1.0 if ev["face"] == "right" else -1.0)
                if do not in ACTIONS:
                    continue
                opts = {k: ev[k] for k in ("seat", "aim") if k in ev}
                self._begin(Segment(do, f, opts, walked))
                target, hop, waiting = None, None, []
                cue = ev.get("frame", start) if moves(ev) else None
                to = ev.get("to")
                if do in ("walk", "run"):
                    pace = figure_.speed(do) * px
                    if to is not None:
                        target = float(to)
                        if abs(target - pos) > 1:
                            self._turn(f, 1.0 if target > pos else -1.0)
                        later = [e for e in pending if e.get("do") in ACTIONS and e.get("frame", start) > ev.get("frame", start)]
                        if later:
                            room = max(1, later[0].get("frame", f) - f)
                            pace = min(2.0 * pace, max(pace, abs(target - pos) / room))
                    speed = pace
                elif do == "jump":
                    hop = (f, pos, float(to) if to is not None else pos)
                    if to is not None and abs(float(to) - pos) > 1:
                        self._turn(f, 1.0 if float(to) > pos else -1.0)
            seg = self.segments[-1]
            ended = False
            if seg.do in ("walk", "run"):
                way = self.facing_side(f)
                step = speed
                if target is not None:
                    left = abs(target - pos)
                    step = min(step, left)
                    way = 1.0 if target > pos else -1.0
                pos += way * step
                walked += step / px
                if target is not None and abs(target - pos) < 0.5:
                    target, ended = None, True
            elif seg.do == "jump" and hop is not None:
                k = (f - hop[0]) / 28.0
                if 0.22 <= k <= 0.8:
                    pos = hop[1] + (hop[2] - hop[1]) * core.smoothstep((k - 0.22) / 0.58)
                if k >= 1.0:
                    pos, hop, ended = hop[2], None, True
            if ended:
                if waiting:
                    pending[:0] = [{**e, "frame": f + 1} for e in waiting]
                else:
                    self._begin(Segment("stand", f + 1, {}, walked))
                cue, waiting = None, []
            self.xs[i] = pos
            self.walked[i] = walked

    def _begin(self, seg: Segment) -> None:
        """End the action under way where `seg` starts and start `seg`; one that starts on the same frame replaces it."""
        last = self.segments[-1]
        last.until = seg.start
        last.walked_end = seg.walked
        if last.start == seg.start and len(self.segments) > 1:
            self.segments[-1] = seg
            return
        self.segments.append(seg)

    def _turn(self, f: int, side: float) -> None:
        """Turn to face `side` (1 right, -1 left) at frame `f`, unless already facing it."""
        if self.facing_side(f) != side:
            self.turns.append((f, side))

    def facing_side(self, f: float) -> float:
        """Which way the actor faces once any turn at `f` is done: 1 right, -1 left."""
        side = self.turns[0][1]
        for at, s in self.turns:
            if at <= f:
                side = s
        return side

    def facing(self, f: float) -> float:
        """The horizontal scale of the figure: 1 right, -1 left, narrowing through 0 as it turns."""
        side, prev, at = self.turns[0][1], self.turns[0][1], self.turns[0][0]
        for t_at, s in self.turns:
            if t_at <= f:
                prev, side, at = side, s, t_at
        k = (f - at) / self.TURN
        if k >= 1:
            return side
        return prev * math.cos(math.pi * k) if k < 0.5 else side * -math.cos(math.pi * k)

    def x(self, f: float) -> float:
        """Where the actor's feet are on the stage at frame `f`."""
        i = int(min(max(round(f) - self.start, 0), len(self.xs) - 1))
        return float(self.xs[i])

    def _walked(self, f: float) -> float:
        """How far the actor has walked by frame `f`, in adult heights: what its gait's phase is read from."""
        i = int(min(max(round(f) - self.start, 0), len(self.walked) - 1))
        return float(self.walked[i])

    def _segment_pose(self, seg: Segment, f: float) -> dict[str, float]:
        """The pose of one action at frame `f`, its gait's phase held where the action ended."""
        walked = self._walked(f)
        if seg.walked_end is not None:
            walked = min(walked, seg.walked_end)
        phase = self.figure.phase_at(seg.do, walked) if seg.do in ("walk", "run") else 0.0
        return self.figure.pose(seg.do, f - seg.start, phase, seg.opts)

    def segment(self, f: float) -> tuple[Segment, Segment | None]:
        """The action under way at frame `f` and the one before it."""
        prev, cur = None, self.segments[0]
        for seg in self.segments[1:]:
            if seg.start > f:
                break
            prev, cur = cur, seg
        return cur, prev

    def mood(self, f: float) -> tuple[str, str, float]:
        """The expression at frame `f`, the one before it, and how far the change has gone (0..1)."""
        prev, cur, at = "neutral", self.expressions[0][1], self.expressions[0][0]
        for e_at, name in self.expressions:
            if e_at <= f:
                prev, cur, at = cur, name, e_at
        return prev, cur, core.smoothstep((f - at) / 5.0)

    def pose(self, f: float) -> dict[str, float]:
        """The full pose at frame `f`: the action blended in, the mood on the body and face, blinks, and speech."""
        cur, prev = self.segment(f)
        pose = self._segment_pose(cur, f)
        if prev is not None:
            slow = prev.do in ("fall", "sit", "kneel") or cur.do in ("sit", "kneel")
            span = self.SLOW if slow else self.BLEND
            k = (f - cur.start) / span
            if k < 1:
                pose = blend(self._segment_pose(prev, f), pose, core.smoothstep(k))
        before, now, w = self.mood(f)
        damp = 0.5 if cur.do in ("walk", "run", "fall", "jump") else 1.0
        body_a, body_b = moods(self.figure, before), moods(self.figure, now)
        for key in set(body_a) | set(body_b):
            pose[key] = pose.get(key, 0.0) + damp * (body_a.get(key, 0.0) + (body_b.get(key, 0.0) - body_a.get(key, 0.0)) * w)
        face = blend(face_of(before), face_of(now), w)
        for key in ("eye", "smile", "white", "raise_", "tilt", "curve", "open_", "wide"):
            pose[key] = face[key]
        if now == "angry" and w > 0.5 and cur.do not in ("point", "wave"):
            pose["fist"] = 1.0
        period = 96 + self.figure.seed % 53
        if (int(f) + self.figure.seed % 41) % period < 3 and pose["smile"] < 0.5:
            pose["eye"] = 0.1
        if cur.do == "talk":
            pose["mouth"] = syllables(f, self.words)
            pose["jaw"] = pose["mouth"]
        return pose
