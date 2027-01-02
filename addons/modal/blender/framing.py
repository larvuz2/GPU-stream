# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a camera leaves out of the picture, and how much wider its lens would have to be to hold it.

The **subject** is everything a render shows that is not a wide flat ground
(`Subject`). Each object stands for itself by the vertices farthest along
`DIRECTIONS`, at most one per direction, which is within a hair of its
silhouette from any side and a few thousand points for thousands of objects,
so every frame of a clip is measured in milliseconds.

A point is outside where it falls past an edge of the camera's frame
(`outside`). A camera inside the subject's bounds films it from within, as in
a room, and is not measured. `widening` turns the same measure into the
factor by which the frame must grow about the lens's axis; the camera's own
path, aim, and shift are the file's.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable

import bpy
import numpy as np

# The sides of the frame, in the order a sentence names them, and how each is left
SIDES = {"top": "above the picture", "bottom": "below the picture", "left side": "off to the left", "right side": "off to the right"}
DIRECTIONS = np.array([step for step in itertools.product((-1, 0, 1), repeat=3) if any(step)], np.float32)
# How flat, of its own width, and how wide, of the widest thing's, an object is to be ground
FLAT, WIDE = 0.02, 0.5
# How far past an edge a point must be to count as cut, and the share of the half frame a widened one keeps it within
SLACK, AIR = 1.02, 0.93
# The most a lens is widened by: past this the camera was meant to be close
WIDEST = 4.0


class Subject:
    """The points that stand for the subject, taken before anything is merged.

    `still` answers whether an object stays where it is through the animation: its points are kept in the
    world, so it may be joined into another afterwards. The rest are read where they are at each instant.
    `corners` gives the world corners of anything that is not a mesh.
    """

    def __init__(self, things: list[bpy.types.Object], still, corners) -> None:
        bpy.context.view_layer.update()
        boxes = {thing: np.array(corners(thing), np.float32) for thing in things}
        boxes = {thing: box for thing, box in boxes.items() if len(box)}
        spans = {thing: box.max(axis=0) - box.min(axis=0) for thing, box in boxes.items()}
        widest = max((max(span[:2]) for span in spans.values()), default=0.0)
        chosen = [thing for thing, span in spans.items() if span[2] > FLAT * max(span[:2]) or max(span[:2]) < WIDE * widest] or list(boxes)
        self.names = [thing.name for thing in chosen]
        fixed, self.moving = [], []
        for thing in chosen:
            if thing.type == "MESH":
                evaluated = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
                mesh = evaluated.to_mesh()
                local = np.empty(len(mesh.vertices) * 3, np.float32)
                mesh.vertices.foreach_get("co", local)
                evaluated.to_mesh_clear()
                local = local.reshape(-1, 3)
                if len(local):
                    local = local[np.unique((local @ DIRECTIONS.T).argmax(axis=0))]
            else:
                inverse = np.array(thing.matrix_world.inverted_safe(), np.float32)
                local = boxes[thing] @ inverse[:3, :3].T + inverse[:3, 3]
            if not len(local):
                continue
            if still(thing):
                matrix = np.array(thing.matrix_world, np.float32)
                fixed.append(local @ matrix[:3, :3].T + matrix[:3, 3])
            else:
                self.moving.append((thing, local))
        self.fixed = np.concatenate(fixed) if fixed else np.empty((0, 3), np.float32)

    def points(self) -> np.ndarray:
        """The subject's points in the world, at the frame the scene stands on."""
        moved = [self.fixed]
        for thing, local in self.moving:
            matrix = np.array(thing.matrix_world, np.float32)
            moved.append(local @ matrix[:3, :3].T + matrix[:3, 3])
        return np.concatenate(moved)


def outside(scene: bpy.types.Scene, subject: Subject) -> dict[str, float]:
    """The sides the scene's camera cuts the subject off at, each with the factor the frame must grow by to hold it with air.

    Empty where all of it is in the picture, where the camera is inside the subject's bounds, or where the
    camera is panoramic.
    """
    camera = scene.camera
    if camera is None or camera.data.type not in ("PERSP", "ORTHO"):
        return {}
    points = subject.points()
    if not len(points):
        return {}
    eye = np.array(camera.matrix_world.translation, np.float32)
    if ((eye >= points.min(axis=0)) & (eye <= points.max(axis=0))).all():
        return {}
    inverse = np.array(camera.matrix_world.normalized().inverted(), np.float32)
    seen = points @ inverse[:3, :3].T + inverse[:3, 3]
    frame = np.array(camera.data.view_frame(scene=scene), np.float32)
    if camera.data.type == "PERSP":
        seen = seen[seen[:, 2] < -camera.data.clip_start]
        seen, frame = seen[:, :2] / -seen[:, 2:], frame[:, :2] / -frame[:, 2:]
    else:
        seen, frame = seen[:, :2], frame[:, :2]
    if not len(seen):
        return {}
    low, high = frame.min(axis=0), frame.max(axis=0)
    middle, half = (low + high) / 2, (high - low) / 2
    cut = {}
    for side, axis, sign in (("top", 1, 1), ("bottom", 1, -1), ("left side", 0, -1), ("right side", 0, 1)):
        reach = float((seen[:, axis] * sign).max())
        center, edge = float(middle[axis]) * sign, float(half[axis])
        if reach > center + edge * SLACK and center + edge * AIR > 0:
            cut[side] = reach / (center + edge * AIR)
    return cut


def sentence(cuts: Iterable[dict[str, float]], names: list[str]) -> str:
    """What is cut on most of the frames measured, in one sentence; nothing where no side is."""
    cuts = list(cuts)
    often = {side: sum(side in cut for cut in cuts) for side in SIDES}
    often = {side: count for side, count in often.items() if count * 2 > len(cuts)}
    if not often:
        return ""
    what = names[0] if len(names) == 1 else "the subject"
    sides = [f"the {side}" for side in often]
    listed = sides[0] if len(sides) == 1 else f"{', '.join(sides[:-1])}{',' if len(sides) > 2 else ''} and {sides[-1]}"
    where = SIDES[next(iter(often))] if len(often) == 1 else "outside the picture"
    count = "" if len(cuts) == 1 else f" on {max(often.values())} of {len(cuts)} frames"
    return f"{listed} of {what} {'is' if len(often) == 1 else 'are'} {where}{count}"


def widening(cuts: Iterable[dict[str, float]]) -> float:
    """The factor that holds the subject on every frame measured: 1 where nothing was cut, `WIDEST` at most."""
    return min(WIDEST, max((max(cut.values()) for cut in cuts if cut), default=1.0))


def widen(cameras: Iterable[bpy.types.Object], factor: float) -> str:
    """Grow each camera's frame by `factor`, in memory, and say what became of the lens.

    The sensor grows rather than the focal length shrinking, since a file may key its focal length and
    would take it back at the next frame.
    """
    said = []
    for camera in dict.fromkeys(cameras):
        data = camera.data
        if data.type == "ORTHO":
            data.ortho_scale *= factor
            said.append(f"{camera.name}'s frame widened {factor:.2g} times")
        elif data.type == "PERSP":
            data.sensor_width *= factor
            data.sensor_height *= factor
            said.append(f"{camera.name}'s lens widened from {data.lens:.0f} mm to a {data.lens / factor:.0f} mm view")
    return f"{', '.join(said)}, for this render only" if said else ""
