# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A gray-shape guide written out in numbers, for a video model that is sent words and not the gray video.

A model handed the rehearsal clip as a reference tends to hand the gray shapes
back. The other way out of the same plan (`guide_plan.py`) is to say what the
camera and the people do: for each shot its time range, lens, camera height,
tilt, distance, and angle to the subject, every camera move with its length,
speed, and easing, and for every person and important object where it sits in
the frame at the start and at the end, how much of the frame it fills, and by
which edge it comes and goes. `shots` gives that as data, `spec` as text.

**The numbers are the renderer's.** The camera basis, the focal length (a
36 mm film back on the frame's long edge), the eased curve between keys, and
the bounding box of each shape repeat `guide_engine` in the Cut Room, so what
is written is what the gray draft shows. Where a thing sits is found by
projecting its box through the camera at that frame; names, ids, and the
plan's `movement` text are never read for it. Left and right are the viewer's,
which for a person facing the camera is the person's own other side.

Occlusion is not computed: a person behind a wall is still said to be there.
It is plain Python, since the control plane has no NumPy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from guide_plan import FPS, validate

Vector = tuple[float, float, float]
# What a written camera says of itself, and what tells a take that carries it (`takes.thin`)
WRITTEN_CAMERA = "Only the camera moves written"
# The film back on the frame's long edge, in millimeters (`guide_engine/cpu.cpp`)
FILM_BACK = 36.0
# What is nearer the camera than this is not drawn (`guide_engine/cpu.cpp`, `nearPlane`)
NEAR_PLANE = 0.012
# The height of a person, by which the depth of anything is called near, middle, or far
STATURE = 1.7
# The people and things one shot's blocking names, people first
MOST_PLACED = 4
# The time between the frames at which a thing is looked for in the frame
WATCH_EVERY = 2
# The least change between two camera keys that counts as a move: meters, degrees, and millimeters
STILL_METERS, STILL_DEGREES, STILL_MILLIMETERS = 0.05, 0.75, 1.0
# A travel toward or away from the subject that turns less than this, and drifts to the side under a third of its length, is said as straight
STRAIGHT_DEGREES = 5.0
# A camera tilted past this many degrees sees the ground as a map: a move along it slides the picture and brings nothing nearer
STEEP_DEGREES = 60.0


@dataclass(frozen=True)
class Pose:
    """The camera at one frame: where it stands, its basis (viewer's right, up, and forward), and its lens."""

    eye: Vector
    right: Vector
    up: Vector
    forward: Vector
    lens: float


@dataclass(frozen=True)
class Seen:
    """A thing as one frame shows it, in fractions of the frame from its left and top edges.

    `box` is its whole projected box, which may reach past the frame; `height`
    is that box's height, and `depth` its distance along the camera's axis.
    """

    box: tuple[float, float, float, float]
    depth: float
    focal: float

    @property
    def across(self) -> float:
        """The middle of the box from the left edge: below 0 or above 1 is outside the frame."""
        return (self.box[0] + self.box[2]) / 2

    @property
    def down(self) -> float:
        """The middle of the box from the top edge."""
        return (self.box[1] + self.box[3]) / 2

    @property
    def height(self) -> float:
        """The box's height over the frame's, past 1 where the thing is taller than the frame."""
        return self.box[3] - self.box[1]

    def inside(self) -> bool:
        """Whether enough of it is in the frame to be seen: half its width or height, or a quarter of the frame."""
        left, top, right, bottom = self.box
        wide = min(right, 1.0) - max(left, 0.0)
        tall = min(bottom, 1.0) - max(top, 0.0)
        return wide >= min((right - left) * 0.5, 0.25) > 0 and tall >= min((bottom - top) * 0.5, 0.25) > 0


@dataclass(frozen=True)
class Move:
    """One stretch of the camera's path: its seconds in the take, its words, and whether it holds still."""

    start: float
    end: float
    words: str
    still: bool


@dataclass(frozen=True)
class Placed:
    """A person or thing in one shot: where it starts and ends in the frame, and what it does between.

    `start` and `end` are the parts of its place (`_where`, then the side the
    camera sees), nothing where it is outside the frame then; `events`
    are its comings and goings with their seconds in the take.
    """

    name: str
    person: bool
    start: tuple[str, ...] | None
    end: tuple[str, ...] | None
    action: str
    events: tuple[str, ...]


@dataclass(frozen=True)
class Shot:
    """One shot as written: its seconds in the take, how the camera stands at its start, its moves, and its blocking."""

    id: str
    start: float
    end: float
    opening: str
    moves: tuple[Move, ...]
    placed: tuple[Placed, ...]
    action: str
    reveal: str


def _add(a: Vector, b: Vector) -> Vector:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a: Vector, b: Vector) -> Vector:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _scale(a: Vector, k: float) -> Vector:
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vector, b: Vector) -> Vector:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a: Vector) -> Vector:
    length = math.sqrt(_dot(a, a))
    return _scale(a, 1 / length) if length > 1e-12 else (0.0, 0.0, 0.0)


def _turn(a: float, b: float) -> float:
    """The degrees from angle `a` to angle `b` the shorter way, from -180 to 180."""
    return math.remainder(b - a, 360.0)


def _slope(before: float, after: float) -> float:
    """The monotone cubic's slope at a key, zero where the path reverses or holds (`guide_engine/scene.cpp`)."""
    return 0.0 if before * after <= 0 else 2 * before * after / (before + after)


def _active(keys: Sequence[Mapping[str, Any]], frame: int) -> int:
    return max(index for index, key in enumerate(keys) if key["frame"] <= frame)


def _sample(keys: Sequence[Mapping[str, Any]], index: int, frame: int, field: str) -> Vector:
    """A vector track at a frame, on the renderer's eased curve (`interpolate` in `guide_engine/scene.cpp`)."""
    left = keys[index]
    a = left[field]
    if index + 1 == len(keys):
        return (a[0], a[1], a[2])
    right = keys[index + 1]
    b = right[field]
    duration = right["frame"] - left["frame"]
    t = (frame - left["frame"]) / duration
    ramp = t * t * (3 - 2 * t)
    out = []
    for axis in range(3):
        speed = (b[axis] - a[axis]) / duration
        arrives, leaves = speed, 0.0
        if index > 0:
            previous = keys[index - 1]
            arrives = _slope((a[axis] - previous[field][axis]) / (left["frame"] - previous["frame"]), speed)
        if index + 2 < len(keys):
            following = keys[index + 2]
            leaves = _slope(speed, (following[field][axis] - b[axis]) / (following["frame"] - right["frame"]))
        out.append(a[axis] + (b[axis] - a[axis]) * ramp + (arrives * (1 - t) - leaves * t) * (duration * t * (1 - t)))
    return (out[0], out[1], out[2])


def camera_at(shot: Mapping[str, Any], frame: int) -> Pose:
    """The camera of a shot at a frame of it, as the renderer poses it."""
    keys = shot["camera"]
    index = _active(keys, frame)
    key = keys[index]
    eye = _sample(keys, index, frame, "eye")
    target = _sample(keys, index, frame, "target")
    forward = _unit(_sub(target, eye))
    if forward == (0.0, 0.0, 0.0):
        forward = _unit(_sub(tuple(key["target"]), tuple(key["eye"])))
    right = _unit(_cross(forward, (0.0, 1.0, 0.0)))
    if right == (0.0, 0.0, 0.0):
        right = (1.0, 0.0, 0.0)
    up = _cross(right, forward)
    lens, roll = key["lens"], key["roll"]
    if index + 1 < len(keys):
        after = keys[index + 1]
        fraction = (frame - key["frame"]) / (after["frame"] - key["frame"])
        lens = key["lens"] + (after["lens"] - key["lens"]) * fraction
        roll = key["roll"] + _turn(key["roll"], after["roll"]) * fraction
    radians = math.radians(roll)
    right, up = (
        _add(_scale(right, math.cos(radians)), _scale(up, math.sin(radians))),
        _sub(_scale(up, math.cos(radians)), _scale(right, math.sin(radians))),
    )
    return Pose(eye, right, up, forward, float(lens))


@dataclass(frozen=True)
class Body:
    """An object at one frame: its base's position, its facing in degrees about each axis, its size, and whether it is shown."""

    position: Vector
    rotation: Vector
    size: Vector
    visible: bool
    pose: str

    def point(self, x: float, y: float, z: float) -> Vector:
        """A point of its unit box in the world: `x` and `z` from -0.5 to 0.5, `y` from its base at 0 to its top at 1."""
        rx, ry, rz = (math.radians(angle) for angle in self.rotation)
        sx, cx, sy, cy, sz, cz = math.sin(rx), math.cos(rx), math.sin(ry), math.cos(ry), math.sin(rz), math.cos(rz)
        across = (cz * cy, sz * cy, -sy)
        upward = (cz * sy * sx - sz * cx, sz * sy * sx + cz * cx, cy * sx)
        ahead = (cz * sy * cx + sz * sx, sz * sy * cx - cz * sx, cy * cx)
        local = (x * self.size[0], y * self.size[1], z * self.size[2])
        return _add(self.position, _add(_scale(across, local[0]), _add(_scale(upward, local[1]), _scale(ahead, local[2]))))

    @property
    def heading(self) -> Vector:
        """The way it faces, level: local +Z is forward."""
        front = _sub(self.point(0, 0, 0.5), self.point(0, 0, 0))
        return _unit((front[0], 0.0, front[2]))

    @property
    def middle(self) -> Vector:
        """The middle of its box."""
        return self.point(0, 0.5, 0)


def body_at(item: Mapping[str, Any], frame: int) -> Body:
    """An object of a shot at a frame of it: its path on the renderer's curve, its turn the shorter way between keys."""
    keys = item["keys"]
    index = _active(keys, frame)
    key = keys[index]
    position = _sample(keys, index, frame, "position")
    rotation = tuple(key["rotation"])
    if index + 1 < len(keys):
        after = keys[index + 1]
        fraction = (frame - key["frame"]) / (after["frame"] - key["frame"])
        rotation = tuple(a + _turn(a, b) * fraction for a, b in zip(rotation, after["rotation"], strict=True))
    size = (item["size"][0], item["size"][1], item["size"][2])
    return Body(position, (rotation[0], rotation[1], rotation[2]), size, bool(key["visible"]), key["pose"])


def frame_shape(aspect_ratio: str) -> tuple[float, float]:
    """A frame's width and height in units of its long edge, which the lens is measured against."""
    width, height = (int(side) for side in aspect_ratio.split(":"))
    long = max(width, height)
    return width / long, height / long


def project(camera: Pose, point: Vector, shape: tuple[float, float]) -> tuple[float, float, float] | None:
    """Where a point of the world falls in the frame, from the left and top edges, and its depth; nothing behind the camera."""
    relative = _sub(point, camera.eye)
    depth = _dot(relative, camera.forward)
    if depth < NEAR_PLANE:
        return None
    focal = camera.lens / FILM_BACK
    across = 0.5 + focal * _dot(relative, camera.right) / depth / shape[0]
    down = 0.5 - focal * _dot(relative, camera.up) / depth / shape[1]
    return across, down, depth


# The edges of a unit box, by the indices of its corners (bits: x, y, z)
_EDGES = [(a, a | bit) for a in range(8) for bit in (1, 2, 4) if not a & bit]


def seen(camera: Pose, body: Body, shape: tuple[float, float]) -> Seen | None:
    """A thing's box as a frame shows it, clipped to what is in front of the camera; nothing where all of it is behind."""
    if not body.visible:
        return None
    corners = [body.point(0.5 if i & 1 else -0.5, 1.0 if i & 2 else 0.0, 0.5 if i & 4 else -0.5) for i in range(8)]
    depths = [_dot(_sub(corner, camera.eye), camera.forward) for corner in corners]
    points = [corner for corner, depth in zip(corners, depths, strict=True) if depth >= NEAR_PLANE]
    for a, b in _EDGES:
        if (depths[a] >= NEAR_PLANE) != (depths[b] >= NEAR_PLANE):
            share = (NEAR_PLANE * 1.0001 - depths[a]) / (depths[b] - depths[a])
            points.append(_add(corners[a], _scale(_sub(corners[b], corners[a]), share)))
    found = [at for point in points if (at := project(camera, point, shape)) is not None]
    if not found:
        return None
    box = (min(f[0] for f in found), min(f[1] for f in found), max(f[0] for f in found), max(f[1] for f in found))
    return Seen(box, max(_dot(_sub(body.middle, camera.eye), camera.forward), NEAR_PLANE), camera.lens / FILM_BACK)


def _third(across: float) -> str:
    """The third of the frame a thing's middle falls in, or the line between two where it sits on it."""
    for line, side in ((1 / 3, "left"), (2 / 3, "right")):
        if abs(across - line) < 0.04:
            return f"on the {side} third line"
    return "left third" if across < 1 / 3 else "center" if across <= 2 / 3 else "right third"


def _depth(view: Seen, shape: tuple[float, float]) -> str:
    """Near, middle, or far, by how tall a person standing there would appear."""
    tall = view.focal * STATURE / view.depth / shape[1]
    return "foreground" if tall >= 1.1 else "middle distance" if tall >= 0.4 else "far background"


def _framing(camera: Pose, body: Body, shape: tuple[float, float]) -> str:
    """A person's shot size, from which parts of their height the frame holds."""
    held = []
    for step in range(41):
        at = project(camera, body.point(0, step / 40, 0), shape)
        if at is not None and 0 <= at[1] <= 1:
            held.append(step / 40)
    view = seen(camera, body, shape)
    if not held or view is None:
        return "partly in frame"
    low, high = min(held), max(held)
    head = high >= 0.95
    if low <= 0.06:
        if not head:
            return "legs and body, head out of frame"
        return "wide shot" if view.height < 0.45 else "full shot"
    if not head:
        return "close on the body, head out of frame"
    if low <= 0.3:
        return "knees-up shot"
    if low <= 0.6:
        return "waist-up shot"
    if low <= 0.75:
        return "chest-up shot"
    return "head-and-shoulders close-up"


def _share(view: Seen) -> int:
    """How much of the frame's height a thing fills, in percent to the nearest 5."""
    return round(20 * (min(view.box[3], 1.0) - max(view.box[1], 0.0))) * 5


def _where(view: Seen, camera: Pose, body: Body, person: bool, shape: tuple[float, float]) -> tuple[str, ...]:
    """A thing's place in one frame: third, depth unless middle, and framing with the share of the frame's height."""
    size = _framing(camera, body, shape) if person else "large" if view.height >= 0.5 else "small" if view.height < 0.15 else "mid-sized"
    cut = [side for side, past in (("left", view.box[0] < -0.01), ("right", view.box[2] > 1.01)) if past]
    size += f", partly past the {cut[0]} edge" if len(cut) == 1 else ""
    depth = _depth(view, shape)
    return (_third(view.across), *([depth] if depth != "middle distance" else []), f"{size}, {_share(view)}% tall")


def _facing(camera: Pose, body: Body) -> str:
    """Which side of a thing the camera sees, in the viewer's terms."""
    heading = body.heading
    if _steep(camera):
        across, ahead = _dot(heading, camera.right), _dot(heading, _top(camera))
        way = ("right" if across > 0 else "left") if abs(across) > abs(ahead) else "top" if ahead > 0 else "bottom"
        return f"seen from {'above' if camera.forward[1] < 0 else 'below'}, facing the {way} of the frame"
    toward = _sub(camera.eye, body.middle)
    toward = _unit((toward[0], 0.0, toward[2]))
    if heading == (0.0, 0.0, 0.0) or toward == (0.0, 0.0, 0.0):
        return "seen from above"
    front = math.degrees(math.acos(max(-1.0, min(1.0, _dot(heading, toward)))))
    side = "right" if _dot(heading, camera.right) > 0 else "left"
    if front <= 25:
        return "facing camera"
    if front <= 65:
        return f"three-quarter, facing frame {side}"
    if front <= 115:
        return f"profile, facing frame {side}"
    if front <= 155:
        return f"three-quarter back, facing frame {side}"
    return "back to camera"


def _times(start: float, end: float) -> str:
    return f"{start:.1f}-{end:.1f} s"


def _steep(camera: Pose) -> bool:
    """Whether the camera looks so far down or up that it sees the ground as a map (`STEEP_DEGREES`)."""
    return abs(_pitch(camera.forward)) > STEEP_DEGREES


def _level(camera: Pose) -> Vector:
    """The level direction the camera looks along.

    A steep camera's own axis barely has one, and a vertical one's has none,
    so there it is read from the way the frame stands.
    """
    if not _steep(camera):
        return _unit((camera.forward[0], 0.0, camera.forward[2]))
    side = -1 if camera.forward[1] > 0 else 1
    return _unit((camera.up[0] * side, 0.0, camera.up[2] * side))


def _top(camera: Pose) -> Vector:
    """The level direction the top of a steep camera's frame points: ahead of one looking down, behind one looking up."""
    return _scale(_level(camera), -1 if camera.forward[1] > 0 else 1)


def _heading(camera: Pose) -> float:
    """The camera's bearing in degrees: it grows as the camera turns to its right."""
    level = _level(camera)
    return math.degrees(math.atan2(level[0], -level[2]))


def _pitch(forward: Vector) -> float:
    """The camera's tilt in degrees, positive looking up."""
    return math.degrees(math.asin(max(-1.0, min(1.0, forward[1]))))


def _easing(shot: Mapping[str, Any], first: int, last: int) -> str:
    """How a move's speed changes, from the camera's own speed near its start and its end against its average."""

    def step(frame: int) -> float:
        a, b = camera_at(shot, frame), camera_at(shot, frame + 1)
        turned = math.radians(abs(_turn(_heading(a), _heading(b))) + abs(_pitch(b.forward) - _pitch(a.forward)))
        return math.dist(a.eye, b.eye) + turned * 3 + abs(b.lens - a.lens) * 0.05

    last_step = min(last, shot["frames"] - 1) - 1
    if last_step - first < 6:
        return "at a steady speed"
    steps = [step(frame) for frame in range(first, last_step + 1)]
    mean = sum(steps) / len(steps)
    edge = max(1, len(steps) // 8)
    slow_in, slow_out = sum(steps[:edge]) / edge < 0.6 * mean, sum(steps[-edge:]) / edge < 0.6 * mean
    if slow_in and slow_out:
        return "easing in and easing out"
    if slow_in:
        return "starting slowly and gaining speed"
    if slow_out:
        return "easing to a gentle stop"
    return "at a steady speed"


def _pace(share: float) -> str:
    """A rate named: the share of the distance to the subject, or of the frame's width, covered a second."""
    return "slow" if share < 0.12 else "steady" if share < 0.3 else "fast"


@dataclass(frozen=True)
class _Change:
    """What the camera does between two frames, each part along the start pose's own axes.

    `ahead` is along the ground: toward what the camera looks at, or, where it
    looks steeply down or up, toward the top of its frame.
    """

    kinds: tuple[str, ...]
    ahead: float
    across: float
    rise: float
    pan: float
    tilt: float
    roll: float
    zoom: float


def _change(shot: Mapping[str, Any], first: int, last: int) -> _Change:
    """The camera's motion from one frame to another, named by the parts past the thresholds of stillness."""
    a, b = camera_at(shot, first), camera_at(shot, min(last, shot["frames"] - 1))
    travel = _sub(b.eye, a.eye)
    steep = _steep(a)
    ahead, across, rise = _dot(travel, _top(a) if steep else _level(a)), _dot(travel, a.right), travel[1]
    pan = _turn(_heading(a), _heading(b))
    tilt = _pitch(b.forward) - _pitch(a.forward)
    keys = shot["camera"]
    index = _active(keys, first)
    roll = _turn(keys[index]["roll"], keys[min(index + 1, len(keys) - 1)]["roll"])
    zoom = b.lens - a.lens
    kinds = []
    if abs(across) >= STILL_METERS and abs(pan) >= 3 and across * pan < 0:
        kinds.append("arc right" if across > 0 else "arc left")
    else:
        if abs(across) >= STILL_METERS:
            kinds.append("track right" if across > 0 else "track left")
        if abs(pan) >= STILL_DEGREES:
            kinds.append("pan right" if pan > 0 else "pan left")
    if abs(ahead) >= STILL_METERS:
        kinds.append(("glide up" if ahead > 0 else "glide down") if steep else "push in" if ahead > 0 else "pull back")
    if abs(rise) >= STILL_METERS:
        kinds.append("rise" if rise > 0 else "lower")
    if abs(tilt) >= STILL_DEGREES:
        kinds.append("tilt up" if tilt > 0 else "tilt down")
    if abs(roll) >= STILL_DEGREES:
        kinds.append("roll")
    if abs(zoom) >= STILL_MILLIMETERS:
        kinds.append("zoom in" if zoom > 0 else "zoom out")
    return _Change(tuple(kinds), ahead, across, rise, pan, tilt, roll, zoom)


def _distance(camera: Pose, body: Body) -> float:
    """How far a thing stands from the camera: along the ground, or straight to it where the camera looks steeply down or up."""
    if _steep(camera):
        return math.dist(camera.eye, body.middle)
    return math.hypot(camera.eye[0] - body.position[0], camera.eye[2] - body.position[2])


def _keeps_framed(
    shot: Mapping[str, Any], first: int, last: int, subject: Mapping[str, Any], shape: tuple[float, float],
) -> bool:
    """Whether the subject holds its height in the frame over a stretch, so a small tilt only keeps it there."""
    views = [seen(camera_at(shot, frame), body_at(subject, frame), shape) for frame in (first, last)]
    return all(views) and abs(views[1].down - views[0].down) < 0.15


def _grown(name: str, before: Seen | None, after: Seen) -> str:
    """What a travel does to the picture: how much of the frame its subject fills before and after, and which way the setting goes; nothing where they fill as much of it."""
    if before is None or not before.inside() or _share(before) == _share(after):
        return ""
    larger = _share(after) > _share(before)
    way = "spreads toward" if larger else "draws in from"
    return (f": {name} {'grows' if larger else 'shrinks'} from {_share(before)}% to {_share(after)}% of the frame's height "
            f"and the setting behind {way} the edges of the frame")


def _move_words(
    shot: Mapping[str, Any], first: int, last: int, subject: Mapping[str, Any] | None, name: str, shape: tuple[float, float],
) -> str:
    """A camera move in words and numbers: each part with its amount and pace, how it eases, and how it ends.

    A tilt of a few degrees that only holds the subject in place while the
    camera travels is left unsaid, since a model told to tilt tilts the
    wrong way or too far, and so is a slight drift or turn to the side, which
    beside the travel would read as a second move against it. A travel toward or away from a person ends on the
    shot size the draft ends on, which models otherwise overshoot. One that
    lasts the whole shot says so in place of its pace and its easing, and
    every one says what it does to the picture (`_grown`): told of a slow move
    and a gentle stop, a model often leaves the camera standing.
    """
    change = _change(shot, first, last)
    last = min(last, shot["frames"] - 1)
    if not change.kinds:
        return "completely still, locked off on a tripod"
    seconds = (last - first) / FPS
    a, b = camera_at(shot, first), camera_at(shot, last)
    near, far = (
        (_distance(a, body_at(subject, first)), _distance(b, body_at(subject, last)))
        if subject
        else (0.0, 0.0)
    )
    aim = max(near, 2.0)
    parts = []
    travels = bool({"push in", "pull back"} & set(change.kinds))
    held = travels and subject is not None and abs(change.tilt) < 8 and _keeps_framed(shot, first, last, subject, shape)
    whole = travels and first == 0 and last == shot["frames"] - 1
    straight = travels and abs(change.pan) < STRAIGHT_DEGREES and abs(change.across) < abs(change.ahead) / 3
    for kind in change.kinds:
        if straight and kind.startswith(("pan", "track", "arc")):
            continue
        if kind in ("push in", "pull back"):
            verb = "dolly push-in" if kind == "push in" else "dolly pull-back"
            way = "forward" if kind == "push in" else "backward"
            toward = f" ({near:.1f} to {far:.1f} m)" if subject else ""
            if whole:
                parts.append(f"the camera dollies {way} through the whole shot, from its first frame to its last, {abs(change.ahead):.1f} m{toward}")
                continue
            parts.append(f"{_pace(abs(change.ahead) / aim / seconds)} {verb}, {abs(change.ahead):.1f} m {way}{toward}")
        elif kind in ("glide up", "glide down"):
            edge = "top" if kind == "glide up" else "bottom"
            parts.append(f"{_pace(abs(change.ahead) / aim / seconds)} glide over the ground toward the {edge} of the frame, {abs(change.ahead):.1f} m")
        elif kind in ("pan right", "pan left"):
            side = kind.split()[1]
            parts.append(
                f"{_pace(abs(change.pan) / 60 / seconds)} pan {side} {abs(change.pan):.0f}° from a fixed spot "
                f"(the picture slides {'left' if side == 'right' else 'right'})"
            )
        elif kind in ("track right", "track left"):
            side = kind.split()[1]
            parts.append(f"{_pace(abs(change.across) / aim / seconds)} sideways tracking move to the {side}, {abs(change.across):.1f} m")
        elif kind in ("arc right", "arc left"):
            side = kind.split()[1]
            parts.append(f"{_pace(abs(change.pan) / 90 / seconds)} {abs(change.pan):.0f}° arc toward frame {side}")
        elif kind in ("rise", "lower"):
            parts.append(f"the camera {'rises' if kind == 'rise' else 'lowers'} {abs(change.rise):.1f} m, to {b.eye[1]:.1f} m high")
        elif kind in ("tilt up", "tilt down"):
            if held:
                continue
            parts.append(f"the camera tilts {kind.split()[1]} {abs(change.tilt):.0f}°")
        elif kind == "roll":
            parts.append(f"rolls {abs(change.roll):.0f}° {'clockwise' if change.roll < 0 else 'counterclockwise'}")
        else:
            parts.append(f"zooms {kind.split()[1]} from {a.lens:.0f} to {b.lens:.0f} mm")
    words = " while ".join(parts) + ("" if whole else f", {_easing(shot, first, last)}")
    if subject is None:
        return words
    body = body_at(subject, last)
    view = seen(b, body, shape)
    if view is None or not view.inside():
        return words
    if travels:
        words += _grown(name, seen(a, body_at(subject, first), shape), view)
    if travels and subject["shape"] == "person":
        words += f"; ends on a {_framing(b, body, shape)}, {'no closer' if change.ahead > 0 else 'no wider'}"
    elif {"pan right", "pan left"} & set(change.kinds):
        where = _third(view.across).removeprefix("on the ")
        words += f"; ends with {name} {'at the center' if where == 'center' else 'on the ' + where}"
    return words


def _moves(
    shot: Mapping[str, Any], offset: int, subject: Mapping[str, Any] | None, name: str, shape: tuple[float, float],
) -> tuple[Move, ...]:
    """The camera's path as stretches, one for each run of keys that do the same kind of thing."""
    end = shot["frames"]
    edges = sorted({key["frame"] for key in shot["camera"]} | {end})
    spans: list[tuple[int, int, tuple[str, ...]]] = []
    for first, last in zip(edges, edges[1:]):
        kinds = _change(shot, first, last).kinds
        # The frames after the last key, or between two keys a moment apart, are no stretch of their own
        if spans and (spans[-1][2] == kinds or (not kinds and last - first < 6)):
            spans[-1] = (spans[-1][0], last, spans[-1][2])
        else:
            spans.append((first, last, kinds))
    return tuple(
        Move((offset + first) / FPS, (offset + last) / FPS, _move_words(shot, first, last, subject, name, shape), not kinds)
        for first, last, kinds in spans
    )


def _subject(shot: Mapping[str, Any], shape: tuple[float, float]) -> Mapping[str, Any] | None:
    """What the shot looks at: the thing most in the middle of the frame and largest over its start, middle, and end, people first."""
    best: tuple[bool, float] = (False, 0.0)
    chosen = None
    for item in shot["objects"]:
        score = 0.0
        for frame in (0, shot["frames"] // 2, shot["frames"] - 1):
            view = seen(camera_at(shot, frame), body_at(item, frame), shape)
            if view is not None and view.inside():
                score += min(view.height, 1.0) * max(0.05, 1 - abs(view.across - 0.5) * 2)
        rank = (item["shape"] == "person" and score > 0, score)
        if score > 0 and rank > best:
            best, chosen = rank, item
    return chosen


def _ground(item: Mapping[str, Any]) -> bool:
    """Whether an object is a floor, road, or slab, which is setting and not a thing to place."""
    wide = max(item["size"][0], item["size"][2])
    return item["shape"] == "box" and wide >= 6 and item["size"][1] < wide / 5


def _edge(view: Seen) -> str:
    """The edge of the frame a thing outside it is past, by the middle of its box."""
    beyond = {"left": -view.across, "right": view.across - 1, "top": -view.down, "bottom": view.down - 1}
    return max(beyond, key=lambda side: beyond[side])


def _events(shot: Mapping[str, Any], item: Mapping[str, Any], offset: int, shape: tuple[float, float]) -> list[str]:
    """When a thing comes into the frame and leaves it, and by which edge."""
    found: list[str] = []
    last_view: Seen | None = None
    before: bool | None = None
    for frame in [*range(0, shot["frames"], WATCH_EVERY), shot["frames"] - 1]:
        view = seen(camera_at(shot, frame), body_at(item, frame), shape)
        inside = view is not None and view.inside()
        if before is not None and inside != before:
            at = f"{(offset + frame) / FPS:.1f} s"
            if inside:
                if last_view is None:
                    found.append(f"appears at {at}")
                else:
                    found.append(f"enters from the {_edge(last_view)} edge of the frame at {at}")
            else:
                found.append(f"leaves by the {_edge(view)} edge at {at}" if view is not None else f"is gone at {at}")
        before = inside
        last_view = view
    return found


def _travel(shot: Mapping[str, Any], item: Mapping[str, Any], shape: tuple[float, float]) -> str:
    """What a thing does in the world over the shot: standing, or moving toward or away from the camera, or across it."""
    start, end = body_at(item, 0), body_at(item, shot["frames"] - 1)
    travel = _sub(end.position, start.position)
    path = sum(
        math.dist(body_at(item, a).position, body_at(item, min(a + 6, shot["frames"] - 1)).position)
        for a in range(0, shot["frames"] - 1, 6)
    )
    person = item["shape"] == "person"
    poses = [key["pose"] for key in item["keys"]]
    if path < 0.25:
        pose = {"stand": "stands still", "idle": "stands at rest", "sit": "sits", "crouch": "crouches", "reach": "reaches out",
                "point": "points", "turn": "turns", "walk": "walks in place", "run": "runs in place"}
        if not person:
            return "does not move"
        return ", then ".join(dict.fromkeys(pose[name] for name in poses))
    camera = camera_at(shot, 0)
    steep = _steep(camera)
    across, ahead = _dot(travel, camera.right), _dot(travel, _top(camera) if steep else _level(camera))
    gait = "runs" if "run" in poses else "walks" if person else "moves"
    ways = []
    if abs(across) >= 0.2:
        ways.append(f"toward frame {'right' if across > 0 else 'left'}")
    if abs(ahead) >= 0.2:
        ways.append(f"toward the {'top' if ahead > 0 else 'bottom'} of the frame" if steep else "away from the camera" if ahead > 0 else "toward the camera")
    return f"{gait} {' and '.join(ways) or 'and comes back'}, {path:.1f} m"


def _place(
    shot: Mapping[str, Any], item: Mapping[str, Any], offset: int, shape: tuple[float, float], name: str,
) -> Placed | None:
    """One thing's place over a shot, or nothing where no frame of the shot shows it."""
    person = item["shape"] == "person"
    ends = []
    for frame in (0, shot["frames"] - 1):
        camera, body = camera_at(shot, frame), body_at(item, frame)
        view = seen(camera, body, shape)
        said = None
        if view is not None and view.inside():
            faced = (_facing(camera, body),) if person or item["shape"] in ("car", "plane") else ()
            said = (*_where(view, camera, body, person, shape), *faced)
        ends.append(said)
    events = _events(shot, item, offset, shape)
    if ends == [None, None] and not events:
        return None
    return Placed(name, person, ends[0], ends[1], _travel(shot, item, shape), tuple(events))


def _opening(shot: Mapping[str, Any], subject: Mapping[str, Any] | None, name: str, shape: tuple[float, float]) -> str:
    """How the camera stands as a shot begins: lens, height, tilt, and its distance and side to the subject."""
    camera = camera_at(shot, 0)
    height, pitch = camera.eye[1], _pitch(camera.forward)
    level = "near the ground" if height < 0.7 else "waist height" if height < 1.25 else "eye level" if height < 2.0 else "high above head height"
    way = "up" if pitch > 0 else "down"
    tilt = "level" if abs(pitch) < 2 else f"looking straight {way}" if abs(pitch) > 85 else f"tilted {way} {abs(pitch):.0f}°"
    text = f"{camera.lens:.0f} mm, camera {height:.1f} m high ({level}), {tilt}"
    if camera.lens <= 24:
        text += ", wide angle"
    elif camera.lens >= 75:
        text += ", long telephoto compression"
    if subject is not None:
        body = body_at(subject, 0)
        view = seen(camera, body, shape)
        framed = subject["shape"] == "person" and view is not None and view.inside()
        size = f"{_framing(camera, body, shape).split(',')[0].upper()} of " if framed else ""
        text = f"{size}{name} from {_distance(camera, body):.1f} m; {text}"
    return text


def names_of(plan: Mapping[str, Any], names: Mapping[str, str] | None = None) -> dict[str, str]:
    """What each object is called in the text: the caller's name for its id, else its id in words."""
    called = {item["id"]: "the " + item["id"].replace("_", " ").replace("-", " ") for shot in plan["shots"] for item in shot["objects"]}
    return {**called, **(names or {})}


def shots(plan: Any, names: Mapping[str, str] | None = None, *, first_frame: int = 0) -> tuple[Shot, ...]:
    """The plan's shots as written, their seconds counted from `first_frame` of the cut before them.

    Raises:
        ValueError: The plan is not a valid guide plan (`guide_plan.validate`).
    """
    plan = validate(plan)
    shape = frame_shape(plan["aspect_ratio"])
    called = names_of(plan, names)
    written = []
    offset = first_frame
    for shot in plan["shots"]:
        subject = _subject(shot, shape)
        ranked = sorted(
            (item for item in shot["objects"] if not _ground(item)),
            key=lambda item: (item["shape"] != "person", item is not subject, -_presence(shot, item, shape)),
        )
        placed = [found for item in ranked if (found := _place(shot, item, offset, shape, called[item["id"]])) is not None]
        name = called[subject["id"]] if subject else ""
        written.append(Shot(
            shot["id"], offset / FPS, (offset + shot["frames"]) / FPS, _opening(shot, subject, name, shape),
            _moves(shot, offset, subject, name, shape), tuple(placed[:MOST_PLACED]), shot["action"], shot["reveal"],
        ))
        offset += shot["frames"]
    return tuple(written)


def _presence(shot: Mapping[str, Any], item: Mapping[str, Any], shape: tuple[float, float]) -> float:
    """How much of the frame's height a thing has over a shot's start, middle, and end."""
    total = 0.0
    for frame in (0, shot["frames"] // 2, shot["frames"] - 1):
        view = seen(camera_at(shot, frame), body_at(item, frame), shape)
        if view is not None and view.inside():
            total += min(view.height, 1.0)
    return total


def _blocking(item: Placed) -> str:
    """One person or thing's line: where it starts, what it does, when it comes and goes, and what has changed at the end."""
    name = f"- {item.name[:1].upper()}{item.name[1:]}"
    start = ", ".join(item.start) if item.start else "out of frame"
    if item.start and item.start == item.end and not item.events and item.action in ("stands still", "does not move"):
        return f"{name}: {start}; holds there."
    parts = [start, item.action, *item.events]
    if item.end is None:
        parts.append("out of frame at the end")
    elif item.end == item.start:
        parts.append("same place in frame at the end")
    else:
        parts.append(f"ends {', '.join(part for part in item.end if not item.start or part not in item.start)}")
    return f"{name}: {'; '.join(parts)}."


def said(written: Sequence[Shot], *, actions: bool = False) -> str:
    """Written shots as the text a video model reads: one block a shot, cuts marked, left and right the viewer's.

    `actions` adds each shot's action and reveal from the plan, which a
    prompt needs and the camera and blocking alone leave out.
    """
    count = len(written)
    cuts = "one continuous shot, no cuts" if count == 1 else f"{count} shots, hard cuts at exactly these times"
    lines = [f"CAMERA AND BLOCKING: {cuts}. Left and right are the viewer's. {WRITTEN_CAMERA}; percentages are of the frame's height."]
    for number, shot in enumerate(written, 1):
        lines.append("")
        lines.append(f"SHOT {number} | {_times(shot.start, shot.end)} | {shot.opening}.")
        if actions:
            lines.append(f"Action: {shot.action}" + (f" Reveal: {shot.reveal}" if shot.reveal != shot.action else ""))
        if len(shot.moves) == 1:
            move = shot.moves[0]
            lines.append(f"Camera: {move.words}.")
        else:
            lines.append("Camera: " + "; then ".join(f"{_times(m.start, m.end)} {m.words}" for m in shot.moves) + ".")
        lines.extend(_blocking(item) for item in shot.placed)
    return "\n".join(lines)


def spec(plan: Any, names: Mapping[str, str] | None = None, *, first_frame: int = 0, actions: bool = False) -> str:
    """The plan as a written specification: `said` of `shots`.

    Raises:
        ValueError: The plan is not a valid guide plan.
    """
    return said(shots(plan, names, first_frame=first_frame), actions=actions)
