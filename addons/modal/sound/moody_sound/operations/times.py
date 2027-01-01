# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Operations over time: speed, reading order, exposure, echoes, and the envelopes that automate a level.

A side with no docstring is what its entry in `OPERATIONS` says it is. A video
is read into memory where its frames are read out of order, as bytes, and one
too long for that is refused.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.media import to_code, to_light
from moody_sound.operations.core import (
    Asked,
    Knob,
    Operation,
    numbers,
    past,
    ratio,
    read_at,
    shifted,
)

MOST_BYTES = 3_000_000_000
"""The most of a video that is held in memory at once."""


def kept(frames: Iterator[np.ndarray]) -> list[np.ndarray]:
    """Every frame in memory, as the codes of a file."""
    out: list[np.ndarray] = []
    for frame in frames:
        out.append((np.clip(to_code(frame), 0, 1) * 255 + 0.5).astype(np.uint8))
        if len(out) * out[0].nbytes > MOST_BYTES:
            raise Wrong("this video is too long or too large to be read out of order; cut it, or make it smaller, first")
    return out


def lit(frame: np.ndarray) -> np.ndarray:
    """A kept frame in linear light again."""
    return to_light(frame.astype(np.float32) / 255)


def read_frames(where: Callable[[list[np.ndarray], Asked], np.ndarray]) -> Callable[[Iterator[np.ndarray], Asked], Iterator[np.ndarray]]:
    """A picture side that shows, at each frame, the kept frame whose number `where` gives."""

    def side(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
        held = kept(frames)
        for number in where(held, k):
            yield lit(held[int(np.clip(np.floor(number + 1e-6), 0, len(held) - 1))])

    return side


def anchors(k: Asked) -> tuple[np.ndarray, np.ndarray]:
    """The pairs of output time and source time of `--anchors`, `0:0,1:2,3:3`."""
    try:
        pairs = np.array([[float(end) for end in pair.split(":")] for pair in k.anchors.split(",")])
        out, source = pairs[:, 0], pairs[:, 1]
    except (ValueError, IndexError) as problem:
        raise Wrong(f'--anchors is pairs of output second and source second, "0:0,1:2,3:3", not {k.anchors!r}') from problem
    if len(out) < 2 or np.any(np.diff(out) <= 0):
        raise Wrong("--anchors needs two pairs or more, later and later on the output")
    return out, source


def remapped(k: Asked) -> np.ndarray:
    """The source position, in samples or frames, of every output one."""
    out, source = anchors(k)
    at = np.arange(round(out[-1] * k.rate)) / k.rate
    return np.interp(at, out, source) * k.rate


def exposed(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
    """Each frame is the average of the light over the shutter's time up to it, a part of a frame counted as that part."""
    size = max(1.0, k.seconds * k.rate)
    weights = np.clip(size - np.arange(int(np.ceil(size))), 0, 1)
    for held in past(frames, len(weights) - 1):
        have = weights[: len(held)]
        yield sum(frame * np.float32(weight) for frame, weight in zip(held, have / have.sum(), strict=True))


def exposed_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    size = k.steps("seconds")
    total = np.cumsum(np.pad(x, ((0, 0), (size, 0))), axis=1)
    return (total[:, size:] - total[:, :-size]) / size


def frozen_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    """From `at` on, one short window of the sound goes around and around, each turn blended into the next.

    It is held for a whole number of windows, so the sound goes on from the
    window's end without a jump.
    """
    start, size = round(k.at * k.rate), k.steps("window")
    fade = max(1, size // 4)
    piece = x[:, start : start + size + fade]
    if piece.shape[1] < size + fade:
        raise Wrong(f"--at {k.at:g} leaves less than {k.window * 1.25:g} s of sound to hold")
    turn = piece[:, :size].copy()
    u = np.arange(fade) / fade * np.pi / 2
    turn[:, :fade] = turn[:, :fade] * np.sin(u) + piece[:, size:] * np.cos(u)
    more = max(0, round(k.seconds * k.rate / size) - 1)
    return np.concatenate([x[:, : start + size], np.tile(turn, more), x[:, start + size :]], axis=1)


def taps(k: Asked) -> list[tuple[int, float]]:
    """How late and how strong each copy of a multi-tap delay is, the sound itself among them."""
    return [(round(count * k.delay * k.rate), k.amount * k.decay**count) for count in range(int(k.copies) + 1)]


def tapped(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
    wanted = taps(k)
    for held in past(frames, wanted[-1][0]):
        yield sum((held[late] * np.float32(weight) for late, weight in wanted if late < len(held)), np.zeros_like(held[0]))


def looped(x: np.ndarray, size: int, mix: float, back: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
    """A feedback delay: what comes out is `mix` of the input and, `size` samples later, what `back` makes of the output."""
    out = mix * x
    for start in range(size, x.shape[1], size):
        end = min(start + size, x.shape[1])
        out[:, start:end] += back(out[:, start - size : end - size])
    return out


def looped_frames(frames: Iterator[np.ndarray], k: Asked, mix: float, back: Callable[[np.ndarray], np.ndarray]) -> Iterator[np.ndarray]:
    """The same loop over frames."""
    size, made = k.steps("delay"), []
    for frame in frames:
        out = mix * frame + (back(made[0]) if len(made) == size else 0)
        made = [*made[-(size - 1) :], out] if size > 1 else [out]
        yield out


def persistence(k: Asked) -> float:
    """What a loop multiplies by so that a contribution is halved every `half` seconds."""
    return 2 ** (-k.delay / k.half)


def modulated_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    at = np.arange(x.shape[1])
    late = k.delay * k.rate * (0.5 + 0.5 * np.sin(2 * np.pi * k.hz * at / k.rate))
    return read_at(x, at - late)


def scanned(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
    """Each row is read later than the one above it, the last by the whole delay."""
    for held in past(frames, k.steps("delay")):
        rows = held[0].shape[0]
        late = np.minimum(np.round(np.arange(rows) / max(1, rows - 1) * k.delay * k.rate).astype(int), len(held) - 1)
        yield np.stack([held[number][row] for row, number in enumerate(late)])


def crossed(x: np.ndarray) -> np.ndarray:
    """Left and right swapped; on a picture, red and green, its blue put out."""
    return x[::-1] if x.ndim == 2 else np.stack([x[..., 1], x[..., 0], np.zeros_like(x[..., 2])], axis=2)


def bounced(x: np.ndarray, k: Asked) -> np.ndarray:
    if x.shape[0] != 2:
        raise Wrong("53 ping-pong needs a stereo sound")
    return looped(x, k.steps("delay"), 1.0, lambda out: k.back * crossed(out))


def flanged(x: np.ndarray, k: Asked) -> np.ndarray:
    at = np.arange(x.shape[1])
    late = k.reach * k.step * (0.5 + 0.5 * np.sin(2 * np.pi * k.hz * at / k.rate))
    return (1 - k.mix) * x + k.mix * read_at(x, at - late)


def flanged_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    import cv2

    moved = k.reach * (0.5 + 0.5 * np.sin(2 * np.pi * k.hz * k.index / k.rate))
    copy = cv2.warpAffine(u, np.array([[1, 0, moved], [0, 1, 0]], np.float32), (u.shape[1], u.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    return (1 - k.mix) * u + k.mix * copy


def bezier(u: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """A cubic Bézier easing by its two handles, as a browser reads `cubic-bezier()`."""
    part = np.linspace(0, 1, 2049)
    first, second, whole = 3 * part * (1 - part) ** 2, 3 * part**2 * (1 - part), part**3
    return np.interp(u, first * ends[0] + second * ends[2] + whole, first * ends[1] + second * ends[3] + whole)


def envelope(shape: Callable[[np.ndarray, Asked], np.ndarray]) -> tuple[Callable[[np.ndarray, Asked], np.ndarray], Callable[[np.ndarray, Asked], np.ndarray]]:
    """Both sides of an operation whose level is a function of time alone."""

    def sound(x: np.ndarray, k: Asked) -> np.ndarray:
        return x * shape(np.arange(x.shape[1]) / k.rate, k)

    def picture(u: np.ndarray, k: Asked) -> np.ndarray:
        return u * np.float32(shape(np.array([k.index / k.rate]), k)[0])

    return sound, picture


def faded(t: np.ndarray, k: Asked) -> np.ndarray:
    """A level from one value to another in a straight line, of decibels or of amplitude."""
    u = np.clip((t - k.start) / max(k.seconds, 1e-9), 0, 1)
    if k.law == "db":
        return 10 ** ((k.first + (k.last - k.first) * u) / 20)
    if k.law != "linear":
        raise Wrong(f"--law is db or linear, not {k.law}")
    return ratio(k.first) + (ratio(k.last) - ratio(k.first)) * u


def eased(t: np.ndarray, k: Asked) -> np.ndarray:
    u = np.clip((t - k.start) / max(k.seconds, 1e-9), 0, 1)
    return k.first + (k.last - k.first) * bezier(u, numbers(k.handles, "handles", 4))


def swung(t: np.ndarray, k: Asked) -> np.ndarray:
    return np.maximum(k.middle + k.depth * np.sin(2 * np.pi * (k.bpm / (60 * k.every) * t + k.phase)), 0)


def gated(t: np.ndarray, k: Asked) -> np.ndarray:
    """Attack, decay, sustain, and release, started again every `every` seconds."""
    since = np.mod(t, k.every)
    held = np.interp(since, [0, max(k.attack, 1e-9), k.attack + max(k.decay, 1e-9)], [0, 1, k.sustain])
    at_end = np.interp(k.gate, [0, max(k.attack, 1e-9), k.attack + max(k.decay, 1e-9)], [0, 1, k.sustain])
    fall = np.clip(1 - (since - k.gate) / max(k.release, 1e-9), 0, 1)
    return np.where(since < k.gate, held, at_end * fall)


def stepped(t: np.ndarray, k: Asked) -> np.ndarray:
    levels = numbers(k.levels, "levels")
    return levels[np.floor(t / k.every + 1e-9).astype(int) % len(levels)]


DELAY = Knob(0.25, "s", "how late a copy is; an eighth note at 120 BPM is 0.25", 1e-4, 60)
START = Knob(0, "s", "when it starts", 0, 1e6)
SECONDS = Knob(2, "s", "how long it takes", 0, 1e6)
HZ = Knob(0.25, "Hz", "how often it goes there and back", 0, 1000)

OPERATIONS = [
    Operation(43, "speed", "Plays at another speed, pitch with it",
              lambda x, k: read_at(x, np.arange(int(x.shape[1] / k.speed)) * k.speed), frames=read_frames(lambda held, k: np.arange(int(len(held) / k.speed)) * k.speed),
              knobs={"speed": Knob(2, "", "2 is twice as fast", 0.01, 100)}),
    Operation(44, "remap", "Ties output times to source times and plays straight between them",
              lambda x, k: read_at(x, remapped(k)), frames=read_frames(lambda held, k: remapped(k)), knobs={"anchors": Knob("0:0,1:0.5,2:2", "", "output second, a colon, and source second, for each tie")}),
    Operation(45, "reverse", "Plays from the end to the start",
              lambda x, k: x[:, ::-1], frames=read_frames(lambda held, k: np.arange(len(held))[::-1])),
    Operation(47, "expose", "Averages over the shutter's time: motion blur, a smeared sound",
              exposed_sound, frames=exposed, knobs={"seconds": Knob(1 / 8, "s", "how long the shutter is open; 180 degrees at 24 fps is 1/48", 1e-6, 10)}),
    Operation(48, "freeze", "Holds one moment while time goes on: a looped grain, a held frame",
              frozen_sound, frames=read_frames(lambda held, k: np.concatenate([np.arange(round(k.at * k.rate)), np.full(round(k.seconds * k.rate), round(k.at * k.rate)), np.arange(round(k.at * k.rate) + 1, len(held))])),
              knobs={"at": Knob(0.5, "s", "the moment", 0, 1e6), "seconds": SECONDS, "window": Knob(0.08, "s", "how long the looped piece is, on the sound", 0.001, 10)}),
    Operation(49, "echo", "Adds a few copies, each later and weaker; the trail ends after the last",
              lambda x, k: sum(shifted(x, late) * weight for late, weight in taps(k)), frames=tapped,
              knobs={"delay": DELAY, "copies": Knob(2, "", "how many come after the first", 0, 64), "amount": Knob(0.5, "", "how strong the first is", 0, 4), "decay": Knob(0.5, "", "each against the one before it", 0, 1)}),
    Operation(50, "feedback", "Feeds the output back in, so a copy repeats for as long as it can be seen or heard",
              lambda x, k: looped(x, k.steps("delay"), k.amount, lambda out: k.back * out), frames=lambda frames, k: looped_frames(frames, k, k.amount, lambda out: k.back * out),
              knobs={"delay": DELAY, "amount": Knob(0.5, "", "how much of the input goes in", 0, 4), "back": Knob(0.5, "", "how much of the output comes back; under 1, or it grows", -0.999, 0.999)}),
    Operation(51, "persist", "Feeds the output back so that a trail is halved in a time that no frame rate changes",
              lambda x, k: looped(x, k.steps("delay"), 1 - persistence(k), lambda out: persistence(k) * out), frames=lambda frames, k: looped_frames(frames, k, 1 - persistence(k), lambda out: persistence(k) * out),
              knobs={"half": Knob(0.5, "s", "how long until a contribution is half as strong", 1e-3, 1e3), "delay": Knob(1 / 24, "s", "the loop's own length", 1e-4, 60)}),
    Operation(52, "scan", "Reads each point from another moment: a wandering delay, a slit scan",
              modulated_sound, frames=scanned, knobs={"delay": DELAY, "hz": HZ}),
    Operation(53, "ping-pong", "Sends each echo to the other side: left and right, red and green",
              bounced, frames=lambda frames, k: looped_frames(frames, k, 1.0, lambda out: np.float32(k.back) * crossed(out)), knobs={"delay": DELAY, "back": Knob(0.6, "", "each against the one before it", 0, 0.999)}),
    Operation(54, "flange", "Mixes in a copy that slides back and forth: a sweep, a double image",
              flanged, flanged_picture, knobs={"reach": Knob(12, "px", "how far the copy goes", 0), "hz": HZ, "mix": Knob(0.5, "", "how much of the copy there is", 0, 1)}),
    Operation(55, "fade", "Takes the level from one value to another in a straight line",
              *envelope(faded), knobs={"first": Knob(-60, "dB", "the level it starts at", -120, 24), "last": Knob(0, "dB", "the level it ends at", -120, 24), "start": START, "seconds": SECONDS,
                                       "law": Knob("db", "", "db, which sounds even, or linear, which looks even in light")}),
    Operation(56, "ease", "Takes the level from one value to another along a curve with handles",
              *envelope(eased), knobs={"first": Knob(0, "", "the multiplier it starts at", 0, 16), "last": Knob(1, "", "the one it ends at", 0, 16), "start": START, "seconds": SECONDS,
                                       "handles": Knob("0.42,0,0.58,1", "", "the curve, as cubic-bezier() has it")}),
    Operation(57, "swing", "Moves the level on a sine in time with the beat: tremolo, a pulsing light",
              *envelope(swung), knobs={"bpm": Knob(120, "", "beats a minute", 1, 1000), "every": Knob(1, "beats", "how long one swing is", 1e-3, 1e4), "middle": Knob(0.7, "", "the multiplier it swings about", 0, 16),
                                       "depth": Knob(0.3, "", "how far it swings each way", 0, 16), "phase": Knob(0, "cycles", "where it starts")}),
    Operation(58, "gate-envelope", "Shapes the level by attack, decay, sustain, and release, over and over",
              *envelope(gated), knobs={"every": Knob(0.5, "s", "how often the gate opens", 1e-3, 1e4), "gate": Knob(0.2, "s", "how long it stays open", 0, 1e4), "attack": Knob(0.01, "s", "the rise", 0, 60),
                                       "decay": Knob(0.08, "s", "the fall to the held level", 0, 60), "sustain": Knob(0.4, "", "the held level", 0, 1), "release": Knob(0.15, "s", "the fall after it closes", 0, 60)}),
    Operation(59, "steps", "Jumps between levels and holds each: a gate pattern, hold keyframes",
              *envelope(stepped), knobs={"levels": Knob("1,0,1,0.4", "", "the levels, one after another and around again"), "every": Knob(0.125, "s", "how long each is held", 1e-4, 1e4)}),
]
"""Mappings on time, from 43 to 59, that can be run."""
