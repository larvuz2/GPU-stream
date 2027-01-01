# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The reactive picture: what each value a sound drives does to a frame, in linear light, a frame at a time on every core.

A frame depends on its own number, its values, and, for an echo, the few
source frames before it, never on a frame that was drawn. So frames are drawn
in any order on all the cores and come out the same.

`EFFECTS` are the values that can be driven, each with what it is where
nothing drives it. Lengths are shares of the picture's width (`y` of its
height), so a look is the same at any size. They act in one order: placed
(`scale`, `x`, `y`, `shake`, `rotate`), `pixelate`, `blur`, `split`, `echo`,
`glow`, then light (`exposure`, `dim`), color (`saturation`, `hue`,
`contrast`), `invert`, and `flash`. Light is added, averaged, and scaled as
light; `contrast` and `invert` act on the codes, as an eye expects.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from itertools import islice
from typing import Any

import numpy as np

from moody_sound.media import to_code, to_light

EFFECTS = {
    "scale": 1.0,
    "x": 0.0,
    "y": 0.0,
    "shake": 0.0,
    "rotate": 0.0,
    "pixelate": 0.0,
    "blur": 0.0,
    "split": 0.0,
    "echo": 0.0,
    "glow": 0.0,
    "exposure": 0.0,
    "dim": 1.0,
    "saturation": 1.0,
    "hue": 0.0,
    "contrast": 1.0,
    "invert": 0.0,
    "flash": 0.0,
}
"""Every value that can be driven, with its rest."""
UNITS: dict[str, tuple[str, float, float]] = {
    "scale": ("times the size", 0.05, 20),
    "x": ("share of the picture's width, right above 0", -2, 2),
    "y": ("share of the picture's height, down above 0", -2, 2),
    "shake": ("share of the picture's size, the furthest it jolts", 0, 0.5),
    "rotate": ("degrees", -np.inf, np.inf),
    "pixelate": ("share of the picture's width, a block's side", 0, 1),
    "blur": ("share of the picture's width, the blur's radius", 0, 0.5),
    "split": ("share of the picture's width red and blue part by", -0.5, 0.5),
    "echo": ("how much of each earlier picture stays, 0 to 1", 0, 1),
    "glow": ("how much halo is added, 1 being strong", 0, 20),
    "exposure": ("stops", -12, 12),
    "dim": ("times the light", 0, 20),
    "saturation": ("times the color, 0 being gray", 0, 20),
    "hue": ("degrees", -np.inf, np.inf),
    "contrast": ("times the contrast", 0, 20),
    "invert": ("0 to 1, 1 being the negative", 0, 1),
    "flash": ("0 to 1, 1 being white", 0, 1),
}
"""What each value counts in, and the least and the most that mean anything; past them a mapping was written in another unit."""
ALIASES = {"zoom": "scale", "opacity": "dim", "brightness": "dim", "shake-x": "x", "shake-y": "y", "rotation": "rotate", "bloom": "glow"}
"""Other names for some of them."""
FLASHES = {"exposure", "dim", "flash", "invert"}
"""Those that light or darken the whole picture, and are held to three flashes a second."""
ECHOES = 5
"""How many earlier pictures an echo has."""
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

LOOKS: dict[str, dict[str, Any]] = {
    "punch": {"about": "the picture jumps closer on each kick and settles", "lanes": {"scale": {"from": "kick", "release": 0.18, "to": [1, 1.12]}}},
    "glow": {
        "about": "the lights in the picture bloom with the bass",
        "lanes": {"glow": {"from": "bass", "low": 0.45, "high": 0.85, "attack": 0.02, "release": 0.25, "curve": "ease-in", "to": [0, 1.4]}},
    },
    "shake": {
        "about": "a hand-held jolt on each hit, the harder the further",
        "lanes": {"shake": {"from": "onset", "low": 0.3, "high": 1, "release": 0.12, "to": [0, 0.012]}, "scale": {"from": "time", "to": [1.03, 1.03]}},
    },
    "dim": {"about": "the picture is as bright as the sound is loud", "lanes": {"dim": {"from": "level", "low": 0.35, "high": 0.85, "to": [0.25, 1.1]}}},
    "color": {
        "about": "color drains when the top of the sound goes and floods back with it",
        "lanes": {"saturation": {"from": "level", "low": 0.35, "high": 0.85, "attack": 0.05, "release": 0.4, "to": [0.25, 1.5]}, "hue": {"from": "lfo", "every": 32, "to": [-8, 8]}},
    },
    "echo": {
        "about": "movement leaves a trail on the snares",
        "lanes": {"echo": {"from": "snare", "release": 0.35, "to": [0, 0.8]}, "split": {"from": "snare", "release": 0.15, "to": [0, 0.004]}},
    },
    "flash": {"about": "a white flash on each strong hit, three a second at most", "lanes": {"flash": {"from": "onset", "low": 0.5, "high": 1, "release": 0.07, "to": [0, 0.85]}}},
    "cut": {"about": "a cut on every bar, each shot pushed in a little", "cut": "bar", "lanes": {"scale": {"from": "bar", "to": [1, 1.06]}}},
    "club": {
        "about": "punch, bloom, and color split together, for dance music",
        "lanes": {
            "scale": {"from": "kick", "release": 0.16, "to": [1, 1.08]},
            "glow": {"from": "bass", "low": 0.5, "high": 0.9, "release": 0.2, "to": [0, 0.9]},
            "split": {"from": "snare", "release": 0.1, "to": [0, 0.006]},
            "saturation": {"from": "level", "low": 0.4, "high": 0.9, "release": 0.3, "to": [0.8, 1.35]},
        },
    },
    "breath": {
        "about": "slow: the picture swells and brightens with the level, for ambient music",
        "lanes": {
            "scale": {"from": "level", "low": 0.3, "high": 0.9, "attack": 0.6, "release": 1.2, "curve": "smooth", "to": [1, 1.08]},
            "dim": {"from": "level", "low": 0.3, "high": 0.9, "attack": 0.5, "release": 1, "to": [0.6, 1.1]},
            "glow": {"from": "bright", "low": 0.3, "high": 0.8, "attack": 0.4, "release": 0.8, "to": [0, 0.5]},
        },
    },
}
"""Finished looks by name."""

_LIGHT = to_light(np.arange(256, dtype=np.float32) / 255)
_CODE = np.round(to_code((np.arange(65536, dtype=np.float32) / 65535)) * 255).astype(np.uint8)


def wander(second: float, seed: int) -> float:
    """A smooth noise from -1 to 1 that has an own value at every second, its turns about twelve a second."""
    at = second * 12
    low = int(np.floor(at))

    def point(n: int) -> float:
        made = (n * 374761393 + seed * 668265263) & 0xFFFFFFFF
        made = ((made ^ (made >> 13)) * 1274126177) & 0xFFFFFFFF
        return (made ^ (made >> 16)) / 0xFFFFFFFF * 2 - 1

    part = at - low
    part = part * part * (3 - 2 * part)
    return point(low) * (1 - part) + point(low + 1) * part


def placed(light: np.ndarray, v: Mapping[str, float], second: float) -> np.ndarray:
    """A picture moved, turned, and brought closer about its center, its border mirrored where it comes short."""
    import cv2

    x = v["x"] + v["shake"] * wander(second, 1)
    y = v["y"] + v["shake"] * wander(second, 2)
    turn = v["rotate"] + v["shake"] * 40 * wander(second, 3)
    if v["scale"] == 1 and not x and not y and not turn:
        return light
    height, width = light.shape[:2]
    matrix = cv2.getRotationMatrix2D(((width - 1) / 2, (height - 1) / 2), turn, max(v["scale"], 1e-3))
    matrix[:, 2] += (x * width, y * height)
    return cv2.warpAffine(light, matrix, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def drawn(frame: np.ndarray, earlier: list[np.ndarray], v: Mapping[str, float], second: float, gap: float) -> np.ndarray:
    """One frame of bytes with its values on it; `earlier` are the source frames an echo shows, `gap` seconds apart, newest first."""
    import cv2

    height, width = frame.shape[:2]
    light = placed(cv2.LUT(frame, _LIGHT), v, second)
    if v["pixelate"] * width >= 2:
        block = v["pixelate"] * width
        small = cv2.resize(light, (max(1, round(width / block)), max(1, round(height / block))), interpolation=cv2.INTER_AREA)
        light = cv2.resize(small, (width, height), interpolation=cv2.INTER_NEAREST)
    if v["blur"] * width > 0.3:
        light = cv2.GaussianBlur(light, (0, 0), v["blur"] * width, borderType=cv2.BORDER_REPLICATE)
    if abs(v["split"]) * width > 0.25:
        light = light.copy()
        for channel, side in ((0, 1), (2, -1)):
            move = np.float32([[1, 0, side * v["split"] * width], [0, 1, 0]])
            light[..., channel] = cv2.warpAffine(light[..., channel], move, (width, height), borderMode=cv2.BORDER_REPLICATE)
    if v["echo"] > 0.01 and earlier:
        keep = min(v["echo"], 0.95)
        weights = keep ** np.arange(len(earlier) + 1)
        weights = (weights / weights.sum()).tolist()
        light = light * weights[0]
        for index, (old, weight) in enumerate(zip(earlier, weights[1:], strict=True), 1):
            light = cv2.scaleAdd(placed(cv2.LUT(old, _LIGHT), v, second - index * gap), weight, light)
    if v["glow"] > 0.002:
        small = cv2.resize(light, (max(1, width // 4), max(1, height // 4)), interpolation=cv2.INTER_AREA)
        bright = small * np.clip((small @ LUMA - 0.25) / 0.5, 0, 1)[..., None]
        halo = sum(cv2.GaussianBlur(bright, (0, 0), size * width / 4) for size in (0.006, 0.02, 0.05)) / 1.5
        light = light + cv2.resize(halo, (width, height), interpolation=cv2.INTER_LINEAR) * np.float32(v["glow"])
    gain = v["dim"] * 2 ** v["exposure"]
    if gain != 1:
        light = light * np.float32(max(gain, 0))
    if v["saturation"] != 1 or v["hue"]:
        light = cv2.transform(light, color_matrix(v["saturation"], v["hue"]))
    if v["flash"] > 0:
        white = np.float32(min(v["flash"], 1))
        light = np.clip(light, 0, 1) * (1 - white) + white
    out = _CODE[cv2.multiply(light, (65535.0, 65535.0, 65535.0, 0), dtype=cv2.CV_16U)]
    if v["contrast"] != 1 or v["invert"] > 0:
        codes = np.arange(256) / 255
        codes = np.clip((codes - 0.5) * v["contrast"] + 0.5, 0, 1)
        codes = codes + (1 - 2 * codes) * min(max(v["invert"], 0), 1)
        out = cv2.LUT(out, (codes * 255 + 0.5).astype(np.uint8))
    return out


def color_matrix(saturation: float, hue: float) -> np.ndarray:
    """A matrix on linear light that scales color about its own luminance and turns its hue by degrees."""
    gray = np.tile(LUMA, (3, 1))
    made = gray + (np.eye(3) - gray) * max(saturation, 0)
    if hue:
        turn, cross = np.deg2rad(hue), np.array([[0, -1, 1], [1, 0, -1], [-1, 1, 0]]) / np.sqrt(3)
        spin = np.eye(3) * np.cos(turn) + cross * np.sin(turn) + (1 - np.cos(turn)) / 3
        made = made @ spin
        made += np.outer(np.ones(3), LUMA - LUMA @ made)
    return made.astype(np.float32)


def render(frames: Iterable[np.ndarray], values: Mapping[str, np.ndarray], fps: float, start: float = 0.0, workers: int = 4) -> Iterator[np.ndarray]:
    """Every frame with its values on it, in order, drawn on so many threads at once.

    Where the picture was cut is seen in its echo for a moment, as it is on a
    tape.
    """
    import cv2

    cv2.setNumThreads(1)
    rows = {name: values.get(name) for name in EFFECTS}
    gap = max(1, round(fps / 15))
    held: list[np.ndarray] = []
    waiting: list[Future[np.ndarray]] = []

    def at(index: int) -> dict[str, float]:
        return {name: EFFECTS[name] if row is None else float(row[index]) for name, row in rows.items()}

    with ThreadPoolExecutor(workers) as pool:
        for index, frame in enumerate(frames):
            held.insert(0, frame)
            del held[ECHOES * gap + 1 :]
            waiting.append(pool.submit(drawn, frame, held[gap::gap], at(index), start + index / fps, gap / fps))
            if len(waiting) > workers * 2:
                yield waiting.pop(0).result()
        for made in waiting:
            yield made.result()


def shots(lengths: list[int], cuts: list[int], count: int, fps: float) -> list[tuple[int, int]]:
    """Which source, and which of its frames, each frame of the film shows when it is cut at `cuts`.

    Several sources follow one another, each going on from where it was left.
    One alone is cut against itself: each shot starts as far from the last
    as a golden-section step through its length takes it, so that no two
    neighbors look alike.
    """
    out: list[tuple[int, int]] = []
    left = [0] * len(lengths)
    ends = [*cuts, count]
    start = 0
    for shot, end in enumerate(ends):
        which = shot % len(lengths)
        size = end - start
        if len(lengths) == 1 and cuts:
            room = max(1, lengths[0] - size)
            left[0] = int((shot * 0.381966) % 1 * room)
        out += [(which, (left[which] + n) % max(1, lengths[which])) for n in range(size)]
        left[which] += size
        start = end
    return list(islice(out, count))
