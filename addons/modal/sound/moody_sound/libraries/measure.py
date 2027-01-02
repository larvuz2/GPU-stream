# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What is said of a sound in numbers, and the words the numbers stand for.

`describe` measures one note: how long it takes to arrive, how bright it is,
how much of it is under 80 Hz, how much it moves while it is held, whether it
stays or dies away, how noisy and how wide it is, and how long it rings after
the key is let go. `words` says the same in the words a search is made in.
"""

from __future__ import annotations

from typing import Any

import numpy as np

RATE = 48000
HOP = 480
"""The samples between two readings: 10 ms."""
SUB = 80.0
"""The frequency under which a sound is felt more than heard."""


def decibels(amplitude: float | np.ndarray) -> Any:
    """Amplitude in decibels, silence as -120."""
    return 20 * np.log10(np.maximum(amplitude, 1e-6))


def level(sound: np.ndarray) -> float:
    """A sound's average power in dBFS."""
    return float(decibels(np.sqrt(np.mean(np.square(sound, dtype=np.float64))))) if sound.size else -120.0


def peak(sound: np.ndarray) -> float:
    """A sound's largest sample in dBFS."""
    return float(decibels(np.abs(sound).max())) if sound.size else -120.0


def said(sound: np.ndarray, rate: int = RATE) -> str:
    """A sound's length, level, and peak in one line."""
    return f"{sound.shape[1] / rate:.2f} s, RMS {level(sound):.1f} dBFS, peak {peak(sound):.1f} dBFS"


def describe(sound: np.ndarray, held: float, rate: int = RATE) -> dict[str, float] | None:
    """One note's measures, `held` being the seconds its key was down; nothing for silence."""
    mono = np.asarray(sound, dtype=np.float64).mean(axis=0)
    size = 2 * HOP
    frames = max(1, (len(mono) - size) // HOP + 1)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(mono, (0, size)), size)[::HOP][:frames]
    rms = np.sqrt(np.mean(np.square(windows), axis=1))
    most = float(rms.max())
    if most < 3e-4:
        return None
    off = min(frames - 1, int(held * rate / HOP))
    arrived = int(np.argmax(rms[: off + 1] >= 0.8 * rms[: off + 1].max()))
    end = max(1, off - 5)
    last = float(np.median(rms[max(0, end - 20) : end + 1]))
    tail = rms[off:]
    under = np.nonzero(tail < most * 10 ** (-40 / 20))[0]
    long = 4096
    spans = np.lib.stride_tricks.sliding_window_view(np.pad(mono, (0, long)), long)[::1024][: max(1, int(held * rate) // 1024)]
    power = np.abs(np.fft.rfft(spans * np.hanning(long), axis=1)) ** 2
    hertz = np.fft.rfftfreq(long, 1 / rate)
    whole = power.sum(axis=0)
    audible = (hertz >= 20) & (hertz <= 16000)
    total = whole[audible].sum() + 1e-20
    centers = (power[:, audible] * np.log2(np.maximum(hertz[audible], 1))).sum(axis=1) / (power[:, audible].sum(axis=1) + 1e-20)
    heard = power.sum(axis=1) > power.sum(axis=1).max() * 1e-3
    steady = decibels(rms[arrived : max(arrived + 2, end)])
    drift = np.polyval(np.polyfit(np.arange(len(steady)), steady, 1), np.arange(len(steady)))
    band = (hertz >= 100) & (hertz <= 10000)
    side = np.asarray(sound[0] - sound[-1], dtype=np.float64) / 2
    energy = float(np.mean(np.square(mono)))
    return {
        "attack": round(arrived * HOP / rate, 3),
        "bright": round(float(2 ** ((whole[audible] * np.log2(hertz[audible])).sum() / total)), 0),
        "sub": round(float(whole[(hertz >= 20) & (hertz < SUB)].sum() / total), 3),
        "moves": round(float(np.std(steady - drift) + 3 * (np.std(centers[heard]) if heard.sum() > 2 else 0)), 2),
        "stays": round(float(decibels(last) - decibels(most)), 1),
        "noise": round(float(np.exp(np.mean(np.log(whole[band] + 1e-12))) / (np.mean(whole[band]) + 1e-12)), 3),
        "wide": round(float(np.mean(np.square(side)) / (np.mean(np.square(side)) + energy + 1e-20)), 3),
        "rings": round(float((under[0] if len(under) else len(tail)) * HOP / rate), 2),
        "level": round(level(sound), 1),
    }


WORDS: dict[str, Any] = {
    "dark": lambda m: m["bright"] < 420,
    "warm": lambda m: 250 < m["bright"] < 800 and m["noise"] < 0.02,
    "bright": lambda m: m["bright"] > 1500,
    "sub": lambda m: m["sub"] > 0.2,
    "slow": lambda m: m["attack"] >= 0.35,
    "fast": lambda m: m["attack"] <= 0.06,
    "moving": lambda m: m["moves"] > 2.5,
    "still": lambda m: m["moves"] < 0.8,
    "held": lambda m: m["stays"] > -9,
    "dying": lambda m: m["stays"] < -20,
    "noisy": lambda m: m["noise"] > 0.1,
    "pure": lambda m: m["noise"] < 0.0005,
    "wide": lambda m: m["wide"] > 0.15,
    "mono": lambda m: m["wide"] < 0.002,
    "ringing": lambda m: m["rings"] > 1.2,
    "short": lambda m: m["rings"] < 0.15 and m["stays"] < -20,
}
"""The words a measured note earns, each with its test."""


def words(measures: dict[str, float]) -> list[str]:
    """The words for a note's measures."""
    return [word for word, test in WORDS.items() if test(measures)]
