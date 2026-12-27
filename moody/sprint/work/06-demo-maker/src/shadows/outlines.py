# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The two outlines V119's thing is cut from: a sitting dog and a tilted bone, both exactly one unit high.

Each is a polygon in `(across, up)` with `up` from 0 to 1. The solid cut from both (`scene.py`) throws each outline
exactly only because they fill the same heights (`fitted`).
"""

from __future__ import annotations

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


def fitted(shape: Polygon) -> Polygon:
    """`shape` scaled evenly to stand from 0 to 1, centered across."""
    left, low, right, high = shape.bounds
    return affinity.scale(affinity.translate(shape, -(left + right) / 2, -low), 1 / (high - low), 1 / (high - low), origin=(0, 0))


def dog() -> Polygon:
    """A sitting dog facing left, its eye a hole."""
    outline = [(-.30, 0), (-.37, 0), (-.375, .05), (-.33, .085), (-.27, .11), (-.25, .26), (-.245, .42), (-.28, .50),
               (-.26, .59), (-.29, .66), (-.42, .665), (-.465, .71), (-.455, .76), (-.42, .775), (-.31, .79),
               (-.25, .88), (-.17, .925), (-.11, .93), (-.055, 1.0), (-.005, .92), (.005, .84), (0, .74), (.025, .65),
               (.13, .53), (.215, .40), (.255, .27), (.29, .15), (.37, .20), (.415, .30), (.42, .39), (.465, .41),
               (.50, .35), (.475, .21), (.40, .09), (.29, .01), (.24, 0), (-.06, 0), (-.085, .04), (-.05, .075),
               (.02, .09), (.035, .15), (-.05, .28), (-.11, .31), (-.135, .16), (-.14, .06), (-.165, 0)]
    return fitted(Polygon(outline).difference(Point(-.21, .815).buffer(.027)))


def bone() -> Polygon:
    """A bone leaning to the right, two knobs at each end."""
    a, b = (-.17, .14), (.17, .86)
    across = (-.0904, .0427)
    knobs = [Point(x + s * across[0], y + s * across[1]).buffer(.112) for x, y in (a, b) for s in (-1, 1)]
    return fitted(unary_union([LineString([a, b]).buffer(.078), *knobs]))
