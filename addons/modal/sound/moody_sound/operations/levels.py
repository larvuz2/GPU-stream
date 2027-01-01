# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Operations on the values themselves: gain, curves, mixing two inputs, channels, and dynamics.

A side with no docstring is what its entry in `OPERATIONS` says it is. A
level is measured on a sound over time, with a rise and a fall, and on a
picture at each pixel.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.mapping import smoothed
from moody_sound.media import tool
from moody_sound.operations.core import (
    Asked,
    Knob,
    Operation,
    convolved,
    detected,
    gaussian,
    luma,
    numbers,
    ratio,
    row_filtered,
    signed,
    unsigned,
)

MATRICES = {
    "swap": {2: "0,1,1,0", 3: "0,0,1,0,1,0,1,0,0"},
    "mono": {2: "0.5,0.5,0.5,0.5", 3: "0.2126,0.7152,0.0722,0.2126,0.7152,0.0722,0.2126,0.7152,0.0722"},
}
"""Channel matrices by name, for a stereo sound and for a color picture."""
GREY = 0.18
"""The linear light a picture's exposure is brought to."""


def table(u: np.ndarray, k: Asked) -> np.ndarray:
    """A curve through evenly spaced points, straight between two of them."""
    points = numbers(k.curve, "curve")
    return np.interp(np.clip(u, 0, 1), np.linspace(0, 1, len(points)), points)


def rolled(x: np.ndarray, knee: float) -> np.ndarray:
    """Magnitudes over `knee` bent toward 1, which they never pass; the slope is unbroken at the knee."""
    size, room = np.abs(x), 1 - knee
    return np.where(size <= knee, x, np.sign(x) * (knee + room * np.tanh((size - knee) / room)))


def matrixed(x: np.ndarray, k: Asked) -> np.ndarray:
    """Channels first, through the matrix asked for."""
    count = x.shape[0]
    named = MATRICES.get(k.matrix)
    if named is not None and count not in named:
        raise Wrong(f'the matrix "{k.matrix}" mixes {" or ".join(map(str, named))} channels, and this has {count}')
    made = named[count] if named else k.matrix
    return np.tensordot(numbers(made, "matrix", count * count).reshape(count, count), x, axes=1)


def width_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    if x.shape[0] != 2:
        raise Wrong("36 width needs a stereo sound")
    middle = x.mean(axis=0, keepdims=True)
    return middle + k.width * (x - middle)


def width_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    neutral = luma(u)[..., None]
    return neutral + k.width * (u - neutral)


def pressed(level: np.ndarray, threshold: float, slope: float) -> np.ndarray:
    """The gain that brings a level over the threshold down to 1/`slope` of the distance, in decibels' straight line."""
    over = np.maximum(20 * np.log10(np.maximum(level, 1e-9)) - threshold, 0)
    return 10 ** (-over * (1 - 1 / slope) / 20)


def compress_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return x * pressed(detected(x, k.rate, k.attack, k.release), k.threshold, k.ratio) * ratio(k.makeup)


def compress_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    return u * pressed(luma(u), k.threshold, k.ratio)[..., None] * ratio(k.makeup)


def gate_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    open_now = (detected(x, k.rate, 0, 0.01) > ratio(k.threshold)).astype(float)
    return x * smoothed(open_now, k.rate, k.attack, k.release)


def duck_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    key = detected(k.other, k.rate, k.attack, k.release)
    return x * (1 - k.depth * np.clip((key - ratio(k.threshold)) / (1 - ratio(k.threshold)), 0, 1))


def duck_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    key = luma(k.other(k.index))
    return u * (1 - k.depth * np.clip((key - ratio(k.threshold)) / (1 - ratio(k.threshold)), 0, 1))[..., None]


def lag_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return np.stack([smoothed(channel, k.rate, k.rise, k.fall) for channel in x])


def lag_frames(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
    """Each pixel follows its value with a rise and a fall of its own."""
    up, down = (float(np.exp(-1 / k.rate / tau)) if tau > 0 else 0.0 for tau in (k.rise, k.fall))
    kept = None
    for frame in frames:
        if kept is None:
            kept = frame
        a = np.where(frame > kept, up, down).astype(np.float32)
        kept = a * kept + (1 - a) * frame
        yield kept


def level_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    size = max(1, round(0.01 * k.rate))
    blocks = np.sqrt(np.add.reduceat(np.mean(x**2, axis=0), np.arange(0, x.shape[1], size)) / size)
    wanted = np.clip(ratio(k.target) / np.maximum(blocks, 1e-9), ratio(-k.most), ratio(k.most))
    gain = smoothed(wanted, k.rate / size, k.up, k.down)
    return x * np.interp(np.arange(x.shape[1]), np.arange(len(gain)) * size, gain)


def level_frames(frames: Iterator[np.ndarray], k: Asked) -> Iterator[np.ndarray]:
    """Each frame's exposure moves toward the one that brings its average light to middle gray."""
    up, down = (float(np.exp(-1 / k.rate / tau)) if tau > 0 else 0.0 for tau in (k.up, k.down))
    gain = None
    for frame in frames:
        measured = float(np.exp(np.mean(np.log(luma(frame) + 1e-4))))
        wanted = float(np.clip(GREY / measured, ratio(-k.most), ratio(k.most)))
        a = up if gain is not None and wanted > gain else down
        gain = wanted if gain is None else a * gain + (1 - a) * wanted
        yield frame * gain


def send_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    loud = x * (detected(x, k.rate, 0.001, 0.05) > ratio(k.threshold))
    size = max(1, round(k.seconds * k.rate))
    tail = np.random.default_rng(7).standard_normal(size) * 10 ** (-3 * np.arange(size) / size)
    return x + k.amount * convolved(loud, tail / np.sqrt(np.sum(tail**2)))


def send_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    kernel = gaussian(k.radius)
    bright = np.maximum(u - ratio(k.threshold), 0)
    return u + k.amount * row_filtered(bright.astype(np.float32), kernel, len(kernel) // 2, down=True)


def coded_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    """Through Opus and back at 48 kHz, cut to the length it had."""
    command = [tool("ffmpeg"), "-v", "error", "-f", "f32le", "-ar", str(int(k.rate)), "-ac", str(x.shape[0])]
    packed = subprocess.run([*command, "-i", "-", "-c:a", "libopus", "-b:a", f"{int(k.kbps)}k", "-f", "ogg", "-"],
                            input=x.T.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    how = ["-f", "f32le", "-ar", str(int(k.rate)), "-ac", str(x.shape[0]), "-"]
    data = subprocess.run([command[0], "-v", "error", "-i", "-", *how], input=packed, capture_output=True, check=True).stdout
    made = np.frombuffer(data, np.float32).reshape(-1, x.shape[0]).T
    return np.pad(made, ((0, 0), (0, max(0, x.shape[1] - made.shape[1]))))[:, : x.shape[1]]


def coded_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    import cv2

    _, packed = cv2.imencode(".jpg", (np.clip(u, 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, int(k.quality)])
    return cv2.imdecode(packed, cv2.IMREAD_COLOR).astype(np.float32) / 255


def other_of(k: Asked) -> np.ndarray:
    """The second input where this one is: the sound, or the frame of the same number."""
    return k.other(k.index) if callable(k.other) else k.other


def faded(x: np.ndarray, k: Asked) -> np.ndarray:
    """From this input to the second, by the law asked for."""
    if k.law not in ("linear", "power"):
        raise Wrong(f"--law is linear or power, not {k.law}")
    first, last = (1 - k.mix, k.mix) if k.law == "linear" else (np.cos(np.pi * k.mix / 2), np.sin(np.pi * k.mix / 2))
    return first * x + last * other_of(k)


THRESHOLD = Knob(-18, "dB", "the level from which it acts, 0 being full scale or white", -120, 24)
ATTACK = Knob(0.005, "s", "how quickly it takes hold, on the sound", 0, 10)
RELEASE = Knob(0.12, "s", "how quickly it lets go, on the sound", 0, 10)
RATIO = Knob(4, "", "how many decibels over the threshold become one", 1, 1000)
MIX = Knob(0.5, "", "how much of the second there is", 0, 1)
MAKEUP = Knob(0, "dB", "a gain after it", -60, 60)

OPERATIONS = [
    Operation(25, "gain", "Multiplies by one number: 6.02 dB louder is one stop brighter",
              lambda x, k: x * ratio(k.db), lambda u, k: u * ratio(k.db), knobs={"db": Knob(6.0206, "dB", "the gain; a stop is 6.0206", -120, 60)}),
    Operation(26, "offset", "Adds one number to everything: a DC offset, a lifted black",
              lambda x, k: x + k.amount, lambda u, k: u + k.amount, light=False, knobs={"amount": Knob(0.1, "", "what is added, 1 being full scale", -1, 1)}),
    Operation(27, "invert", "Turns every value over: opposite polarity, a negative",
              lambda x, k: -x, lambda u, k: 1 - u, light=False),
    Operation(28, "clip", "Cuts off what is over one level and under another",
              lambda x, k: signed(np.clip(unsigned(x), k.low, k.high)), lambda u, k: np.clip(u, k.low, k.high), light=False,
              knobs={"low": Knob(0.15, "", "the least, 0 being the lowest value there is", 0, 1), "high": Knob(0.85, "", "the most", 0, 1)}),
    Operation(29, "curve", "Replaces each value by a curve's: saturation, contrast",
              lambda x, k: signed(table(unsigned(x), k)), table, light=False, knobs={"curve": Knob("0,0.1,0.5,0.9,1", "", "the curve's points, evenly spaced")}),
    Operation(30, "soft-clip", "Bends the top toward a ceiling it never passes: warm peaks, rolled highlights",
              lambda x, k: rolled(x * ratio(k.drive), k.knee), lambda u, k: rolled(u * ratio(k.drive), k.knee),
              knobs={"knee": Knob(0.5, "", "the level the bend starts at", 0, 0.999), "drive": Knob(6, "dB", "a gain before it", -60, 60)}),
    Operation(31, "sum", "Adds a second input at its own gain, nothing held back",
              lambda x, k: ratio(k.first) * x + ratio(k.second) * k.other, lambda u, k: ratio(k.first) * u + ratio(k.second) * other_of(k), second=True,
              knobs={"first": Knob(0, "dB", "the gain of this input", -120, 60), "second": Knob(0, "dB", "the gain of the second", -120, 60)}),
    Operation(32, "mix", "Lays the second over this one at an opacity: dry and wet",
              lambda x, k: (1 - k.mix) * x + k.mix * k.other, lambda u, k: (1 - k.mix) * u + k.mix * other_of(k), second=True, knobs={"mix": MIX}),
    Operation(33, "crossfade", "Goes from this input to the second by a linear law or one of equal power",
              faded, faded, second=True, knobs={"mix": MIX, "law": Knob("power", "", "power, for two sounds unlike each other, or linear, for pictures and for sounds alike")}),
    Operation(34, "matte", "Multiplies by the second input as a control from 0 to 1",
              lambda x, k: x * np.clip(np.abs(k.other), 0, 1), lambda u, k: u * np.clip(luma(other_of(k)), 0, 1)[..., None], second=True),
    Operation(35, "matrix", "Makes each channel a weighted sum of them all: a swap, a fold to mono",
              matrixed, lambda u, k: np.moveaxis(matrixed(np.moveaxis(u, 2, 0), k), 0, 2),
              knobs={"matrix": Knob("swap", "", "swap, mono, or the numbers row by row, 4 for a sound and 9 for a picture")}),
    Operation(36, "width", "Scales what differs from the neutral part: stereo width, saturation",
              width_sound, width_picture, knobs={"width": Knob(0.5, "", "0 leaves the neutral alone, 1 changes nothing", 0, 16)}),
    Operation(37, "compress", "Presses what is over a threshold toward it by a ratio: a compressor, a highlight shoulder",
              compress_sound, compress_picture, knobs={"threshold": THRESHOLD, "ratio": RATIO, "attack": ATTACK, "release": RELEASE, "makeup": MAKEUP}),
    Operation(38, "gate", "Keeps only what is over a threshold: a noise gate, a luma key",
              gate_sound, lambda u, k: u * (luma(u) > ratio(k.threshold))[..., None], knobs={"threshold": THRESHOLD, "attack": ATTACK, "release": RELEASE}),
    Operation(39, "duck", "Turns this down where the second is strong: a sidechain, an inverted matte",
              duck_sound, duck_picture, second=True,
              knobs={"depth": Knob(0.75, "", "how far down it goes", 0, 1), "threshold": Knob(-40, "dB", "the key's level from which it acts", -120, -0.1), "attack": ATTACK, "release": RELEASE}),
    Operation(40, "lag", "Lets every value follow with a rise and a fall of its own: a slow fader, a light that lingers",
              lag_sound, frames=lag_frames, knobs={"rise": Knob(0.02, "s", "time constant going up; 90% is reached after 2.3 of them", 0, 60), "fall": Knob(0.18, "s", "time constant going down", 0, 60)}),
    Operation(41, "level-out", "Measures how loud or bright it is and moves the gain toward one target",
              level_sound, frames=level_frames,
              knobs={"target": Knob(-20, "dB", "the level a sound is brought to; a picture goes to middle gray", -60, 0), "up": Knob(0.8, "s", "how slowly it turns up", 0, 60),
                     "down": Knob(0.3, "s", "how slowly it turns down", 0, 60), "most": Knob(18, "dB", "the most it changes the gain", 0, 60)}),
    Operation(42, "parallel", "Blends a compressed copy back in under the untouched one",
              lambda x, k: x + k.mix * (compress_sound(x, k) - x), lambda u, k: u + k.mix * (compress_picture(u, k) - u),
              knobs={"mix": MIX, "threshold": Knob(-30, "dB", "the level from which the copy is pressed", -120, 24), "ratio": RATIO, "attack": ATTACK, "release": RELEASE, "makeup": Knob(12, "dB", "a gain on the copy", -60, 60)}),
    Operation(69, "send", "Sends what is over a threshold to an effect and adds it back: a reverb on the hits, a glow",
              send_sound, send_picture,
              knobs={"threshold": Knob(-6, "dB", "the level from which it is sent", -120, 24), "amount": Knob(0.6, "", "how much comes back", 0, 100),
                     "radius": Knob(18, "px", "the glow's blur, on the picture", 0.1, 400), "seconds": Knob(1.2, "s", "the tail, on the sound", 0.001, 30)}),
    Operation(76, "null", "Takes the second from this: what is left is what differs, its size on a sound kept with its sign",
              lambda x, k: x - k.other, lambda u, k: np.abs(u - other_of(k)), light=False, second=True),
    Operation(78, "code", "Codes it with losses and decodes it again: Opus, JPEG",
              coded_sound, coded_picture, light=False, knobs={"kbps": Knob(24, "kbit/s", "how much the sound may take", 6, 510), "quality": Knob(15, "", "how well the picture is kept", 1, 100)}),
]
"""Mappings on values, from 25 to 78, that can be run."""
