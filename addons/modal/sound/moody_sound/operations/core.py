# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What an operation is, and the signal tools the sound side and the picture side of one share.

An `Operation` is one of the atlas's mappings as two functions with one set of
knobs, so that the same numbers can be tried on a sound and on a picture. Its
sound side takes `(channels, samples)`. Its picture side takes one picture at
a time where the operation acts within a frame (`picture`), or the run of
frames where it acts across them (`frames`), and a still is then refused. A
picture arrives in linear light where light adds or is scaled (`light`), and
as the file's codes where the mapping is about codes.

**One unit for lengths.** A length along a row is in pixels, and a pixel
stands for so many samples (`Asked.step`, 6 unless asked otherwise, which
makes a 16-pixel stripe a 500 Hz tone at 48 kHz). A length in time is in
seconds on both sides.

**Edges.** A sound has silence before its first sample. A picture's border is
repeated outward, and a shifted row wraps.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.mapping import smoothed

STEP = 6.0
"""Samples a pixel stands for."""


@dataclass(frozen=True)
class Knob:
    """One setting of an operation: what it is unless given, its unit, and what it does; text where its default is text."""

    default: float | str
    unit: str
    about: str
    low: float = -np.inf
    high: float = np.inf


@dataclass
class Asked:
    """What one run of an operation was asked: its knobs, and the facts of the signal it is on."""

    knobs: dict[str, Any]
    step: float = 1.0
    """Samples a pixel stands for on the sound side, 1 on the picture side."""
    rate: float = 48000.0
    """Samples a second on the sound side, frames a second on the picture side."""
    length: int = 0
    """Samples, or frames, there are."""
    index: int = 0
    """The frame a picture is, counted from 0."""
    other: Any = None
    """The second input (`--with`): a sound of the same shape, or a function from a frame's index to its picture."""
    made_rate: float | None = None
    """The rate of what came out, where the operation changed it."""

    def __getattr__(self, name: str) -> Any:
        """A knob by its name."""
        try:
            return self.__dict__["knobs"][name]
        except KeyError:
            raise AttributeError(name) from None

    def span(self, name: str) -> int:
        """A knob that is a length in pixels, in whole steps of this side."""
        return round(self.knobs[name] * self.step)

    def steps(self, name: str) -> int:
        """A knob that is a length in seconds, in whole samples or frames, at least one."""
        return max(1, round(self.knobs[name] * self.rate))


Sound = Callable[[np.ndarray, Asked], np.ndarray]
Picture = Callable[[np.ndarray, Asked], np.ndarray]
Frames = Callable[[Iterator[np.ndarray], Asked], Iterator[np.ndarray]]


@dataclass(frozen=True)
class Operation:
    """One mapping as it is run."""

    number: int
    name: str
    about: str
    sound: Sound
    picture: Picture | None = None
    frames: Frames | None = None
    light: bool = True
    """Whether the picture side works in linear light."""
    second: bool = False
    """Whether it needs a second input."""
    knobs: dict[str, Knob] = field(default_factory=dict)

    def asked(self, given: dict[str, Any]) -> dict[str, Any]:
        """Every knob with the value given or its own, checked against its range; an unknown one is refused."""
        for name in given:
            if name not in self.knobs:
                have = ", ".join(f"--{known}" for known in self.knobs) or "none"
                raise Wrong(f"{self.number} {self.name} has no knob --{name}; it has {have}")
        out = {}
        for name, knob in self.knobs.items():
            value = given.get(name, knob.default)
            if not isinstance(knob.default, str):
                try:
                    value = float(value)
                except ValueError as problem:
                    raise Wrong(f"--{name} is a number, not {value!r}") from problem
                if not knob.low <= value <= knob.high:
                    raise Wrong(f"--{name} {value:g} is outside {knob.low:g} to {knob.high:g}")
            out[name] = value
        return out


def numbers(text: str, name: str, count: int | None = None) -> np.ndarray:
    """A knob that is a list of numbers, `0,0.1,0.5`."""
    try:
        made = np.array([float(part) for part in text.replace(";", ",").split(",")])
    except ValueError as problem:
        raise Wrong(f"--{name} is numbers with commas between, not {text!r}") from problem
    if count is not None and len(made) != count:
        raise Wrong(f"--{name} needs {count} numbers, and has {len(made)}")
    return made


def unsigned(x: np.ndarray) -> np.ndarray:
    """A signed signal on -1 to 1 as 0 to 1, which is how a picture holds it."""
    return (x + 1) / 2


def signed(u: np.ndarray) -> np.ndarray:
    """A value on 0 to 1 as a signed one on -1 to 1."""
    return 2 * u - 1


def ratio(db: float) -> float:
    """A gain in decibels of amplitude as a multiplier."""
    return float(10 ** (db / 20))


def convolved(sound: np.ndarray, kernel: np.ndarray, anchor: int = 0) -> np.ndarray:
    """A sound through a kernel along its samples, as long as it was; `anchor` is the kernel's entry that is now."""
    size = sound.shape[-1] + len(kernel) - 1
    whole = 1 << (size - 1).bit_length()
    full = np.fft.irfft(np.fft.rfft(sound, whole) * np.fft.rfft(kernel, whole), whole)
    return full[..., anchor : anchor + sound.shape[-1]]


def row_filtered(picture: np.ndarray, kernel: np.ndarray, anchor: int = 0, down: bool = False) -> np.ndarray:
    """A picture through the same kernel along its rows, and down its columns too where asked, its border repeated."""
    import cv2

    flipped = kernel[::-1].astype(np.float32)
    at = len(kernel) - 1 - anchor
    out = cv2.filter2D(picture, cv2.CV_32F, flipped[None, :], anchor=(at, 0), borderType=cv2.BORDER_REPLICATE)
    if down:
        out = cv2.filter2D(out, cv2.CV_32F, flipped[:, None], anchor=(0, at), borderType=cv2.BORDER_REPLICATE)
    return out


def gaussian(sigma: float) -> np.ndarray:
    """A Gaussian kernel of this standard deviation in steps, its sum 1, four deviations to each side."""
    reach = max(1, int(np.ceil(4 * sigma)))
    at = np.arange(-reach, reach + 1)
    kernel = np.exp(-0.5 * (at / max(sigma, 1e-6)) ** 2)
    return kernel / kernel.sum()


def low_pass(cut: float, taps: int = 63) -> np.ndarray:
    """A windowed-sinc low-pass kernel, `cut` in cycles a step, its sum 1."""
    at = np.arange(taps) - (taps - 1) / 2
    kernel = 2 * cut * np.sinc(2 * cut * at) * np.blackman(taps)
    return kernel / kernel.sum()


def shifted(row: np.ndarray, by: int) -> np.ndarray:
    """A sound later by `by` samples, silence before it."""
    out = np.zeros_like(row)
    if by < row.shape[-1]:
        out[..., by:] = row[..., : row.shape[-1] - by] if by else row
    return out


def read_at(sound: np.ndarray, where: np.ndarray) -> np.ndarray:
    """A sound read at any positions in samples, straight between two of them, silence outside it."""
    index = np.arange(sound.shape[-1])
    return np.stack([np.interp(where, index, channel, left=0.0, right=0.0) for channel in sound])


def detected(key: np.ndarray, rate: float, attack: float, release: float) -> np.ndarray:
    """The level of a key signal: its loudest channel's magnitude, followed with a rise and a fall of their own."""
    return smoothed(np.abs(np.atleast_2d(key)).max(axis=0), rate, attack, release)


def luma(light: np.ndarray) -> np.ndarray:
    """The luminance of a picture in linear light, by Rec. 709's weights, one value a pixel."""
    return light @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def past(frames: Iterator[np.ndarray], depth: int) -> Iterator[list[np.ndarray]]:
    """Each frame with the `depth` before it, the newest first; before the first there is none."""
    kept: list[np.ndarray] = []
    for frame in frames:
        kept.insert(0, frame)
        del kept[depth + 1 :]
        yield kept
