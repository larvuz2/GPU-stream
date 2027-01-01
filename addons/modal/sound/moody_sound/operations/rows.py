# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Operations along a row of pixels or a run of samples: sampling, waves, filters, and the spectrum.

A side with no docstring is what its entry in `OPERATIONS` says it is.
"""

from __future__ import annotations

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.operations.core import (
    Asked,
    Knob,
    Operation,
    convolved,
    gaussian,
    low_pass,
    luma,
    ratio,
    read_at,
    row_filtered,
    shifted,
    signed,
    unsigned,
)

WAVES = ("sine", "triangle", "square", "saw")
TABLE = 2048
"""Entries in a wavetable."""


def across(picture: np.ndarray, angle: float = 0.0) -> np.ndarray:
    """How many pixels along the direction `angle` each pixel is, from the left at 0 degrees, as a plane."""
    turn = np.deg2rad(angle)
    down, along = np.mgrid[: picture.shape[0], : picture.shape[1]]
    return along * np.cos(turn) + down * np.sin(turn)


def painted(wave: np.ndarray) -> np.ndarray:
    """A plane of signed values as a gray picture."""
    return np.repeat(unsigned(wave)[..., None], 3, axis=2).astype(np.float32)


def resized(picture: np.ndarray, every: int) -> np.ndarray:
    """Every so many pixels of a picture, both ways."""
    return picture[::every, ::every]


def decimate_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    k.made_rate = k.rate / int(k.every)
    return x[:, :: int(k.every)]


def resample_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    every = int(k.every)
    k.made_rate = k.rate / every
    kernel = low_pass(0.45 / every, 32 * every + 1)
    return convolved(x, kernel, len(kernel) // 2)[:, ::every]


def resample_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    every = int(k.every)
    kernel = low_pass(0.45 / every, 32 * every + 1)
    return resized(row_filtered(u, kernel, len(kernel) // 2, down=True), every)


def hold_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return x[:, np.arange(x.shape[1]) // int(k.every) * int(k.every)]


def hold_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    every = int(k.every)
    return u[np.arange(u.shape[0]) // every * every][:, np.arange(u.shape[1]) // every * every]


def oversample_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    finer, size = int(k.finer), x.shape[1]
    spectrum = np.fft.rfft(x)
    fine = np.fft.irfft(spectrum, size * finer) * finer
    bent = np.clip(fine * ratio(k.drive), -1, 1)
    return np.fft.irfft(np.fft.rfft(bent)[:, : size // 2 + 1], size) / finer


def oversample_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    import cv2

    finer, (height, width) = int(k.finer), u.shape[:2]
    fine = cv2.resize(u, (width * finer, height * finer), interpolation=cv2.INTER_CUBIC) if finer > 1 else u
    bent = unsigned(np.clip(signed(fine) * ratio(k.drive), -1, 1)).astype(np.float32)
    return cv2.resize(bent, (width, height), interpolation=cv2.INTER_AREA) if finer > 1 else bent


def quantized(u: np.ndarray, bits: float) -> np.ndarray:
    """Values on 0 to 1 at so many bits."""
    most = 2 ** int(bits) - 1
    return np.floor(np.clip(u, 0, 1) * most + 0.5) / most


def dithered(u: np.ndarray, k: Asked) -> np.ndarray:
    """Quantized after noise of a triangular spread, one code to each side, the same every time."""
    most = 2 ** int(k.bits) - 1
    random = np.random.default_rng(7 + k.index)
    return quantized(u + (random.random(u.shape) - random.random(u.shape)) / most, k.bits)


def wave_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    at = np.arange(x.shape[1]) / (k.period * k.step) + k.phase
    return np.broadcast_to(k.amount * np.cos(2 * np.pi * at), x.shape)


def wave_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    return painted(k.amount * np.cos(2 * np.pi * (across(u, k.angle) / k.period + k.phase)))


def added(at: np.ndarray, k: Asked) -> np.ndarray:
    """A sum of harmonics, each as loud as its number is small, signed until the last, at most `amount`."""
    weights = [1 / part for part in range(1, int(k.parts) + 1)]
    return k.amount / sum(weights) * sum(weight * np.cos(2 * np.pi * part * at) for part, weight in enumerate(weights, 1))


def table_of(shape: str) -> np.ndarray:
    """One cycle of a named wave."""
    at = np.arange(TABLE) / TABLE
    made = {"sine": np.sin(2 * np.pi * at), "triangle": 1 - 4 * np.abs((at + 0.25) % 1 - 0.5), "square": np.sign(0.5 - at - 1e-9), "saw": 2 * ((at + 0.5) % 1) - 1}
    if shape not in made:
        raise Wrong(f"--shape is one of {', '.join(WAVES)}, not {shape}")
    return made[shape]


def looked_up(at: np.ndarray, k: Asked) -> np.ndarray:
    """A wavetable read at a phase in cycles, straight between two entries, its end joined to its start."""
    return k.amount * np.interp((at % 1) * TABLE, np.arange(TABLE), table_of(k.shape), period=TABLE)


def wobble_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    at = np.arange(x.shape[1])
    return read_at(x, at + k.reach * k.step * np.sin(2 * np.pi * at / (k.period * k.step)))


def wobble_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    import cv2

    down, along = np.mgrid[: u.shape[0], : u.shape[1]].astype(np.float32)
    moved = along + k.reach * np.sin(2 * np.pi * (down if k.angle else along) / k.period)
    return cv2.remap(u, moved.astype(np.float32), down, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def ring_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return x * np.cos(2 * np.pi * np.arange(x.shape[1]) / (k.period * k.step))


def ring_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    return unsigned(signed(u) * np.cos(2 * np.pi * across(u, k.angle) / k.period)[..., None])


def reverb_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    size = max(1, round(k.seconds * k.rate))
    tail = np.random.default_rng(7).standard_normal(size) * 10 ** (-3 * np.arange(size) / size)
    return convolved(x, tail / np.sqrt(np.sum(tail**2)))


def spread_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    import cv2

    reach = int(np.ceil(k.radius))
    down, along = np.mgrid[-reach : reach + 1, -reach : reach + 1]
    disc = np.clip(k.radius + 0.5 - np.hypot(down, along), 0, 1).astype(np.float32)
    return cv2.filter2D(u, cv2.CV_32F, disc / disc.sum(), borderType=cv2.BORDER_REPLICATE)


def box(size: int) -> np.ndarray:
    """A kernel of equal weights."""
    return np.full(max(1, size), 1 / max(1, size))


def average_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return convolved(x, box(k.span("size")))


def average_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    return row_filtered(u, box(k.span("size")), k.span("size") // 2, down=True)


def blurred_sound(x: np.ndarray, sigma: float) -> np.ndarray:
    kernel = gaussian(sigma)
    return convolved(x, kernel, len(kernel) // 2)


def blurred_picture(u: np.ndarray, sigma: float) -> np.ndarray:
    kernel = gaussian(sigma)
    return row_filtered(u, kernel, len(kernel) // 2, down=True)


def edge_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    return unsigned(k.amount * (u - np.concatenate([u[:, :1], u[:, :-1]], axis=1)))


def bands_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    fine, coarse = blurred_sound(x, k.radius * k.step), blurred_sound(x, 4 * k.radius * k.step)
    return ratio(k.fine) * (x - fine) + ratio(k.middle) * (fine - coarse) + ratio(k.coarse) * coarse


def bands_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    fine, coarse = blurred_picture(u, k.radius), blurred_picture(u, 4 * k.radius)
    return ratio(k.fine) * (u - fine) + ratio(k.middle) * (fine - coarse) + ratio(k.coarse) * coarse


def charted(height: np.ndarray) -> np.ndarray:
    """A row of heights from 0 to 1 as a picture of white bars on black, 320 pixels tall."""
    return np.repeat((np.arange(320)[::-1, None] / 320 < height[None, :]).astype(np.float32)[..., None], 3, axis=2)


def spectrum_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    size = 1 << int(np.log2(max(2, x.shape[1])))
    power = np.abs(np.fft.rfft(x.mean(axis=0)[:size] * np.hanning(size))) / (size / 4)
    edges = np.geomspace(20, k.rate / 2, 961) / k.rate * size
    columns = [power[int(low) : max(int(high), int(low) + 1)].max() for low, high in zip(edges, edges[1:], strict=False)]
    return charted(np.clip(1 + 20 * np.log10(np.maximum(columns, 1e-9)) / k.floor, 0, 1))


def spectrum_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    plane = luma(u)
    power = np.abs(np.fft.fftshift(np.fft.fft2(plane - plane.mean()))) / (plane.size / 2)
    return np.repeat(np.clip(1 + 20 * np.log10(np.maximum(power, 1e-9)) / k.floor, 0, 1)[..., None], 3, axis=2)


def comb_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    return 0.5 * (x + shifted(x, k.span("offset")))


def notch_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    at = np.fft.rfftfreq(x.shape[1])
    wanted, width = 1 / (k.period * k.step), k.width / (k.period * k.step)
    return np.fft.irfft(np.fft.rfft(x) * (1 - np.exp(-0.5 * ((at - wanted) / width) ** 2)), x.shape[1])


def notch_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    turn, width = np.deg2rad(k.angle), k.width / k.period
    down, along = np.fft.fftfreq(u.shape[0])[:, None], np.fft.fftfreq(u.shape[1])[None, :]
    fall = sum(np.exp(-0.5 * (np.hypot(along - side * np.cos(turn) / k.period, down - side * np.sin(turn) / k.period) / width) ** 2) for side in (1, -1))
    return np.fft.ifft2(np.fft.fft2(u, axes=(0, 1)) * np.clip(1 - fall, 0, 1)[..., None], axes=(0, 1)).real.astype(np.float32)


def undone(measured: np.ndarray, blur: np.ndarray, floor: float) -> np.ndarray:
    """A spectrum with a filter's taken out of it, held back where the filter left nothing."""
    return measured * np.conj(blur) / (np.abs(blur) ** 2 + floor)


def unblur_sound(x: np.ndarray, k: Asked) -> np.ndarray:
    kernel = gaussian(k.radius * k.step)
    row = np.zeros(x.shape[1])
    row[: len(kernel)] = kernel[: len(row)]
    return np.fft.irfft(undone(np.fft.rfft(x), np.fft.rfft(np.roll(row, -(len(kernel) // 2))), k.floor), x.shape[1])


def unblur_picture(u: np.ndarray, k: Asked) -> np.ndarray:
    def gain(size: int) -> np.ndarray:
        return np.exp(-2 * (np.pi * k.radius * np.fft.fftfreq(size)) ** 2)

    edge = int(np.ceil(6 * k.radius))
    framed = np.pad(u, ((edge, edge), (edge, edge), (0, 0)), mode="edge")
    blur = np.outer(gain(framed.shape[0]), gain(framed.shape[1]))[..., None]
    made = np.fft.ifft2(undone(np.fft.fft2(framed, axes=(0, 1)), blur, k.floor), axes=(0, 1)).real
    return made[edge:-edge, edge:-edge].astype(np.float32)


PERIOD = Knob(16, "px", "how long one cycle is", 1e-3)
ANGLE = Knob(0, "degrees", "the direction the wave runs, on the picture", -360, 360)
AMOUNT = Knob(1, "", "how strong it is, 1 reaching full scale", 0, 100)
EVERY = Knob(4, "", "one kept in so many", 1, 4096)
BITS = Knob(3, "bits", "how fine the values are", 1, 16)
RADIUS = Knob(3, "px", "the standard deviation of the blur", 0.05, 4096)

OPERATIONS = [
    Operation(1, "decimate", "Keeps one sample or pixel in so many, unfiltered, so fine detail folds into false tones and stripes",
              decimate_sound, lambda u, k: resized(u, int(k.every)), knobs={"every": EVERY}),
    Operation(2, "resample", "Filters to the coarser grid first, then keeps one in so many, so nothing folds",
              resample_sound, resample_picture, knobs={"every": EVERY}),
    Operation(3, "hold", "Holds each value kept until the next: a stepped tone, a mosaic",
              hold_sound, hold_picture, light=False, knobs={"every": EVERY}),
    Operation(4, "oversample", "Clips on a finer grid and filters back, so a hard edge makes less false detail",
              oversample_sound, oversample_picture, light=False,
              knobs={"finer": Knob(4, "", "how many times finer the grid is; 1 is none", 1, 16), "drive": Knob(18, "dB", "how hard it is driven into the clip", -60, 60)}),
    Operation(5, "quantize", "Rounds every value to so many bits: crushed sound, posterized color",
              lambda x, k: signed(quantized(unsigned(x), k.bits)), lambda u, k: quantized(u, k.bits), light=False, knobs={"bits": BITS}),
    Operation(6, "dither", "Adds a little noise before rounding, which trades steps and bands for even noise",
              lambda x, k: signed(dithered(unsigned(x), k)), dithered, light=False, knobs={"bits": BITS}),
    Operation(7, "sine", "Draws a sine in place of what is there: a tone, a set of bands",
              wave_sound, wave_picture, light=False, knobs={"period": PERIOD, "phase": Knob(0, "cycles", "where the cycle starts"), "angle": ANGLE, "amount": AMOUNT}),
    Operation(8, "harmonics", "Adds harmonics of one wave, each weaker than the last, signed until the sum is whole",
              lambda x, k: np.broadcast_to(added(np.arange(x.shape[1]) / (k.period * k.step), k), x.shape), lambda u, k: painted(added(across(u, k.angle) / k.period, k)),
              light=False, knobs={"period": Knob(64, "px", "how long the lowest wave is", 1e-3), "parts": Knob(6, "", "how many harmonics", 1, 64), "angle": ANGLE, "amount": AMOUNT}),
    Operation(9, "wavetable", "Reads one cycle of a stored shape over and over: a tone, a repeating ramp",
              lambda x, k: np.broadcast_to(looked_up(np.arange(x.shape[1]) / (k.period * k.step), k), x.shape), lambda u, k: painted(looked_up(across(u, k.angle) / k.period, k)),
              light=False, knobs={"period": PERIOD, "shape": Knob("saw", "", f"the cycle: {', '.join(WAVES)}"), "angle": ANGLE, "amount": AMOUNT}),
    Operation(10, "wobble", "Moves where each point is read back and forth: vibrato, wavy lines",
              wobble_sound, wobble_picture,
              knobs={"reach": Knob(6, "px", "how far it moves each way", 0), "period": Knob(64, "px", "how long one sway is", 1e-3), "angle": Knob(90, "", "0 sways along the row it moves, anything else from row to row")}),
    Operation(11, "ring", "Multiplies by a wave: each pitch or stripe becomes its sum and difference with it",
              ring_sound, ring_picture, light=False, knobs={"period": PERIOD, "angle": ANGLE}),
    Operation(13, "convolve", "Gives every point a copy of one response: a room's tail, a lens's disc",
              reverb_sound, spread_picture, knobs={"radius": Knob(8, "px", "the lens's disc, on the picture", 0.1, 400), "seconds": Knob(1.5, "s", "until the room's tail is 60 dB down, on the sound", 0.001, 30)}),
    Operation(14, "average", "Averages a run of neighbors: a box blur",
              average_sound, average_picture, knobs={"size": Knob(9, "px", "how many are averaged", 1, 4096)}),
    Operation(15, "soften", "Takes the fast changes away with a Gaussian: a dull tone, a soft picture",
              lambda x, k: blurred_sound(x, k.radius * k.step), lambda u, k: blurred_picture(u, k.radius), knobs={"radius": RADIUS}),
    Operation(16, "edge", "Keeps only the change from one value to the next, rising and falling told apart by sign",
              lambda x, k: k.amount * (x - shifted(x, 1)), edge_picture, light=False, knobs={"amount": AMOUNT}),
    Operation(17, "sharpen", "Adds back what a blur takes away: brighter highs, crisper edges",
              lambda x, k: x + k.amount * (x - blurred_sound(x, k.radius * k.step)), lambda u, k: u + k.amount * (u - blurred_picture(u, k.radius)),
              knobs={"radius": RADIUS, "amount": AMOUNT}),
    Operation(18, "bands", "Splits into fine, middle, and coarse, levels each, and adds them up again",
              bands_sound, bands_picture, light=False,
              knobs={"fine": Knob(6, "dB", "the level of the fastest changes"), "middle": Knob(0, "dB", "the level between"), "coarse": Knob(0, "dB", "the level of the slow ones"), "radius": RADIUS}),
    Operation(19, "spectrum", "Draws how much of each frequency there is; both sides write a picture",
              spectrum_sound, spectrum_picture, light=False, knobs={"floor": Knob(80, "dB", "how far down black is", 6, 200)}),
    Operation(20, "shift", "Moves everything along by one distance: a delay, a slide",
              lambda x, k: shifted(x, k.span("offset")), lambda u, k: np.roll(u, k.span("offset"), axis=1), knobs={"offset": Knob(32, "px", "how far", 0)}),
    Operation(21, "comb", "Averages with a copy moved along: a wave twice as long as the move vanishes",
              comb_sound, lambda u, k: 0.5 * (u + np.roll(u, k.span("offset"), axis=1)), knobs={"offset": Knob(8, "px", "how far the copy is moved", 0)}),
    Operation(22, "notch", "Takes one frequency out and leaves the rest: a hum, scan lines",
              notch_sound, notch_picture, light=False,
              knobs={"period": PERIOD, "width": Knob(0.05, "", "how wide the cut is, as a share of its frequency", 1e-4, 2), "angle": ANGLE}),
    Operation(24, "unblur", "Takes a known blur back out, held back where it left nothing to find",
              unblur_sound, unblur_picture, knobs={"radius": RADIUS, "floor": Knob(0.001, "", "how much it is held back; less is sharper and noisier", 1e-9, 1)}),
]
"""Mappings 1 to 24 that can be run."""

