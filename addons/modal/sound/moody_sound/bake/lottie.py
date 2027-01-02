# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lottie keyframes: put into the layers of an animation there is, or as a small animation of their own.

A lane's place is `LAYER.property`, a layer by its name and one of its
`scale`, `opacity`, `rotation`, `x`, or `y`. Scale is 1 for its own size and
opacity 1 for all of it, and both are written as Lottie's percentages; an `x`
or a `y` is in pixels, added to where the layer is. `--into FILE` gives the
animation the lanes go into. Without one the file is a disc, 400 by 400,
that the lanes move, to see them by.

The keys are straight between, on the animation's own frame rate, and only
those a straight line would miss are written.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.bake import Baked, Written, short, thinned
from moody_sound.cli import Wrong

ABOUT = "Lottie keyframes, in an animation of yours (--into) or on a disc"
ENDING = ".json"
PROPERTIES = {"scale": "s", "opacity": "o", "rotation": "r", "x": "p", "y": "p"}
"""A layer's properties as Lottie's transform has them."""


def disc(baked: Baked) -> dict[str, Any]:
    """An animation of one white disc on nothing."""

    def still(value: Any) -> dict[str, Any]:
        return {"a": 0, "k": value}

    place = {"o": still(100), "r": still(0), "p": still([0, 0]), "a": still([0, 0]), "s": still([100, 100])}
    shapes = [{"ty": "el", "p": still([0, 0]), "s": still([160, 160])}, {"ty": "fl", "c": still([1, 1, 1, 1]), "o": still(100)}, {"ty": "tr", **place}]
    transform = {**place, "p": still([200, 200, 0]), "a": still([0, 0, 0]), "s": still([100, 100, 100])}
    layer = {"ddd": 0, "ind": 1, "ty": 4, "nm": "disc", "ks": transform, "ao": 0, "ip": 0, "op": baked.frames, "st": 0, "bm": 0, "shapes": [{"ty": "gr", "nm": "disc", "it": shapes}]}
    return {"v": "5.7.0", "fr": baked.fps, "ip": 0, "op": baked.frames, "w": 400, "h": 400, "nm": baked.control.title, "ddd": 0, "assets": [], "layers": [layer]}


def keyed(times: list[float], rows: list[list[float]]) -> dict[str, Any]:
    """A property that goes straight from each key to the next."""
    size = len(rows[0])
    straight = {"i": {"x": [1] * size, "y": [1] * size}, "o": {"x": [0] * size, "y": [0] * size}}
    keys = [{"t": at, "s": row, **straight} for at, row in zip(times, rows, strict=True)]
    keys[-1] = {"t": times[-1], "s": rows[-1]}
    return {"a": 1, "k": keys}


def resting(held: dict[str, Any]) -> list[float]:
    """Where a property is at its start."""
    value = held.get("k", 0)
    if isinstance(value, list) and value and isinstance(value[0], dict):
        value = value[0].get("s", [0])
    return [float(part) for part in value] if isinstance(value, list) else [float(value)]


def write(baked: Baked, out: Path) -> Written:
    """Writes the animation."""
    made = json.loads(baked.into.read_text(encoding="utf-8")) if baked.into else disc(baked)
    layers = {str(layer.get("nm")): layer for layer in made.get("layers", [])}
    rate, first = float(made["fr"]), float(made.get("ip", 0))
    moved: dict[str, dict[int, np.ndarray]] = {}
    for name, row in baked.values.items():
        layer_name, _, prop = baked.place(name).rpartition(".")
        layer_name = layer_name or next(iter(layers))
        if layer_name not in layers:
            raise Wrong(f"the animation has no layer {layer_name!r}; it has {', '.join(layers)}")
        if prop not in PROPERTIES:
            raise Wrong(f"a layer has no {prop!r}; it has {', '.join(PROPERTIES)} (--bind {name}='{layer_name}.scale')")
        transform = layers[layer_name].setdefault("ks", {})
        if prop in "xy":
            moved.setdefault(layer_name, {})["xy".index(prop)] = row
            continue
        keys = thinned(row)
        times = [round(first + frame / baked.fps * rate, 4) for frame in keys]
        values = short(row[keys] * (100 if prop in ("scale", "opacity") else 1))
        rest = resting(transform.get("s", {"k": [100, 100, 100]}))
        rows = [[round(part * value / 100, 4) for part in rest] for value in values] if prop == "scale" else [[value] for value in values]
        transform[PROPERTIES[prop]] = keyed(times, rows)
    for layer_name, axes in moved.items():
        held = layers[layer_name]["ks"].get("p", {"k": [0, 0, 0]})
        if held.get("s") is True:
            raise Wrong(f"the layer {layer_name!r} has its x and its y apart; join them in its program first")
        rest = resting(held)
        keys = sorted(set().union(*(thinned(row) for row in axes.values())))
        rows = [[round(part + (float(axes[axis][frame]) if axis in axes else 0), 3) for axis, part in enumerate(rest)] for frame in keys]
        layers[layer_name]["ks"]["p"] = keyed([round(first + frame / baked.fps * rate, 4) for frame in keys], rows)
    made["op"] = max(float(made.get("op", 0)), first + baked.frames / baked.fps * rate)
    out.write_text(json.dumps(made, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return [(out, "lottie.loadAnimation({ animationData, autoplay: false }), then goToAndStop(audio.currentTime * 1000)")]
