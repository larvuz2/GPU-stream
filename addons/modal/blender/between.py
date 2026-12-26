# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The frames between two rendered ones, made from what the renderer knows about them.

A rendered frame (`Key`) carries, beside its picture, the depth of every
pixel, the point of the world it shows, and which object that point is on.
A frame between two of them has its own camera and its own places for the
objects (`Pose`), so every pixel of a rendered frame has a known place in it:
the point is moved with its object and projected through that camera. Each of
the two neighbors is thrown onto the new frame this way, nearest surface
first, its color read where the pixel falls, and the two are blended by how
close in time each is; where they disagree about depth, the nearer surface
wins.

The sky depends on direction alone, so where the caller has a picture of it in
every direction (`Sky`), no pixel of it is thrown or drawn out: each pixel of a
new frame that shows no surface takes its color by its own ray. So does a hole
neither neighbor sees that has sky beside it or no surface near. Only a hole
bounded by surfaces is drawn out from the farthest one.

Unlike motion estimated from the pictures themselves (FFmpeg's
`minterpolate`), this is exact for a moving camera and for objects that move
whole, so thin bars neither double nor tear. It cannot follow a surface that
changes shape, which the caller has to find out (`moody_blender.bends`).

A pixel on the far side of a depth edge is a mix of both sides in an
antialiased picture while its point is on one of them. Thrown as it is, it
would leave the outline of the near thing standing where the thing was, so
such pixels are not thrown. An edge is a step in nearness (the inverse of
depth) that the pixels across from it do not continue: a flat surface seen at
a slant steps evenly and has none.

Light that depends on the angle of view (a glare on the ground, a reflection)
differs between the two neighbors. Where only one of them sees a surface, its
light would end in a step against the blend beside it, so the smooth part of
their difference, taken over `COARSE` blocks where both see, is shared out
before the blend (`evening`).

Needs NumPy alone, which Blender carries.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

# The depth past which a pixel shows no surface: the sky or a transparent film
SKY = 1e9
# How far the sky is placed, so that it turns with the camera and does not move with it
SKY_DISTANCE = 1e5
# The step in nearness, as a share of a pixel's own, past which it may be the far side of an edge
EDGE = 0.01
# How many times farther one frame's surface has to be than the other's to count as hidden behind it
HIDDEN = 1.03
# The share of a frame's long side over which its say fades out toward its edges
FEATHER = 0.08
# The blocks across a frame's width the difference in light between two neighbors is taken over, and the difference
# of 255 past which two pixels are taken to show different things rather than one thing in different light
COARSE, APART = 48, 32.0
# How many pixels wide a hole is filled from what is beside it, the rest of a wider one smoothly
FILLS = 6


class Pose(NamedTuple):
    """Where things are at one instant, seen from a rendered frame.

    `camera` is the world-to-clip matrix of the instant's camera. `moves` holds, for each object's number,
    the matrix that takes a point of that object from where the rendered frame shows it to where it is at
    the instant, or `None` where nothing moved. `gone` are the numbers of objects not shown at the instant.
    """

    camera: np.ndarray
    moves: np.ndarray | None = None
    gone: tuple[int, ...] = ()


class Sky:
    """The world in every direction: an equirectangular picture (height by width by 3) whose middle looks along +Y, with +Z up."""

    def __init__(self, picture: np.ndarray) -> None:
        self.picture = picture.astype(np.float32)

    def seen(self, camera: np.ndarray, at: np.ndarray, width: int, height: int) -> np.ndarray:
        """The colors the rays of pixels `at` (flat indices) meet, through the world-to-clip matrix `camera`."""
        row, column = np.divmod(at, width)
        x, y = (column + 0.5) / width * 2 - 1, 1 - (row + 0.5) / height * 2
        back = np.linalg.inv(camera)
        ends = []
        for z in (-1.0, 1.0):
            point = back @ np.stack([x, y, np.full(len(at), z), np.ones(len(at))])
            ends.append(point[:3] / point[3])
        x, y, z = ends[1] - ends[0]
        tall, wide = self.picture.shape[:2]
        across = (0.5 + np.arctan2(x, y) / (2 * np.pi)) * wide - 0.5
        down = np.clip((0.5 - np.arctan2(z, np.hypot(x, y)) / np.pi) * tall - 0.5, 0, tall - 1.001)
        left, top = np.floor(across).astype(np.int64), down.astype(np.int64)
        right, below = (across - left)[:, None].astype(np.float32), (down - top)[:, None].astype(np.float32)
        near, far = left % wide, (left + 1) % wide
        upper = self.picture[top, near] * (1 - right) + self.picture[top, far] * right
        lower = self.picture[top + 1, near] * (1 - right) + self.picture[top + 1, far] * right
        return upper * (1 - below) + lower * below


class Key:
    """A rendered frame, ready to be thrown onto others.

    `rgb` is height by width by 3, `depth` height by width, `points` the world point of each pixel
    (height by width by 3, or flat), and `ids` the number of the object each pixel shows, 0 for none.
    `camera` is the frame's own world-to-clip matrix and `eye` its camera's place, which the sky's
    points are made from.
    """

    def __init__(self, rgb: np.ndarray, depth: np.ndarray, points: np.ndarray, ids: np.ndarray, camera: np.ndarray, eye: np.ndarray) -> None:
        self.height, self.width = depth.shape
        self.rgb = rgb.reshape(-1, 3).astype(np.float32)
        points = np.array(points, np.float32).reshape(-1, 3)
        ids = np.array(ids, np.int32).reshape(-1)
        sky = depth.reshape(-1) > SKY
        if sky.any():
            rows, columns = np.divmod(np.flatnonzero(sky), self.width)
            clip = np.stack([(columns + 0.5) / self.width * 2 - 1, 1 - (rows + 0.5) / self.height * 2, np.zeros(len(rows)), np.ones(len(rows))])
            world = np.linalg.inv(camera) @ clip
            ray = world[:3] / world[3] - np.asarray(eye)[:, None]
            points[sky] = (np.asarray(eye)[:, None] + ray / np.linalg.norm(ray, axis=0) * SKY_DISTANCE).T
            ids[sky] = 0
        near = np.where(sky.reshape(depth.shape), 0.0, 1.0 / np.maximum(depth, 1e-6)).astype(np.float32)
        edge = np.zeros(depth.shape, bool)
        for down, along in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            step = np.roll(near, (down, along), axis=(0, 1)) - near
            across = near - np.roll(near, (-down, -along), axis=(0, 1))
            edge |= (step > EDGE * near + 1e-7) & (step > 2 * across + EDGE * near)
            # The antialiased rim of a surface reaches two pixels into the sky
            edge |= (near == 0) & (np.roll(near, (2 * down, 2 * along), axis=(0, 1)) > 0)
        self.thrown = np.flatnonzero(~edge.reshape(-1))
        self.points = points[self.thrown].T.copy()
        self.ids = ids[self.thrown]

    def project(self, pose: Pose) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Where the thrown pixels land at a pose: column, row, distance ahead of the camera, and which pixels they are."""
        x, y, z = self.points
        if pose.moves is not None:
            moves = pose.moves[self.ids]
            x, y, z = (moves[:, row, 0] * x + moves[:, row, 1] * y + moves[:, row, 2] * z + moves[:, row, 3] for row in range(3))
        camera = pose.camera.astype(np.float32)
        across, up, ahead = (camera[row, 0] * x + camera[row, 1] * y + camera[row, 2] * z + camera[row, 3] for row in (0, 1, 3))
        shown = ahead > 1e-6
        if pose.gone:
            shown &= ~np.isin(self.ids, pose.gone)
        with np.errstate(divide="ignore", invalid="ignore"):
            column = (across / ahead + 1) * (self.width / 2) - 0.5
            row_ = (1 - up / ahead) * (self.height / 2) - 0.5
        shown &= (column > -1) & (column < self.width) & (row_ > -1) & (row_ < self.height)
        return column[shown], row_[shown], ahead[shown], self.thrown[shown]

    def thrown_onto(self, pose: Pose) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The frame as this one sees it at a pose: flat colors, each pixel's distance (infinite where nothing landed), and its say.

        A pixel read near the edge of this frame has less say (`FEATHER`): where one frame's view ends
        and only the other goes on, light that changes with the angle of view would else end in a step.
        """
        column, row, ahead, source = self.project(pose)
        width, size = self.width, self.width * self.height
        # Nearest first, then the point nearer the pixel's middle: one integer, so one pass of minimum decides both
        rank = (np.log2(ahead + 1.0) * 4096).astype(np.int64)
        buffer = np.full(size, np.iinfo(np.int64).max)
        index = np.arange(len(source), dtype=np.int64)
        left, top = np.floor(column).astype(np.int64), np.floor(row).astype(np.int64)
        for right in (0, 1):
            for below in (0, 1):
                at_column, at_row = left + right, top + below
                off = (np.abs(at_column - column) > 0.5) | (np.abs(at_row - row) > 0.5)
                inside = (at_column >= 0) & (at_column < width) & (at_row >= 0) & (at_row < self.height)
                packed = ((rank + off * 8) << 24) | index
                np.minimum.at(buffer, (at_row * width + at_column)[inside], packed[inside])
        target = np.flatnonzero(buffer != np.iinfo(np.int64).max)
        chosen = buffer[target] & 0xFFFFFF
        down, along = np.divmod(target, width)
        # Read the color where the pixel falls in the source: the thrown pixel's place, and how far off it landed
        own = source[chosen]
        from_row, from_column = np.divmod(own, width)
        colors = np.zeros((size, 3), np.float32)
        read_column, read_row = from_column + (along - column[chosen]), from_row + (down - row[chosen])
        colors[target] = self.sample(read_column, read_row)
        inward = np.minimum(np.minimum(read_column, self.width - 1 - read_column), np.minimum(read_row, self.height - 1 - read_row))
        say = np.zeros(size, np.float32)
        say[target] = np.clip((inward + 1) / (FEATHER * max(self.width, self.height)), 0.02, 1.0)
        distance = np.full(size, np.inf, np.float32)
        distance[target] = ahead[chosen]
        return colors, distance, say

    def sample(self, column: np.ndarray, row: np.ndarray) -> np.ndarray:
        """The picture's colors between its pixels."""
        column = np.clip(column, 0, self.width - 1.001).astype(np.float32)
        row = np.clip(row, 0, self.height - 1.001).astype(np.float32)
        left, top = column.astype(np.int64), row.astype(np.int64)
        right, below = (column - left)[:, None], (row - top)[:, None]
        at = top * self.width + left
        upper = self.rgb[at] * (1 - right) + self.rgb[at + 1] * right
        lower = self.rgb[at + self.width] * (1 - right) + self.rgb[at + self.width + 1] * right
        return upper * (1 - below) + lower * below


def skyward(distance: np.ndarray, width: int) -> None:
    """Mark as sky (`SKY_DISTANCE`) the holes of a flat distance map that are not bounded by surfaces.

    A crack a pixel or two wide with surfaces on both sides is left to `filled`. From every sky pixel the
    mark then spreads through the holes that touch it. A hole left with no surface near, such as a part
    neither neighbor's view covers, is sky as well.
    """
    empty = ~np.isfinite(distance)
    surface = distance < SKY_DISTANCE / 2
    between_two = np.zeros(len(distance), bool)
    for step in (1, width):
        for reach in (1, 2):
            between_two |= np.roll(surface, reach * step) & np.roll(surface, -reach * step)
    open_ = empty & ~between_two
    steps = np.array([-1, 1, -width, width])
    front = np.flatnonzero(np.isfinite(distance) & ~surface)
    while len(front):
        around = np.unique(np.clip(front[:, None] + steps, 0, len(distance) - 1))
        front = around[open_[around]]
        open_[front] = False
        distance[front] = SKY_DISTANCE
    near = surface.copy()
    for reach in (1, 2, 4, 8, 16):
        for step in (1, width):
            near |= np.roll(near, reach * step) | np.roll(near, -reach * step)
    distance[empty & ~near] = SKY_DISTANCE


def filled(colors: np.ndarray, distance: np.ndarray, width: int) -> None:
    """Fill holes: a ring of pixels at a time, each from the farthest surface beside it, then smoothly.

    The farthest, because what a moving camera uncovers lies behind what covered it. What `FILLS` rings do
    not reach is wide, such as the sky behind a ground's far edge, which neither frame saw: it takes the
    smooth field of the sky's pixels around it (of every pixel's, where there is no sky), since copying
    single pixels across it draws stripes.
    """
    empty = np.flatnonzero(~np.isfinite(distance))
    steps = np.array([-1, 1, -width, width])
    for _ in range(FILLS):
        if not len(empty):
            return
        around = np.clip(empty[:, None] + steps, 0, len(distance) - 1)
        beside = np.where(np.isfinite(distance[around]), distance[around], -1.0)
        best = beside.argmax(axis=1)
        found = beside[np.arange(len(empty)), best] >= 0
        source = around[np.arange(len(empty)), best][found]
        colors[empty[found]], distance[empty[found]] = colors[source], distance[source]
        empty = empty[~found]
    if len(empty):
        known = np.isfinite(distance)
        sky = known & (distance > SKY_DISTANCE / 2)
        colors[empty] = evening(colors, sky if sky.any() else known, width, len(distance) // width)[empty]


def evening(difference: np.ndarray, both: np.ndarray, width: int, height: int) -> np.ndarray:
    """The smooth part of `difference` (flat, three channels) where `both` holds, carried over the whole frame.

    It is averaged over blocks, blocks with nothing take their neighbors', and the result is read back
    between the blocks' middles, so it has no edge of its own.
    """
    side = max(4, width // COARSE)
    rows, columns = (height + side - 1) // side, (width + side - 1) // side
    block = (np.arange(height) // side)[:, None] * columns + np.arange(width) // side
    block = block.reshape(-1)[both]
    count = np.bincount(block, minlength=rows * columns).astype(np.float32).reshape(rows, columns)
    total = np.stack([np.bincount(block, difference[both, channel], rows * columns) for channel in range(3)], axis=-1)
    total = total.reshape(rows, columns, 3).astype(np.float32)

    def spread(values: np.ndarray) -> np.ndarray:
        padded = np.pad(values, ((1, 1), (1, 1)) + ((0, 0),) * (values.ndim - 2), mode="edge")
        padded = padded[:-2] + 2 * padded[1:-1] + padded[2:]
        return (padded[:, :-2] + 2 * padded[:, 1:-1] + padded[:, 2:]) / 16

    total, count = spread(total), spread(count)
    for _ in range(rows + columns):
        if (count > 0).all():
            break
        total, count = np.where(count[..., None] > 0, total, spread(total)), np.where(count > 0, count, spread(count))
    means = total / np.maximum(count, 1e-6)[..., None]
    at_row = np.clip((np.arange(height) + 0.5) / side - 0.5, 0, rows - 1.001).astype(np.float32)
    at_column = np.clip((np.arange(width) + 0.5) / side - 0.5, 0, columns - 1.001).astype(np.float32)
    top, left = at_row.astype(np.int64), at_column.astype(np.int64)
    bottom, right = np.minimum(top + 1, rows - 1), np.minimum(left + 1, columns - 1)
    down, along = (at_row - top)[:, None, None], (at_column - left)[None, :, None]
    upper = means[top][:, left] * (1 - along) + means[top][:, right] * along
    lower = means[bottom][:, left] * (1 - along) + means[bottom][:, right] * along
    return (upper * (1 - down) + lower * down).reshape(-1, 3)


def between(before: Key, after: Key | None, pose_before: Pose, pose_after: Pose | None, share: float, sky: Sky | None = None, camera: np.ndarray | None = None) -> np.ndarray:
    """The picture `share` of the way from one rendered frame to the next, as 8-bit RGB.

    With no `after` (a cut lies between the two), the one frame alone is thrown to the instant. With `sky`,
    what shows no surface is taken from it through `camera`, the instant's world-to-clip matrix.
    """
    colors, distance, say = before.thrown_onto(pose_before)
    if after is not None:
        other, far, heard = after.thrown_onto(pose_after)
        seen, too = np.isfinite(distance), np.isfinite(far)
        # The sky looks the same from anywhere near, and is left out: a surface's difference would spill onto it
        near, beside = seen & (distance < SKY_DISTANCE / 2), too & (far < SKY_DISTANCE / 2)
        apart = other - colors
        with np.errstate(invalid="ignore"):
            alike = near & beside & (np.abs(far - distance) < distance * (HIDDEN - 1)) & (np.abs(apart).max(axis=1) < APART)
        difference = evening(apart, alike, before.width, before.height)
        colors[near] += share * difference[near]
        other[beside] -= (1 - share) * difference[beside]
        weight = np.where(seen, (1.0 - share) * say, 0.0).astype(np.float32)
        second = np.where(too, share * heard, 0.0).astype(np.float32)
        both = seen & too
        weight[both & (distance > far * HIDDEN)] = 0.0
        second[both & (far > distance * HIDDEN)] = 0.0
        # At either end of the span a frame's weight is 0, and it still counts where the other saw nothing
        weight[seen & ~too] = 1.0
        second[too & ~seen] = 1.0
        total = weight + second
        have = total > 0
        colors[have] = (colors[have] * weight[have, None] + other[have] * second[have, None]) / total[have, None]
        distance = np.where(second > weight, far, distance)
        distance[~have] = np.inf
    if sky is not None:
        skyward(distance, before.width)
    filled(colors, distance, before.width)
    if sky is not None:
        clear = np.flatnonzero(distance > SKY_DISTANCE / 2)
        colors[clear] = sky.seen(pose_before.camera if camera is None else camera, clear, before.width, before.height)
    return (colors + 0.5).clip(0, 255).astype(np.uint8).reshape(before.height, before.width, 3)
