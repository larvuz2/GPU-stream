# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The analyzer: turns finished sound into a control track, as the browser's twin does.

One written definition binds both, the docblock of
`moody/web/src/soundmap/analyzer.ts`: the frames, the windows, the spectra,
the curves the hits are picked from, and the search for the pulse. The names
here follow its sections. `test_twin.py` runs both over the recipes of
`soundmap/fixtures` and holds them to the agreement it states.

Nothing is resampled: a sound is measured at the rate it has. A mono sound is
its one channel twice, and of more than two channels the first two are read.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from moody_sound.control import (
    BANDS,
    RATE,
    Control,
    Event,
    Part,
    Spectrum,
    Tempo,
    perceptual,
)

CHUNK = 256
"""Windows transformed at once."""
LONG_BANDS = ("sub", "bass", "low")
"""The bands read from the long window; the others are read from the short one."""
SPLIT_HZ = 500.0
WHITE_FLATNESS = 0.5615
"""The flatness one window of full-scale white noise reads as."""
SPECTRUM_LOW, SPECTRUM_HIGH, SPECTRUM_BANDS = 40.0, 16000.0, 32
ONSET_BANDS = 24
RUNS = {"all": (0, 24), "low": (0, 6), "body": (7, 10), "crack": (16, 21), "top": (21, 24)}
"""The bands each of the onset detector's curves averages: the first, and the one after the last."""
LAG = 2
"""How many hops back a hop is compared with."""
RISES = {"onset": 0.035, "kick": 0.15, "snare": 0.2, "hat": 0.08}
SNARE_OVER_LOW = 0.3
"""How much a snare has in its body and its top, against its lows; a kick with a hard beater has less."""
RUN_OF = {"onset": "all", "kick": "low", "snare": "crack", "hat": "top"}
"""The curve each kind of hit is picked from."""
PICK_GAP = 5
MEAN_SPAN = 20
AHEAD = 4
NEAR = 0.05
"""How far from a beat a hit may be to count as on it, in seconds."""


def rounded(values: np.ndarray | float) -> np.ndarray:
    """To the nearest whole number, a half going up."""
    return np.floor(np.asarray(values, dtype=np.float64) + 0.5).astype(np.int64)


def shares(low: float, high: float, size: int, rate: float) -> np.ndarray:
    """How much of each bin from 0 to `size / 2 - 1` lies between two frequencies."""
    bins = np.arange(size // 2)
    width = rate / size
    part = np.minimum(high / width, bins + 0.5) - np.maximum(low / width, bins - 0.5)
    part[0] = 0
    return np.clip(part, 0, 1)


def edges(low: float, high: float, bands: int) -> np.ndarray:
    """The edges of bands of equal ratio."""
    return low * (high / low) ** (np.arange(bands + 1) / bands)


class Sound:
    """A stereo pair, readable before its start and past its end, where it is silent."""

    def __init__(self, channels: np.ndarray, rate: int) -> None:
        """Takes `(channels, samples)`; one channel is taken twice."""
        channels = np.atleast_2d(np.asarray(channels))
        self.left, self.right = channels[0], channels[1] if len(channels) > 1 else channels[0]
        self.rate, self.length = rate, len(self.left)

    def windows(self, starts: np.ndarray, size: int) -> np.ndarray:
        """`L + iR` over `size` samples from each start."""
        at = starts[:, None] + np.arange(size)
        inside = (at >= 0) & (at < self.length)
        if not self.length:
            return np.zeros(at.shape, complex)
        place = np.clip(at, 0, self.length - 1)
        return np.where(inside, self.left[place].astype(np.float64) + 1j * self.right[place].astype(np.float64), 0)

    def power(self, starts: np.ndarray, size: int) -> np.ndarray:
        """The one-sided power of each bin in a Hann window from each start, the mean of both channels; bin 0 is 0."""
        taper = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(size) / size)
        made = np.abs(np.fft.fft(self.windows(starts, size) * taper)) ** 2
        half = size // 2
        out = np.zeros((len(starts), half))
        out[:, 1:] = (made[:, 1:half] + made[:, : half : -1]) / (2 * size * 0.375 * size)
        return out


def _chunks(count: int) -> list[slice]:
    return [slice(at, min(at + CHUNK, count)) for at in range(0, count, CHUNK)]


@dataclass
class Novelty:
    """How the sound rises from hop to hop: a curve for each of `RUNS`, and the amplitude of every band behind them."""

    curves: dict[str, np.ndarray]
    bands: np.ndarray
    hop: int

    def gain(self, run: str, hops: np.ndarray) -> np.ndarray:
        """The amplitude a hit adds within a run of bands, from two hops before each pick to one after it."""
        first, last = RUNS[run]
        after = self.bands[np.minimum(hops + 1, len(self.bands) - 1), first:last] ** 2
        before = np.where((hops >= LAG)[:, None], self.bands[np.maximum(hops - LAG, 0), first:last], 0) ** 2
        return np.sqrt(np.maximum(after - before, 0).sum(axis=1))


def long_size(rate: float) -> int:
    """The long window's length in samples."""
    return 2 ** int(rounded(math.log2(0.085 * rate)))


def _held(row: np.ndarray, known: np.ndarray) -> np.ndarray:
    """A row whose unknown frames take the last known one before them, those at the start the first known one."""
    if not known.any():
        return np.zeros_like(row)
    at = np.where(known, np.arange(len(row)), -1)
    return row[np.where((last := np.maximum.accumulate(at)) < 0, np.argmax(known), last)]


def levels(sound: Sound, centers: np.ndarray) -> dict[str, np.ndarray]:
    """Section 2: `level`, `peak`, and `width`, with the frames that were not silent under `known`."""
    size = int(rounded(0.02 * sound.rate))
    starts = centers - size // 2
    energy, side = np.zeros(len(centers)), np.zeros(len(centers))
    for part in _chunks(len(centers)):
        pair = sound.windows(starts[part], size)
        energy[part] = (pair.real**2 + pair.imag**2).sum(axis=1) / 2
        side[part] = ((pair.real - pair.imag) ** 2).sum(axis=1) / 4
    energy[energy < 1e-11 * size] = 0
    level = perceptual(np.sqrt(energy / size))
    first = np.concatenate([[0], centers[:-1] + 1])
    until = np.concatenate([centers[:-1] + 1, [sound.length]])
    peak = np.array([max(np.abs(sound.left[low:high]).max(), np.abs(sound.right[low:high]).max()) if high > low and low < sound.length else 0.0 for low, high in zip(first, until, strict=True)])
    known = level > 0
    width = np.divide(side, energy, out=np.zeros_like(side), where=known)
    return {"level": level, "peak": perceptual(peak), "width": width, "known": known}


def spectra(sound: Sound, centers: np.ndarray, bands: int) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Section 3: the bands, `bright`, and `noise` of every frame, and the spectrum of `bands` bands."""
    size = long_size(sound.rate)
    sizes = {"long": size, "short": size // 4}
    window_of = {name: "long" if name in LONG_BANDS else "short" for name in BANDS}
    weights = {name: shares(*BANDS[name], sizes[window_of[name]], sound.rate) for name in BANDS}
    cuts = edges(SPECTRUM_LOW, SPECTRUM_HIGH, bands) if bands else np.zeros(1)
    kinds = ["long" if high <= SPLIT_HZ else "short" for high in cuts[1:]]
    grid = {kind: np.zeros((bands, sizes[kind] // 2)) for kind in sizes}
    for band, kind in enumerate(kinds):
        grid[kind][band] = shares(cuts[band], cuts[band + 1], sizes[kind], sound.rate)
    width = sound.rate / sizes["short"]
    bins = np.arange(math.ceil(100 / width), min(sizes["short"] // 2 - 1, math.floor(16000 / width)) + 1)
    out = {name: np.zeros(len(centers)) for name in (*BANDS, "bright", "noise")}
    spectrum = np.zeros((len(centers), bands))
    for part in _chunks(len(centers)):
        power = {"long": sound.power(centers[part] - 3 * size // 4, size), "short": sound.power(centers[part] - size // 8, size // 4)}
        for name, weight in weights.items():
            out[name][part] = perceptual(np.sqrt(power[window_of[name]] @ weight))
        if bands:
            spectrum[part] = perceptual(np.sqrt(sum(power[kind] @ grid[kind].T for kind in sizes)))
        heard = power["short"][:, bins] + 1e-12
        root = np.sqrt(heard)
        center = (root @ (bins * width)) / root.sum(axis=1)
        flat = np.exp(np.log(heard).mean(axis=1)) / heard.mean(axis=1)
        out["bright"][part] = np.clip(np.log10(center / 100) / 2, 0, 1)
        out["noise"][part] = np.clip(1 + np.log10(flat / WHITE_FLATNESS) / 3, 0, 1)
    return out, spectrum


def novelty(sound: Sound) -> Novelty:
    """Section 4: how each run of bands rises, a hundred hops a second."""
    hop, size = int(rounded(sound.rate / 100)), long_size(sound.rate) // 2
    hops = np.arange(sound.length // hop + 1)
    cuts = edges(30, 16000, ONSET_BANDS)
    weights = np.stack([shares(cuts[band], cuts[band + 1], size, sound.rate) for band in range(ONSET_BANDS)])
    bands = np.concatenate([np.sqrt(sound.power(hops[part] * hop - size // 2, size) @ weights.T) for part in _chunks(len(hops))])
    top = bands.max()
    if top < 1e-4:
        return Novelty({name: np.zeros(len(hops)) for name in RUNS}, bands, hop)
    scaled = np.log1p(100 * bands / top) / np.log1p(100)
    before = np.concatenate([np.zeros((LAG, ONSET_BANDS)), scaled[:-LAG]])[: len(hops)]
    rise = np.maximum(scaled - before, 0)
    return Novelty({name: rise[:, first:last].mean(axis=1) for name, (first, last) in RUNS.items()}, bands, hop)


def pick(curve: np.ndarray, rise: float) -> np.ndarray:
    """The hops where a curve jumps by `rise` or more over what is around it."""
    picks: list[int] = []
    for hop in np.flatnonzero(curve >= rise).tolist():
        value = curve[hop]
        if picks and hop - picks[-1] < PICK_GAP:
            continue
        if np.any(curve[max(0, hop - 3) : hop] >= value) or np.any(curve[hop + 1 : hop + 4] > value):
            continue
        if value >= np.median(curve[max(0, hop - 10) : hop + 11]) + rise:
            picks.append(hop)
    return np.array(picks, dtype=np.int64)


def _steps(sound: Sound) -> tuple[np.ndarray, np.ndarray, int]:
    """The energy of the sound's slope and of the sound itself in steps of a millisecond, its end among them, and how many samples a step has."""
    step = int(rounded(sound.rate / 1000))
    count = sound.length // step + 1
    slope, loud = np.zeros(count), np.zeros(count)
    for part in _chunks(count):
        at = np.arange(part.start, part.stop) * step
        pair = sound.windows(at - 1, step + 1)
        slope[part] = (np.abs(np.diff(pair, axis=1)) ** 2).sum(axis=1)
        loud[part] = (np.abs(pair[:, 1:]) ** 2).sum(axis=1)
    return slope, loud, step


def _stops(loud: np.ndarray, at: int) -> bool:
    """Whether the sound breaks off at a step of a millisecond, which clicks as a hit does: what follows has under a hundredth of what was before."""
    return loud[at + 5 : at + 25].sum() < 0.01 * loud[max(0, at - 25) : max(0, at - 5)].sum()


def _moment(energy: np.ndarray, step: int, center: float, rate: int) -> float:
    """The second of a hit near a sample: the step before which 5 ms hold the least and after which 5 ms hold the most."""
    middle = math.floor(center / step)
    at = np.arange(max(0, middle - 25), min(len(energy) - 1, middle + 25) + 1)
    if not len(at):
        return max(0, middle) * step / rate
    framed = np.pad(energy, 5)
    edge = sum(framed[at + 5 + offset] - framed[at + 4 - offset] for offset in range(5))
    return float(at[int(np.argmax(edge))] * step / rate)


def hits(sound: Sound, rises: Novelty) -> dict[str, list[Event]]:
    """Section 4: the second and the strength of every onset, kick, snare, and hat.

    The curves are logarithms, so the quiet body of a real hat and the beater
    of a real kick rise in them as a snare's does. What tells a snare is the
    amplitude a hit adds: its body more than its top, and the two against its
    lows.
    """
    energy, loud, step = _steps(sound)
    curves = rises.curves
    snares = pick(curves["crack"], RISES["snare"])
    snares = np.array([hop for hop in snares if curves["body"][max(0, hop - LAG) : hop + LAG + 1].max() >= 0.1], dtype=np.int64)
    body, top = rises.gain("body", snares), rises.gain("top", snares)
    snares = snares[(body >= top) & (body + top >= SNARE_OVER_LOW * rises.gain("low", snares))]
    hats = pick(curves["top"], RISES["hat"])
    hats = np.array([hop for hop in hats if not np.any(np.abs(snares - hop) <= PICK_GAP)], dtype=np.int64)
    kicks = pick(curves["low"], RISES["kick"])
    kicks = kicks[rises.gain("low", kicks) >= 0.4 * rises.gain("all", kicks)]
    out: dict[str, list[Event]] = {}
    for kind, hops in {"onset": pick(curves["all"], RISES["onset"]), "kick": kicks, "snare": snares, "hat": hats}.items():
        gains = np.maximum(rises.gain(RUN_OF[kind], hops), 1e-9)
        strength = np.maximum(0.05, 1 + 20 * np.log10(gains / gains.max(initial=1e-9)) / 40)
        kept: list[Event] = []
        for hop, strong in zip(hops.tolist(), strength.tolist(), strict=True):
            second = _moment(energy, step, (hop - LAG / 2) * rises.hop, sound.rate)
            if (not kept or second - kept[-1][0] >= 0.05) and not _stops(loud, int(rounded(second * sound.rate / step))):
                kept.append((second, strong))
        out[kind] = kept
    return out


def flux(rises: Novelty, centers: np.ndarray) -> np.ndarray:
    """The onset curve on the control frames, over its own 99th percentile."""
    curve = rises.curves["all"]
    scale = max(0.02, float(np.sort(curve)[math.ceil(0.99 * len(curve)) - 1]))
    last = np.minimum(centers // rises.hop, len(curve) - 1)
    first = np.minimum(np.concatenate([[0], last[:-1] + 1]), last)
    return np.minimum(1, np.array([curve[low : high + 1].max() for low, high in zip(first, last, strict=True)]) / scale)


def measure(sound: Sound, rate: float, bands: int) -> tuple[Part, Novelty, np.ndarray]:
    """One sound's channels and hits, the curves its pulse is read from, and its spectrum."""
    centers = rounded(np.arange(math.floor(sound.length * rate / sound.rate) + 1) * sound.rate / rate)
    made = levels(sound, centers)
    known = made.pop("known")
    parts, spectrum = spectra(sound, centers, bands)
    rises = novelty(sound)
    for name, row in (("width", made["width"]), ("bright", parts["bright"]), ("noise", parts["noise"])):
        parts[name] = _held(row, known)
    channels = {"level": made["level"], "peak": made["peak"], **{name: parts[name] for name in (*BANDS, "bright", "noise", "width")}, "flux": flux(rises, centers)}
    return Part(channels, hits(sound, rises)), rises, spectrum


# ---------------------------------------------------------------- the pulse


def _read(row: np.ndarray, at: np.ndarray | float) -> np.ndarray:
    return np.interp(at, np.arange(len(row)), row)


def _sharp(curve: np.ndarray) -> np.ndarray:
    """What of a curve rises over the mean around it, spread over three hops."""
    at = np.arange(len(curve))
    low, high = np.maximum(0, at - MEAN_SPAN), np.minimum(len(curve), at + MEAN_SPAN + 1)
    total = np.concatenate([[0.0], np.cumsum(curve)])
    above = np.pad(np.maximum(0, curve - (total[high] - total[low]) / (high - low)), 1)
    return 0.25 * above[:-2] + 0.5 * above[1:-1] + 0.25 * above[2:]


def _likeness(curve: np.ndarray, most: int) -> np.ndarray:
    """How alike the curve is to itself `lag` hops later, 1 at no lag."""
    own = np.mean(curve**2)
    if own <= 0:
        return np.zeros(most + 1)
    size = 1 << (2 * len(curve) - 1).bit_length()
    alike = np.fft.irfft(np.abs(np.fft.rfft(curve, size)) ** 2, size)[: most + 1]
    return alike / (len(curve) - np.arange(most + 1)) / own


def _agreement(like: np.ndarray, beat: float) -> float:
    """The mean likeness one to four beats ahead, as far as it is known."""
    ahead = np.arange(1, AHEAD + 1) * beat
    ahead = ahead[ahead <= len(like) - 1]
    return float(_read(like, ahead).mean()) if len(ahead) else 0.0


def _rough(like: np.ndarray, hop: float) -> float:
    """The beat's length in seconds, from candidates half a percent apart, leaning to 120 a minute."""
    best, beat, bpm = -math.inf, 0.0, 50.0
    while bpm <= 220:
        size = 60 / bpm / hop
        lean = math.exp(-0.5 * (math.log2(bpm / 120) / 0.9) ** 2)
        score = lean * (_agreement(like, size) - 0.3 * float(_read(like, size / 2)))
        if score > best:
            best, beat = score, 60 / bpm
        bpm *= 1.005
    return beat


def _narrowed(onsets: np.ndarray, beat: float) -> float:
    """The beat's length near `beat` that the onsets agree on best."""
    at, strength = onsets[:, 0], onsets[:, 1]
    step = 1 / (8 * max(at[-1] - at[0], 1))
    reach = math.ceil(0.02 / beat / step)
    rates = 1 / beat + np.arange(-reach, reach + 1) * step
    score = sum(np.abs(np.exp(2j * np.pi * harmonic * rates[:, None] * at) @ strength) for harmonic in (1, 2, 4))
    return float(1 / rates[int(np.argmax(score))])


def _phase(curve: np.ndarray, beat: float, hop: float) -> float:
    """Where within a beat the curve is strongest."""
    steps = math.ceil(beat / hop)
    best, found = -math.inf, 0.0
    for step in range(steps):
        phase = step * beat / steps
        at = (phase + np.arange(int(len(curve) * hop / beat) + 2) * beat) / hop + 1
        score = float(_read(curve, at[at < len(curve)]).sum())
        if score > best:
            best, found = score, phase
    return found


def _fitted(onsets: np.ndarray, gap: float, start: float) -> tuple[float, float]:
    """The beat's length and its phase, fitted by least squares to the onsets near it, three times over."""
    at, strength = onsets[:, 0], onsets[:, 1]
    for _ in range(3):
        index = rounded((at - start) / gap)
        near = np.abs(at - start - index * gap) <= min(0.12 * gap, NEAR)
        if near.sum() < 3:
            break
        x, y, w = index[near], at[near], strength[near]
        mean_x, mean_y = np.average(x, weights=w), np.average(y, weights=w)
        across = np.sum(w * (x - mean_x) ** 2)
        if across <= 0:
            break
        gap = float(np.sum(w * (x - mean_x) * (y - mean_y)) / across)
        start = float(mean_y - gap * mean_x)
    return gap, start


def _followed(curve: np.ndarray, beat: float) -> np.ndarray:
    """The hops of beats followed one by one, each near `beat` hops after the last, for a piece that breathes."""
    gain = (curve / np.std(curve)).tolist()
    back = np.arange(max(1, math.floor(beat / 2)), math.ceil(beat * 2) + 1)
    cost = 100 * np.log(back / beat) ** 2
    score, before = np.zeros(len(curve)), np.full(len(curve), -1)
    for hop, value in enumerate(gain):
        count = int(np.searchsorted(back, hop, side="right"))
        best = 0.0
        if count:
            chained = score[hop - back[:count]] - cost[:count]
            index = int(np.argmax(chained))
            if chained[index] > 0:
                best, before[hop] = float(chained[index]), hop - back[index]
        score[hop] = value + best
    first = max(0, len(curve) - math.ceil(beat))
    at, out = first + int(np.argmax(score[first:])), []
    while at >= 0:
        out.append(at)
        at = int(before[at])
    return np.array(out[::-1])


def _support(curve: np.ndarray, hops: np.ndarray) -> float:
    """The mean of the strongest moment near each beat."""
    framed = np.pad(curve, 4)
    at = np.clip(rounded(hops) + 4, 2, len(framed) - 3)
    return float(np.max([framed[at + offset] for offset in range(-2, 3)], axis=0).mean()) if len(hops) else 0.0


def _bar(kicks: Sequence[Event], beats: np.ndarray, meter: int) -> int:
    """Which beat of the first bar the kicks are heaviest on, the first unless another is clearly heavier."""
    weights, at = np.zeros(meter), 0
    for index, beat in enumerate(beats):
        while at < len(kicks) and kicks[at][0] < beat - NEAR:
            at += 1
        if at < len(kicks) and kicks[at][0] <= beat + NEAR:
            weights[index % meter] += kicks[at][1]
    best = int(np.argmax(weights))
    return best if weights[best] > 1.25 * weights[0] else 0


def pulse(rises: Novelty, hop: float, events: Mapping[str, Sequence[Event]], seconds: float) -> tuple[Tempo | None, list[float]]:
    """Section 5: the tempo and the beats, or neither where there is no steady pulse to hear."""
    onsets = np.array(events["onset"]).reshape(-1, 2)
    slowest = 60 / 50 / hop
    raw = rises.curves["all"] + rises.curves["low"]
    if len(onsets) < 4 or len(raw) < 2 * slowest:
        return None, []
    curve = _sharp(raw)
    like = _likeness(curve, min(math.ceil(AHEAD * slowest), math.floor(len(curve) * 0.75)))
    beat = _narrowed(onsets, _rough(like, hop))
    confidence = min(1.0, max(0.0, _agreement(like, beat / hop)))
    if confidence < 0.25:
        return None, []
    gap, start = _fitted(onsets, beat, _phase(curve, beat, hop))
    first = start - math.floor((start + 1e-3) / gap) * gap
    beats = np.maximum(0, first + np.arange(max(0, math.floor((seconds - first) / gap + 1e-12) + 1)) * gap)
    followed = _followed(curve, gap / hop)
    bends = _support(curve, followed) > 1.25 * _support(curve, beats / hop + 1)
    if bends:
        beats = np.maximum(0, (followed - 1) * hop)
    inside = beats[(beats >= onsets[0, 0] - NEAR) & (beats <= onsets[-1, 0] + NEAR)]
    met = sum(bool(np.any(np.abs(onsets[:, 0] - at) <= NEAR)) for at in inside)
    if not len(inside) or met / len(inside) < 0.4:
        return None, []
    bpm = 60 * (len(beats) - 1) / (beats[-1] - beats[0]) if bends else 60 / gap
    return Tempo(float(bpm), float(beats[_bar(events["kick"], beats, 4)]), 4, confidence), beats.tolist()


def beats_of(tempo: Tempo | None, seconds: float) -> list[float]:
    """The beats of a known tempo within a piece."""
    if tempo is None:
        return []
    gap = 60 / tempo.bpm
    first = math.ceil(-tempo.offset / gap - 1e-9)
    return [tempo.offset + index * gap for index in range(first, math.floor((seconds - tempo.offset) / gap + 1e-9) + 1)]


def analyze(
    channels: np.ndarray,
    sample_rate: int,
    *,
    title: str = "",
    rate: float = RATE,
    bands: int = SPECTRUM_BANDS,
    cues: Sequence[tuple[float, str]] = (),
    tempo: Tempo | None = None,
    stems: Mapping[str, np.ndarray] | None = None,
) -> Control:
    """The control track of a sound; a tempo that is known is taken as it is, in place of looking for one."""
    sound = Sound(channels, sample_rate)
    seconds = sound.length / sample_rate
    mix, rises, spectrum = measure(sound, rate, bands)
    if tempo is None:
        tempo, beats = pulse(rises, rises.hop / sample_rate, mix.events, seconds)
    else:
        beats = beats_of(tempo, seconds)
    return Control(
        title=title,
        seconds=seconds,
        rate=rate,
        mix=mix,
        tempo=tempo,
        beats=beats,
        spectrum=Spectrum(spectrum, SPECTRUM_LOW, SPECTRUM_HIGH) if bands else None,
        cues=sorted(cues),
        stems={name: measure(Sound(stem, sample_rate), rate, 0)[0] for name, stem in (stems or {}).items()},
    )


