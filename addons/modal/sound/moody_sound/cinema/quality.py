# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What is measured of a finished sound, and what fails it.

Nobody who builds these can hear them, so the numbers have one task: to find
faults. They say nothing about whether a sound is good.

`measure` reads a sound, `RULES` holds every bound with its reason, and
`faults` names those a sound breaks. A family or a recipe states a bound of
its own (`bounds`) where its kind asks for it: a sub drop has no top, and a
whisper no weight.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from moody_sound.cinema import signal
from moody_sound.cinema.signal import RATE, dsp

BANDS = {"sub": (20, 60), "bass": (60, 150), "low": (150, 500), "mid": (500, 2000), "high": (2000, 6000), "air": (6000, 16000)}
"""The bands of a control track (`moody.control/1`), in hertz."""


@dataclass(frozen=True)
class Rule:
    """One bound: a measure, whether it is the least or the most, and why."""

    measure: str
    least: bool
    bound: float
    kinds: tuple[str, ...]
    """Which sounds it is for: `all`, `loop`, `once`, `attack`, `end`, `long` (over 6 s of bed), or `stereo`."""
    why: str

    @property
    def name(self) -> str:
        """What a family calls it to state its own bound."""
        return f"{'min' if self.least else 'max'}_{self.measure}"


RULES = (
    Rule("true_peak", False, -1.0, ("all",), "Over -1 dBTP a lossy file clips as it is decoded."),
    Rule("lufs", True, -32.0, ("all",), "Under -32 LUFS it has to be turned up so far that its own noise comes with it."),
    Rule("lufs", False, -9.0, ("all",), "Over -9 LUFS nothing of its front is left, and no room in a mix."),
    Rule("crest", True, 8.0, ("attack",), "A hit whose peak is less than 8 dB over its body has been pressed flat."),
    Rule("rise_ms", False, 60.0, ("attack",), "A hit that takes longer than 60 ms from a tenth to half of its height is late for the frame it lands on, which lasts 42."),
    Rule("sub_correlation", True, 0.9, ("all",), "Under 80 Hz both sides have to be one, or a cinema's sub and a phone take it out."),
    Rule("mono_loss", False, 3.0, ("all",), "More than 3 dB quieter in mono is a sound that leans on phase; a mono phone loses it."),
    Rule("mid_share", True, -22.0, ("all",), "With 500 to 2000 Hz more than 22 dB under the whole, a laptop plays nothing of it."),
    Rule("harsh", False, 3.0, ("all",), "With 2 to 6 kHz more than 3 dB over 500 Hz to 2 kHz it bites, and hides speech."),
    Rule("brittle", False, 0.0, ("all",), "With more over 6 kHz than in the middle it is hiss."),
    Rule("width", True, 0.015, ("stereo",), "With less than 1.5% of its power in the difference of the sides it is a mono sound in a stereo file."),
    Rule("width_low", False, 0.3, ("all",), "With more than 30% of 150 to 500 Hz in the difference of the sides its body stands nowhere, and turns hollow in mono."),
    Rule("hiss", False, -50.0, ("once",), "Over 6 kHz its quietest tenth has to lie 50 dB under the loudest moment, or a silence after it is not silent."),
    Rule("dc", False, -60.0, ("all",), "A constant offset takes up peak and clicks at a cut."),
    Rule("edge", False, -50.0, ("once",), "A first or last sample less than 50 dB under the peak is a click."),
    Rule("clicks", False, 0.0, ("all",), "One sample that jumps 30 times as far as those around it is a fault of editing."),
    Rule("end_level", False, -42.0, ("once",), "A tail cut off less than 42 dB under the loudest moment is heard to stop."),
    Rule("seam", False, 3.0, ("loop",), "Where a loop goes round, its level in a band may step as it does elsewhere, and not 3 dB more."),
    Rule("movement", True, 1.2, ("long",), "A bed whose bands hold their level within 1.2 dB from second to second is a held organ key."),
    Rule("partials", False, 0.8, ("all",), "With over 80% of what is above 120 Hz in its three strongest partials it is a bare oscillator."),
    Rule("climb", True, 6.0, ("end",), "A rise that ends less than 6 dB louder than its first third does not pull."),
    Rule("brightens", True, 0.1, ("end",), "A rise that does not get brighter is a fade."),
)  # fmt: skip


def _bands(sound: np.ndarray) -> dict[str, float]:
    """The power in each band, the sides' together, as a share of the whole between 20 Hz and 16 kHz."""
    size = dsp.fft_size(sound.shape[1])
    power = (np.abs(np.fft.rfft(sound, size)) ** 2).sum(axis=0)
    f = np.fft.rfftfreq(size, 1 / RATE)
    found = {name: float(power[(f >= low) & (f < high)].sum()) for name, (low, high) in BANDS.items()}
    total = sum(found.values()) + 1e-20
    return {name: value / total for name, value in found.items()}


def widths(sound: np.ndarray) -> dict[str, float]:
    """The share of each band's power that is in the difference of the sides: 0 is mono, a half two sides with nothing in common."""
    middle = np.stack([sound[0] + sound[1], sound[0] - sound[1]])
    size = dsp.fft_size(sound.shape[1])
    power = np.abs(np.fft.rfft(middle, size)) ** 2
    f = np.fft.rfftfreq(size, 1 / RATE)
    found = {}
    for name, (low, high) in BANDS.items():
        held = power[:, (f >= low) & (f < high)].sum(axis=1)
        found[name] = float(held[1] / (held.sum() + 1e-20))
    return found


def _hiss(power: np.ndarray, f: np.ndarray) -> float:
    """How far what is over 6 kHz in the quietest tenth of a sound lies under its loudest moment, in decibels."""
    tops = power[:, f >= 6000].sum(axis=1)
    return _db(float(np.percentile(tops, 10)) / (float(power.sum(axis=1).max()) + 1e-20))


def again(sound: np.ndarray, lands: float) -> list[float]:
    """The seconds after its landing at which a sound strikes again, a roll as its first stroke only.

    A stroke is a band that rises by 6 dB within 40 ms to less than 18 dB
    under the loudest moment, so that an echo and a tail are none.
    """
    hop = RATE // 100
    mono = sound[:, : sound.shape[1] // hop * hop].mean(axis=0)
    spectrum, f = np.fft.rfft(mono), np.fft.rfftfreq(len(mono), 1 / RATE)
    rows = []
    for low, high in ((20, 150), (150, 800), (800, 4000), (4000, 14000)):
        band = np.fft.irfft(np.where((f >= low) & (f < high), spectrum, 0), len(mono))
        rows.append(np.convolve(np.square(band).reshape(-1, hop).mean(axis=1), np.ones(3) / 3, "same"))
    levels = 10 * np.log10(np.stack(rows) + 1e-10)
    top, found = float(levels.max()), []
    for frame in range(round((lands + 0.25) * 100), levels.shape[1] - 6):
        height = levels[:, frame : frame + 4].max(axis=1)
        if ((height - np.median(levels[:, max(0, frame - 10) : frame], axis=1) > 6) & (height > top - 18)).any() and (not found or frame - found[-1] > 25):
            found.append(frame)
    return [round(frame / 100 + 0.02 - lands, 1) for frame in found]


def _db(power: float) -> float:
    return float(10 * np.log10(max(power, 1e-12)))


def spectra(sound: np.ndarray, size: int = 4096, hop: int = 1024) -> tuple[np.ndarray, np.ndarray]:
    """The power spectrum of the sides together at each hop, and the frequencies."""
    padded = np.pad(sound, ((0, 0), (0, size)))
    frames = np.lib.stride_tricks.sliding_window_view(padded, size, axis=1)[:, ::hop] * np.hanning(size).astype(np.float32)
    return (np.abs(np.fft.rfft(frames, axis=2)) ** 2).sum(axis=0), np.fft.rfftfreq(size, 1 / RATE)


def _rise(sound: np.ndarray, lands: float) -> float:
    """The milliseconds an attack takes from a tenth of its step to half of it, over what sounded before."""
    span, before = RATE // 1000, 80
    start = round(lands * RATE) - before * span
    piece = np.pad(np.abs(sound[:, max(0, start) : round((lands + 0.15) * RATE)]).max(axis=0), (max(0, -start), 0))
    steps = np.maximum.reduceat(piece, np.arange(0, len(piece), span))
    floor = float(np.median(steps[: before // 2]))
    height = steps.max() - floor
    top = int(np.argmax(steps >= floor + 0.5 * height))
    under = np.flatnonzero(steps[: top + 1] < floor + 0.1 * height)
    return float(top - (under[-1] if len(under) else 0))


def _clicks(sound: np.ndarray) -> int:
    """How many samples jump far out of what is around them, where nothing is struck."""
    rough = np.abs(np.diff(sound, 2, axis=1)).max(axis=0)
    span = 64
    rows = rough[: len(rough) // span * span].reshape(-1, span)
    tops, middles = rows.max(axis=1), np.median(rows, axis=1) + 1e-6
    around = np.maximum.reduce([np.roll(tops, shift) for shift in (-3, -2, 2, 3)])
    return int(((tops > 30 * middles) & (tops > 30 * around) & (tops > 0.002)).sum())


def _seam(sound: np.ndarray) -> float:
    """How much more the bands jump where a loop goes round than they do within it, in decibels."""
    turned = np.roll(sound, sound.shape[1] // 2, axis=1)
    power, f = spectra(turned)
    power = power[: (sound.shape[1] - 4096) // 1024]
    rows = np.stack([10 * np.log10(power[:, (f >= low) & (f < high)].sum(axis=1) + 1e-6) for low, high in list(BANDS.values())[1:]])
    jumps = np.abs(rows[:, 4:] - rows[:, :-4])
    middle = jumps.shape[1] // 2
    usual = np.delete(jumps, slice(middle - 4, middle + 4), axis=1).max(axis=1)
    return float((jumps[:, middle - 4 : middle + 4].max(axis=1) - usual).max())


def _movement(power: np.ndarray, f: np.ndarray) -> float:
    """How much the level of the bands that are heard changes from second to second, in decibels."""
    step = RATE // 1024 // 2
    rows = np.stack([power[:, (f >= low) & (f < high)].sum(axis=1) for low, high in BANDS.values()])
    count = rows.shape[1] // step
    if count < 4:
        return 99.0
    slow = 10 * np.log10(rows[:, : count * step].reshape(len(rows), count, step).mean(axis=2) + 1e-12)
    heard = slow.mean(axis=1) > slow.mean(axis=1).max() - 30
    return float(np.std(slow[heard][:, 1:-1], axis=1).max())


def _partials(power: np.ndarray, f: np.ndarray) -> float:
    """The share of what is above 120 Hz that its three strongest partials hold."""
    whole = power.sum(axis=0)
    whole = np.where(f >= 120, whole, 0)
    total, rest = whole.sum() + 1e-20, whole.copy()
    held = 0.0
    for _ in range(3):
        place = int(np.argmax(rest))
        low, high = max(0, place - 3), place + 4
        held += rest[low:high].sum()
        rest[low:high] = 0
    return float(held / total)


def _center(power: np.ndarray, f: np.ndarray) -> float:
    """The middle of a spectrum in octaves over 1 Hz."""
    heard = (f >= 40) & (f <= 16000)
    return float((power[heard] * np.log2(f[heard])).sum() / (power[heard].sum() + 1e-20))


def measure(sound: np.ndarray, lands: float, kind: str, loop: bool) -> dict[str, float]:
    """Every measure of a sound; `kind` is how it lands, and `lands` the second of it that does."""
    bands = _bands(sound)
    levels = {name: _db(share) for name, share in bands.items()}
    middle, side = (sound[0] + sound[1]) / 2, (sound[0] - sound[1]) / 2
    lows = dsp.filtered(sound, dsp.low_pass(80, 4)).astype(np.float64)
    peak = float(signal.db(dsp.true_peaks(sound).max()))
    loud = dsp.loudness(sound) if sound.shape[1] > 0.4 * RATE else None
    mono = dsp.loudness(np.stack([middle, middle])) if loud is not None else None
    power, f = spectra(sound)
    ends = np.abs(np.concatenate([sound[:, :2], sound[:, -2:]], axis=1)).max()
    span = RATE // 10
    last = sound[:, -2 * span : -span] if sound.shape[1] > 3 * span else sound
    top = signal.loudest(sound, 0.1)[0]
    upper = dsp.filtered(np.stack([middle, side]), dsp.high_pass(200, 2))
    wide = float((upper[1] ** 2).mean() / ((upper**2).mean(axis=1).sum() + 1e-20))
    found = {
        "seconds": sound.shape[1] / RATE, "lands": lands, "lufs": float(loud if loud is not None else -70), "true_peak": peak,
        "crest": peak - signal.loudest(sound, 0.4)[0], "sub_share": bands["sub"],
        "sub_correlation": float((lows[0] * lows[1]).sum() / (np.sqrt((lows[0] ** 2).sum() * (lows[1] ** 2).sum()) + 1e-12)) if (lows**2).mean() > 0.003 * (sound**2).mean() else 1.0,
        "mono_loss": float(loud - mono) if loud is not None and mono is not None else 0.0, "mid_share": levels["mid"],
        "harsh": levels["high"] - levels["mid"], "brittle": levels["air"] - levels["mid"], "width": wide, "center": 2 ** _center(power.sum(axis=0), f),
        "dc": _db(float(np.abs(sound.mean(axis=1)).max()) ** 2), "edge": _db(float(ends) ** 2) - peak, "clicks": float(_clicks(sound)),
        "end_level": _db(float((last**2).mean())) - top, "movement": _movement(power, f), "partials": _partials(power, f),
        "hiss": _hiss(power, f),
    }  # fmt: skip
    found |= {f"{name}_db": level for name, level in levels.items()} | {f"width_{name}": share for name, share in widths(sound).items()}
    if kind == "attack":
        found["rise_ms"] = _rise(sound, lands)
    if kind == "end":
        cut = max(3, int(lands * RATE / 1024))
        early, late = power[: cut // 3], power[cut * 4 // 5 : cut]
        found["climb"] = _db(float(late.sum(axis=1).mean())) - _db(float(early.sum(axis=1).mean()))
        found["brightens"] = _center(late.sum(axis=0), f) - _center(early.sum(axis=0), f)
    if loop:
        found["seam"] = _seam(sound)
    return {name: round(value, 3) for name, value in found.items()}


def kinds(kind: str, loop: bool, seconds: float, mono: bool = False) -> set[str]:
    """Which rules a sound answers to."""
    found = {"all", kind, "loop" if loop else "once"}
    if seconds > 6 and (loop or kind == "start"):
        found.add("long")
    return found if mono else found | {"stereo"}


def faults(measured: dict[str, float], kind: str, loop: bool, own: dict[str, Any] | None = None) -> list[str]:
    """The rules a sound breaks, each with its number, its bound, and its reason."""
    held = kinds(kind, loop, measured["seconds"])
    found = []
    for rule in RULES:
        if rule.measure not in measured or not held & set(rule.kinds):
            continue
        bound = float((own or {}).get(rule.name, rule.bound))
        value = measured[rule.measure]
        if value < bound if rule.least else value > bound:
            found.append(f"{rule.measure} {value:g} is {'under' if rule.least else 'over'} {bound:g}: {rule.why}")
    return found
