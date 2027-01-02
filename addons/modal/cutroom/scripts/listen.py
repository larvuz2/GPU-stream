# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Prove that a file or a web page is heard, and say what it sounds like, in words, numbers, and a picture.

    cutroom listen FILE... [--cues "18 whale, 38 expansion, 1:02 drop"] [--picture out.png]
        [--allow-silence] [--json]
    cutroom listen --page PAGE.html [--media score=exports/score.mp3 ...] [--click SELECTOR] [--key KEY]
        [--seconds 12] [--zero sound|press] [--save heard.wav] [--cues ...] [--picture out.png]
        [--allow-silence] [--json]
    cutroom listen --page http://127.0.0.1:8000/ --click "#start"

The agent cannot hear, so nothing with sound is called ready before this has
passed on it: on the file, and on the page that plays the file.

**Silence is an error.** A file or a page with no sound, or next to none
(never louder than -45 dBFS, or heard for under 2% of its length), ends with
exit 1 and a line that says ERROR and why. `--allow-silence` is for the one
that is meant to be silent. A sound that is there but quiet (under -27 LUFS)
is a warning with the FFmpeg filter that brings it to -14 LUFS. Exit 2 means
the arguments were wrong.

What is said of a sound (a video's is its first sound track):

- **Loudness**: integrated loudness, loudness range, and true peak, as
  `cutroom levels` measures them. A finished video sits near -14 LUFS with
  its true peak under -1 dB.
- **Balance**: the share of low (under 200 Hz), middle, and high (over
  4 kHz) in its energy, and a warning where nearly all of it is low: a phone
  or a laptop plays little under 200 Hz, so such a sound is silence there.
- **Stereo**: how far it leans to a side, and the correlation of the two
  channels: 1 is mono, 0 unrelated, and below 0 out of phase, which cancels
  where a phone adds the two.
- **Faults, each with its time**: clipping, DC offset, silent stretches,
  sudden jumps in level, clicks, and dropouts. A click or a dropout is a
  suspicion: a synthetic tick and a hard stutter read the same way.
- **Tempo and key**: estimates, each with how far to trust it. Neither
  knows half time from double, or a key from its relative.
- **Sections**: a line every few seconds with its level, balance, and onsets
  a second, so the build of an arrangement can be read down the page.
- **Cues** (`--cues`, a time and a name each, in seconds or `M:SS`): the
  level in the second before and after, and how far away the nearest strong
  onset and the nearest change of level are. A cue lands when one is within
  0.15 s of it; on a busy beat an onset always is, so there the change counts.

`--picture` draws the waveform over the spectrogram, 1200 pixels wide, with
the cues, the silences, and the faults marked, to look at with `preview`.

**A page** is opened in the workspace's Chrome, its sound is recorded as the
page sends it out, from Web Audio and from `<audio>` and `<video>` alike, for
`--seconds`, and the recording is measured as a file is. The press is
`--click` on a CSS selector or `--key`, such as `Space`; with neither, the
page's opening stands for it. 0:00 is where the page's own sound begins, since
a browser takes a moment to start it and cues are counted in the sound's
seconds: the start of the file the page plays, else the first sound heard.
`--zero press` counts from the press, for a page that is meant to be silent at
first. Added to the facts: how long after the press 0:00 is, when sound first
came out, the page's errors, whether its AudioContext
stayed suspended, and, for a silent page, the cause, where it shows. A browser
holds a page's sound until the person presses something, and so does this one.

A FILE, which may carry a query for the page to read (`PAGE.html?tune=1`), is
opened as the studio opens a published page: in a sandboxed frame with no
origin and no network. It loads nothing but itself, the libraries'
hosts, and its library files, which it addresses as `moody-media://NAME`.
`--media NAME=FILE` says which file each name is; a name the page uses and
`--media` does not give is an error. From another origin, as those files are,
an `<audio>` that goes into Web Audio needs `crossorigin="anonymous"`, or the
browser hands Web Audio silence, and this check hears that silence. An address
(`http://...`) is opened as a browser opens it, for a site with files of its
own. The browser's own speech (`speechSynthesis`) cannot be recorded.

`--save` keeps the recording. `--json` prints the same facts as data.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np
from check import leveled
from common import INTER_BLACK, font_file, is_url, tool
from inspect_media import PROBE_FIELDS, capture, failure
from levels import measure

# Levels, in dBFS: under FLOOR a stretch counts as silent, and a sound that never passes SILENT or FAINT is not heard
FLOOR = -50.0
SILENT = -60.0
FAINT = -45.0
QUIET_LUFS = -27.0
TARGET_LUFS = -14.0
# A sound longer than LONG seconds that is heard for less than this share of it counts as silent
SHARE, LONG = 0.02, 10.0
# Hops a second: the resolution of every measurement but the samples' own
HOPS = 100
LOW_HZ, HIGH_HZ = 200.0, 4000.0
BANDS, BAND_LOW, BAND_HIGH = 96, 30.0, 16000.0
LANDS = 0.15
# How long after the press, in seconds, a page's sound may begin and still be recorded for all of `--seconds`
STARTS = 1.0
NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# How strongly each step of a scale is heard to belong to its key (Krumhansl and Kessler's probe-tone ratings)
MAJOR = (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
MINOR = (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)
MEDIA_REFERENCE = re.compile(r"moody-media://([a-z0-9][a-z0-9_-]*)")
MEDIA_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")

Cue = tuple[float, str]


# ---------------------------------------------------------------- reading a sound


@dataclass
class Sound:
    """What one pass over a sound's samples leaves, a row for each hundredth of a second.

    `power` is the mean square of each channel and `cross` of their product,
    `low_high` the least and greatest sample, `parts` the energy under 200 Hz,
    between, and over 4 kHz, `bands` the energy of 96 bands from 30 Hz to
    16 kHz, and `chroma` the energy of each note of the scale. The faults hold
    seconds.
    """

    seconds: float
    rate: int
    channels: int
    power: np.ndarray
    cross: np.ndarray
    low_high: np.ndarray
    parts: np.ndarray
    bands: np.ndarray
    chroma: np.ndarray
    offset: list[float]
    clipped: list[float] = field(default_factory=list)
    clicks: list[float] = field(default_factory=list)
    dropouts: list[tuple[float, float]] = field(default_factory=list)

    @property
    def mean_power(self) -> np.ndarray:
        """The mean square over the channels, a value for each hop."""
        return self.power.mean(axis=1)


def db(power: Any) -> Any:
    """A mean square, or an array of them, in dBFS, no lower than -120."""
    return 10 * np.log10(np.maximum(power, 1e-12))


def clock(seconds: float, digits: int = 0) -> str:
    """Seconds as `M:SS`, with decimals where a fault or a cue needs them."""
    whole = round(abs(seconds), digits)
    width = 3 + digits if digits else 2
    return f"{'-' if seconds < 0 and whole else ''}{int(whole // 60)}:{whole % 60:0{width}.{digits}f}"


def counted(number: int, thing: str) -> str:
    """A number of things, such as `1 place` or `3 places`."""
    return f"{number} {thing}{'' if number == 1 else 's'}"


def runs(on: np.ndarray, least: int) -> list[tuple[int, int]]:
    """The (start, end) of each run of true values at least `least` long."""
    edges = np.flatnonzero(np.diff(np.concatenate(([0], on.astype(np.int8), [0]))))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2]) if b - a >= least]


def stream_of(path: Path) -> dict[str, Any]:
    """The first sound stream FFprobe reports for a file, or nothing where it has none; the script ends where it cannot be read."""
    if not path.is_file():
        sys.exit(f"cutroom listen: {path} is not there.")
    done = capture("ffprobe", "-v", "error", "-show_entries", PROBE_FIELDS, "-of", "json", str(path))
    if done.returncode:
        sys.exit(f"cutroom listen: {path} cannot be read: {failure(done)}")
    streams = json.loads(done.stdout or "{}").get("streams", [])
    return next((one for one in streams if one.get("codec_type") == "audio"), {})


def blocks(path: Path, channels: int, rate: int, frames: int) -> Iterator[np.ndarray]:
    """A file's first sound track as arrays of `frames` rows, a column for each channel, decoded as it is read."""
    cmd = [tool("ffmpeg"), "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-i", str(path),
           "-map", "0:a:0", "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"]
    size = frames * channels * 4
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as reading:
        assert reading.stdout is not None
        while raw := reading.stdout.read(size):
            whole = len(raw) - len(raw) % (4 * channels)
            yield np.nan_to_num(np.frombuffer(raw[:whole], np.float32).reshape(-1, channels))


def band_weights(rate: int, size: int) -> np.ndarray:
    """What each bin of a spectrum gives each of the picture's bands, evenly spaced by ear; a band narrower than a bin shares the nearest."""
    bins = np.fft.rfftfreq(size, 1 / rate)
    edges = np.geomspace(BAND_LOW, BAND_HIGH, BANDS + 1)
    weights = np.zeros((len(bins), BANDS), np.float32)
    for band in range(BANDS):
        inside = np.flatnonzero((bins >= edges[band]) & (bins < edges[band + 1]))
        if len(inside):
            weights[inside, band] = 1
        elif edges[band] < rate / 2:
            middle = math.sqrt(edges[band] * edges[band + 1]) * size / rate
            left = int(middle)
            weights[left, band] = 1 - (middle - left)
            weights[min(left + 1, len(bins) - 1), band] += middle - left
    return weights


def spectra(samples: np.ndarray, size: int, hop: int) -> np.ndarray:
    """The energy spectrum of each window of `size` samples, `hop` apart, scaled so its sum is the window's mean square."""
    window = np.hanning(size).astype(np.float32)
    framed = np.lib.stride_tricks.sliding_window_view(samples, size)[::hop] * window
    power = np.abs(np.fft.rfft(framed, axis=1)) ** 2
    return (power * (2 / (size * float((window**2).sum())))).astype(np.float32)


def attacks(channel: np.ndarray, at: int, rate: int) -> bool:
    """Whether the step into sample `at` is the front of a hit: it climbs there over three samples or more, and is 20 dB louder after.

    A sound that is cut in away from zero is as much louder after its first
    sample, and jumps in that one.
    """
    edge = rate // 100
    steps = np.diff(channel[max(0, at - 3):at + 3])
    size = steps[np.abs(steps).argmax()] if len(steps) else 0.0
    before, after = channel[max(0, at - edge):max(0, at - 3)], channel[at:at + edge]
    if not len(before) or not len(after):
        return False
    climbs = np.count_nonzero(steps * np.sign(size) > abs(size) / 4) >= 3
    return bool(climbs and (after**2).mean() > 100 * (before**2).mean())


def faults(chunk: np.ndarray, rate: int, first: bool) -> tuple[list[int], list[tuple[int, int]]]:
    """The clicks, and the (start, end) of the dropouts, in a stretch of samples, as sample numbers.

    A click is one step between two samples six times larger than any step
    in the millisecond on either side of it; a drum's attack goes on after
    its first step, so it is not one, and neither is a hit out of silence
    that climbs over several samples (`attacks`). More than three close together are the
    corners of a buzzing wave and are left out. A dropout is 3 to 500 ms of
    nothing that starts and ends at full level, with no decay into it.
    """
    near, reach = 4, max(8, rate // 1000)
    clicks: set[int] = set()
    for channel in chunk.T:
        step = np.abs(np.diff(channel, prepend=channel[:1] if not first else 0.0))
        smooth = np.sqrt(np.convolve(step**2, np.ones(rate // 100) / (rate // 100), "same"))
        for at in np.flatnonzero((step > 0.04) & (step > 5 * smooth))[:5000]:
            before, after = step[max(0, at - reach):max(0, at - near)], step[at + near:at + reach]
            if len(after) >= reach - near and step[at] > 6 * max(before.max(initial=0.0), after.max(initial=0.0)) and not attacks(channel, int(at), rate):
                clicks.add(int(at))
    merged: list[int] = []
    for at in sorted(clicks):
        if not merged or at - merged[-1] > rate // 200:
            merged.append(at)
    lone = [at for at in merged if sum(abs(at - other) < rate // 4 for other in merged) <= 3]
    edge = rate // 100
    gaps = []
    for start, end in runs(np.abs(chunk).max(axis=1) < 5e-4, rate * 3 // 1000):
        if end - start > rate // 2 or start < edge or end + edge > len(chunk):
            continue
        sides = [db((chunk[a:b] ** 2).mean()) for a, b in ((start - edge, start), (end, end + edge))]
        brink = max(2, rate // 1000)
        sharp = [db((chunk[a:b] ** 2).mean()) for a, b in ((start - brink, start), (end, end + brink))]
        if min(sides) > -45 and min(sharp) > -50:
            gaps.append((start, end))
    return [at for at in lone if not any(a - edge <= at <= b + edge for a, b in gaps)], gaps


def study(path: Path, stream: dict[str, Any]) -> Sound:
    """Read a sound once, half a minute at a time, and keep what every fact here is worked out from.

    An hour of sound is not held in memory: its samples pass through, and a
    hundred rows a second remain. More than two channels are heard as two.
    """
    rate = max(8000, int(stream.get("sample_rate") or 48000))
    held = int(stream.get("channels") or 1)
    channels = min(2, held)
    hop = round(rate / HOPS)
    size = 2 ** round(math.log2(rate * 0.043))
    wide = size * 8
    bins, notes = np.fft.rfftfreq(size, 1 / rate), np.fft.rfftfreq(wide, 1 / rate)
    weights = band_weights(rate, size)
    part = np.stack([bins < LOW_HZ, (bins >= LOW_HZ) & (bins <= HIGH_HZ), bins > HIGH_HZ], axis=1).astype(np.float32)
    voiced = np.flatnonzero((notes > 40) & (notes < 1600))
    pitch = np.round(12 * np.log2(notes[voiced] / 440) + 69).astype(int) % 12

    power, cross, low_high, parts, bands = [], [], [], [], []
    chroma = np.zeros(12)
    total, count = np.zeros(channels), 0
    clipped: list[float] = []
    clicks: dict[int, None] = {}
    gaps: dict[tuple[int, int], None] = {}
    lead = size // 2 - hop // 2
    carry = [np.zeros(lead, np.float32) for _ in range(channels)]
    broad = np.zeros(0, np.float32)
    past = np.zeros((0, channels), np.float32)

    def spectrum(tails: list[np.ndarray]) -> list[np.ndarray]:
        frames = (len(tails[0]) - size) // hop + 1
        if frames <= 0:
            return tails
        energy = sum(spectra(tail[: (frames - 1) * hop + size], size, hop) for tail in tails) / len(tails)
        parts.append(energy @ part)
        bands.append(energy @ weights)
        return [tail[frames * hop:] for tail in tails]

    for block in blocks(path, channels, rate, hop * HOPS * 30):
        whole = len(block) // hop * hop
        rows = block[:whole].reshape(-1, hop, channels)
        rest = block[whole:]
        for piece in (rows, rest[None] if len(rest) else rest[:0].reshape(0, 1, channels)):
            if len(piece):
                power.append((piece.astype(np.float64) ** 2).mean(axis=1))
                cross.append((piece[..., 0].astype(np.float64) * piece[..., -1]).mean(axis=1))
                low_high.append(np.stack([piece.min(axis=(1, 2)), piece.max(axis=(1, 2))], axis=1))
        total += block.sum(axis=0, dtype=np.float64)
        for channel in block.T:
            clipped += [(count + start) / rate for start, _ in runs(np.abs(channel) >= 0.999, 3)]
        chunk = np.concatenate([past, block])
        base = count - len(past)
        for at in (found := faults(chunk, rate, base == 0))[0]:
            clicks.setdefault(base + at)
        for start, end in found[1]:
            gaps.setdefault((base + start, base + end))
        past = chunk[-int(rate * 0.6):]
        alike = channels == 2 and np.array_equal(block[:, 0], block[:, 1])
        heard = [block[:, 0]] if channels == 1 else [block[:, 0], block[:, 0] if alike else block[:, 1]]
        carry = spectrum([np.concatenate([tail, new]) for tail, new in zip(carry, heard)])
        broad = np.concatenate([broad, block.mean(axis=1)])
        if len(broad) >= wide:
            deep = np.sqrt(spectra(broad, wide, wide // 2)[:, voiced[0] - 1:voiced[-1] + 2])
            middle = deep[:, 1:-1]
            peak = np.where((middle > deep[:, :-2]) & (middle >= deep[:, 2:]), middle, 0)
            np.add.at(chroma, pitch, peak.sum(axis=0))
            broad = broad[(len(deep)) * (wide // 2):]
        count += len(block)
    if not count:
        sys.exit(f"cutroom listen: no sound could be decoded from {path}.")
    spectrum([np.concatenate([tail, np.zeros(size, np.float32)]) for tail in carry])
    length = sum(len(one) for one in power)
    return Sound(
        count / rate, rate, held, np.concatenate(power), np.concatenate(cross), np.concatenate(low_high),
        fitted(np.concatenate(parts), length), fitted(np.concatenate(bands), length), chroma,
        [float(one) for one in total / count], sorted(clipped), [at / rate for at in sorted(clicks)],
        [(a / rate, b / rate) for a, b in sorted(gaps)],
    )


def fitted(rows: np.ndarray, length: int) -> np.ndarray:
    """An array cut, or padded with nothing, to `length` rows."""
    return rows[:length] if len(rows) >= length else np.concatenate([rows, np.zeros((length - len(rows), *rows.shape[1:]), rows.dtype)])


# ---------------------------------------------------------------- what the rows say


def moving(values: np.ndarray, width: int) -> np.ndarray:
    """The mean over `width` rows centered on each, over what there is of them at the ends."""
    summed = np.concatenate(([0.0], np.cumsum(values, dtype=np.float64)))
    at = np.arange(len(values))
    low, high = np.maximum(0, at - width // 2), np.minimum(len(values), at - width // 2 + width)
    return (summed[high] - summed[low]) / np.maximum(1, high - low)


def novelty(sound: Sound) -> np.ndarray:
    """How much of the sound is new at each hop, as a share of what is sounding: the rise of each band by ear, over its usual rise there."""
    felt = sound.bands**0.25
    earlier = np.concatenate([np.zeros((2, BANDS), felt.dtype), felt])[: len(felt)]
    rise = np.maximum(0, felt - earlier).sum(axis=1)
    present = np.maximum(moving(felt.sum(axis=1), 20), 0.02 * BANDS)
    share = rise / present
    # The last windows reach past the end, where every sound breaks off
    share[-5:] = 0
    usual = moving(share, HOPS)
    return np.where(db(sound.mean_power) > SILENT, np.maximum(0, share - 1.5 * usual), 0)


def onsets(sound: Sound, new: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The seconds of each onset and its strength, 1 for the strongest usual one.

    The spectrum says that something began, a few hundredths early; the
    sharpest rise of the level near it says when.
    """
    if len(new) < 5:
        return np.zeros(0), np.zeros(0)
    around = np.lib.stride_tricks.sliding_window_view(np.pad(new, 4), 9).max(axis=1)
    peaks = np.flatnonzero((new == around) & (new > 0.15))
    if not len(peaks):
        return np.zeros(0), np.zeros(0)
    strength = np.minimum(1, new[peaks] / np.percentile(new[peaks], 95))
    level = np.sqrt(sound.mean_power)
    climb = np.diff(level, prepend=0.0)
    found = []
    for peak in peaks:
        low, high = max(0, peak - 5), min(len(level), peak + 6)
        best = low + int(climb[low:high].argmax())
        found.append(best if climb[best] > 0.15 * level[low:high].max() else peak)
    return np.array(found) / HOPS, strength


def jump_curve(power: np.ndarray, width: int) -> np.ndarray:
    """The change of level at each hop, in dB: the mean of `width` rows after it over the mean of as many before, neither under the floor."""
    summed = np.concatenate(([0.0], np.cumsum(power, dtype=np.float64)))
    at = np.arange(len(power))
    low, high = np.maximum(0, at - width), np.minimum(len(power), at + width)
    before = (summed[at] - summed[low]) / np.maximum(1, at - low)
    after = (summed[high] - summed[at]) / np.maximum(1, high - at)
    change = np.maximum(db(after), SILENT) - np.maximum(db(before), SILENT)
    change[0] = 0
    return change


def peaks_of(curve: np.ndarray, least: float, apart: int) -> list[int]:
    """Where a curve's size peaks at `least` or more, the largest first, no two closer than `apart` rows."""
    size = np.abs(curve)
    found: list[int] = []
    around = np.lib.stride_tricks.sliding_window_view(np.pad(size, 10), 21).max(axis=1)
    order = np.flatnonzero((size >= least) & (size == around))
    for at in order[np.argsort(-size[order], kind="stable")]:
        if all(abs(at - other) >= apart for other in found):
            found.append(int(at))
        if len(found) >= 200:
            break
    return found


def jumps(sound: Sound) -> list[dict[str, float]]:
    """The sudden changes of level by 10 dB or more that last a second, out of and into sound alone: silences are told apart."""
    power = sound.mean_power
    slow, fast = jump_curve(power, HOPS), jump_curve(power, 15)
    level = db(power)
    found = []
    for at in peaks_of(np.where(slow * fast > 0, np.sign(slow) * np.minimum(np.abs(slow), 1.6 * np.abs(fast)), 0), 10, HOPS):
        before, after = level[max(0, at - HOPS):at], level[at:at + HOPS]
        if min(len(before), len(after)) > HOPS // 2 and min(before.max(), after.max()) > FLOOR:
            found.append({"at": round(at / HOPS, 2), "change_db": round(float(slow[at]), 1)})
    return sorted(found, key=lambda one: one["at"])


def silences(sound: Sound) -> list[dict[str, float]]:
    """The stretches of half a second or more under -50 dBFS."""
    quiet = db(moving(sound.mean_power, 5)) < FLOOR
    return [{"start": round(a / HOPS, 2), "end": round(min(b / HOPS, sound.seconds), 2)} for a, b in runs(quiet, HOPS // 2)]


def tempo(new: np.ndarray, count: int) -> dict[str, Any]:
    """The beat, as beats a minute and how far to trust it, from how well the onsets repeat at each spacing.

    Each tempo is judged by the first eight multiples of its beat, which
    settles it to a fraction of a beat a minute, and leans toward 120, the
    middle of what people tap to. Fewer than eight onsets make no beat.
    """
    if len(new) < 6 * HOPS or count < 8:
        return {"bpm": None, "trust": "none"}
    env = new - new.mean()
    size = 2 ** math.ceil(math.log2(2 * len(env)))
    spread = np.fft.irfft(np.abs(np.fft.rfft(env, size)) ** 2, size)[: len(env)]
    spread = spread / spread[0] * len(env) / np.maximum(len(env) - np.arange(len(env)), HOPS)
    pace = np.arange(60, 190.01, 0.25)
    beat = 60 * HOPS / pace
    steps = [step for step in range(1, 9) if step * beat[0] < len(env) * 0.75] or [1]
    held = np.mean([np.interp(step * beat, np.arange(len(spread)), spread) for step in steps], axis=0)
    lean = np.exp(-0.5 * (np.log2(pace / 120) / 0.9) ** 2)
    best = int((held * lean).argmax())
    trust = "good" if held[best] > 0.3 else "fair" if held[best] > 0.12 else "none"
    return {"bpm": round(float(pace[best]), 1) if trust != "none" else None, "trust": trust}


def key(chroma: np.ndarray) -> dict[str, Any]:
    """The key the notes fit best, with how far to trust it, from how long and loud each of the twelve sounds."""
    if chroma.sum() <= 0 or chroma.std() < 0.15 * chroma.mean():
        return {"name": None, "trust": "none"}
    if (chroma > 0.1 * chroma.max()).sum() < 3:
        return {"name": None, "trust": "none", "note": NOTES[int(chroma.argmax())]}
    fits = []
    for tonic in range(12):
        for mode, profile in (("major", MAJOR), ("minor", MINOR)):
            fits.append((float(np.corrcoef(np.roll(profile, tonic), chroma)[0, 1]), f"{NOTES[tonic]} {mode}"))
    fits.sort(reverse=True)
    trust = "good" if fits[0][0] > 0.75 and fits[0][0] - fits[1][0] > 0.05 else "fair" if fits[0][0] > 0.65 else "none"
    return {"name": fits[0][1] if trust != "none" else None, "trust": trust, "or": fits[1][1]}


def shares(parts: np.ndarray) -> dict[str, int]:
    """The share of the energy that is low, middle, and high, in percent."""
    summed = parts.sum(axis=0, dtype=np.float64)
    whole = summed.sum()
    return dict(zip(("low", "mid", "high"), (round(float(100 * one / whole)) if whole > 0 else 0 for one in summed)))


def sections(sound: Sound, starts: np.ndarray) -> list[dict[str, Any]]:
    """The sound a few seconds at a time, in at most twenty lines: level, balance, and onsets a second."""
    every = next((one for one in (1, 2, 3, 4, 5, 8, 10, 15, 20, 30, 60, 120, 300) if sound.seconds / one <= 20), 600)
    power = sound.mean_power
    found = []
    for start in range(0, max(1, math.ceil(sound.seconds - 0.25)), every):
        end = min(start + every, sound.seconds)
        rows = slice(start * HOPS, (start + every) * HOPS)
        found.append({
            "start": start, "end": round(end, 2), "level_db": round(float(db(power[rows].mean())), 1),
            **shares(sound.parts[rows]),
            "onsets_per_second": round(float(((starts >= start) & (starts < end)).sum() / max(0.5, end - start)), 1),
        })
    return found


def cue_facts(sound: Sound, cues: list[Cue], starts: np.ndarray, strength: np.ndarray) -> list[dict[str, Any]]:
    """For each cue, the level before and after it and the nearest strong onset and change of level, as seconds from the cue."""
    power = sound.mean_power
    strong = starts[strength >= 0.5]
    curve = jump_curve(power, HOPS)
    turns = sorted(peaks_of(curve, 5, HOPS // 2))
    found = []
    for at, name in cues:
        one: dict[str, Any] = {"at": at, "name": name}
        if at >= sound.seconds:
            found.append({**one, "problem": f"past the end, which is at {clock(sound.seconds, 1)}"})
            continue
        row = round(at * HOPS)
        before, after = power[max(0, row - HOPS):max(1, row)], power[row:row + HOPS]
        one["before_db"], one["after_db"] = (round(float(db(side.mean())), 1) for side in (before, after))
        if len(strong):
            one["onset_offset"] = round(float(strong[np.abs(strong - at).argmin()] - at), 2)
        if turns:
            turn = min(turns, key=lambda t: abs(t - row))
            one["change_offset"], one["change_db"] = round(turn / HOPS - at, 2), round(float(curve[turn]), 1)
        one["lands"] = next((side.removesuffix("_offset") for side in ("change_offset", "onset_offset") if abs(one.get(side, 9)) <= LANDS), None)
        found.append(one)
    return found


def judged(sound: Sound, lufs: float | None, quiet: list[dict[str, float]]) -> tuple[str, str]:
    """Whether a sound is heard (`silent`, `faint`, `quiet`, or `heard`), with the reason in a sentence where it is not simply heard."""
    power = sound.mean_power
    loudest = float(db(moving(power, 40).max()))
    heard = sound.seconds - sum(one["end"] - one["start"] for one in quiet)
    if loudest < SILENT:
        return "silent", "There is no sound in it" + ("." if loudest <= -119 else f": its loudest moment is {loudest:.0f} dBFS.")
    if loudest < FAINT:
        return "faint", f"It is next to silent: its loudest moment is {loudest:.0f} dBFS, which nobody hears at a normal volume."
    if sound.seconds > LONG and heard < SHARE * sound.seconds:
        return "faint", f"It is silent but for {heard:.1f} s of its {sound.seconds:.0f} s."
    level = loudest if lufs is None else lufs
    if level < QUIET_LUFS:
        return "quiet", f"It is quiet, at {level:.1f} {'dBFS' if lufs is None else 'LUFS'}."
    return "heard", ""


def wording(sound: Sound, facts: dict[str, Any]) -> str:
    """One sentence on what the sound is like, from the numbers: how loud, how even, where its weight is, its beat, and its shape."""
    lufs = facts["lufs"]
    loud = "Loud" if lufs is None or lufs > -11 else "At a finished video's level" if lufs > -17 else "Moderately loud" if lufs > -24 else "Quiet"
    if lufs is None:
        loud = "Too short for a loudness figure"
    low, mid, high = (facts["balance"][one] for one in ("low", "mid", "high"))
    weight = ("nearly all bass" if low > 90 else "bass-heavy" if low > 65 else "bright" if high > 25
              else "all in the middle, no bass" if low < 3 else "full from low to high" if high > 3 else "warm, little on top")
    spread = facts["lra"] or 0
    even = "even" if spread < 4 else "with some swell" if spread < 10 else "with wide swings from soft to loud"
    busy = facts["onsets_per_second"]
    motion = "sustained, with hardly an onset" if busy < 0.25 else "sparse" if busy < 1 else "busy" if busy > 5 else "steady in its onsets"
    flat = np.exp(np.log(np.maximum(sound.bands.mean(axis=0), 1e-14)).mean()) / max(float(sound.bands.mean()), 1e-14)
    kind = "noise-like" if flat > 0.25 else "tonal" if flat < 0.05 else "mixed tone and noise"
    said = [loud, weight, kind, even, motion]
    rows = [one["level_db"] for one in facts["sections"]]
    if len(rows) >= 4:
        quarter = max(1, len(rows) // 4)
        first, last, top = np.mean(rows[:quarter]), np.mean(rows[-quarter:]), int(np.argmax(rows))
        at = clock(facts["sections"][top]["start"])
        if rows[top] - max(first, last) > 6:
            said.append(f"rises to its loudest near {at} and falls again")
        elif last - first > 6:
            said.append(f"builds, loudest near {at}")
        elif first - last > 6:
            said.append("fades away")
        else:
            said.append("ends about as loud as it starts")
    return ", ".join(said) + "."


def facts_of(path: Path, stream: dict[str, Any], cues: list[Cue], *, live: bool = False) -> tuple[dict[str, Any], Sound]:
    """Everything this script says of one sound, as data, with the rows the picture is drawn from.

    `live` is a recording of a page, which ends where the recording does, so
    a hard stop at its end says nothing.
    """
    with ThreadPoolExecutor(1) as beside:
        measuring = beside.submit(measure, str(path), [])
        sound = study(path, stream)
        levels = measuring.result()
    # Under -70 LUFS, and in under 0.4 s, the measure gates everything and its figure says nothing
    if levels["lufs"] is not None and levels["lufs"] <= -70:
        levels["lufs"] = None
    new = novelty(sound)
    starts, strength = onsets(sound, new)
    quiet = silences(sound)
    power = sound.power.mean(axis=0)
    if live and len(heard := np.flatnonzero(db(sound.mean_power) > FLOOR)):
        # Where a page starts a file part way in, the browser's own start is a step
        sound.clicks = [at for at in sound.clicks if at > heard[0] / HOPS + 0.1]
    facts: dict[str, Any] = {
        "file": str(path), "seconds": round(sound.seconds, 2), "channels": sound.channels, "sample_rate": sound.rate,
        "codec": stream.get("codec_name"),
        **{name: levels.get(name) for name in ("lufs", "lra", "true_peak_db", "mean_db")},
        "dc_offset": [round(one, 4) + 0.0 for one in sound.offset],
        "clipped": {"count": len(sound.clipped), "at": [round(one, 2) for one in sound.clipped[:8]]},
        "clicks": {"count": len(sound.clicks), "at": [round(one, 3) for one in sound.clicks[:20]]},
        "dropouts": {"count": len(sound.dropouts), "at": [{"start": round(a, 3), "ms": round(1000 * (b - a))} for a, b in sound.dropouts[:20]]},
        "silences": quiet, "jumps": jumps(sound), "balance": shares(sound.parts),
        "onsets_per_second": round(len(starts) / max(0.5, sound.seconds), 2),
        "tempo": tempo(new, len(starts)), "key": key(sound.chroma), "sections": sections(sound, starts),
    }
    if sound.power.shape[1] == 2:
        both = math.sqrt(float(power[0] * power[1]))
        facts["stereo"] = {
            "left_minus_right_db": round(float(db(power[0]) - db(power[1])), 1),
            "correlation": round(float(sound.cross.mean()) / both, 2) if both > 1e-12 else None,
        }
    facts["state"], reason = judged(sound, levels.get("lufs"), quiet)
    facts["warnings"] = warnings_of(sound, facts, reason, live)
    if facts["state"] in ("silent", "faint"):
        facts["error"] = reason
    facts["sounds_like"] = wording(sound, facts) if facts["state"] != "silent" else "Silence."
    if cues:
        facts["cues"] = cue_facts(sound, cues, starts, strength)
    return facts, sound


def warnings_of(sound: Sound, facts: dict[str, Any], reason: str, live: bool) -> list[str]:
    """What a person would complain of, each in a sentence with what would mend it."""
    said = []
    if facts["state"] in ("silent", "faint"):
        return said
    if facts["state"] == "quiet":
        gain = TARGET_LUFS - (float(db(moving(sound.mean_power, 40).max())) if facts["lufs"] is None else facts["lufs"])
        limiter = leveled(None, TARGET_LUFS).partition(",")[2]
        said.append(f"{reason} " + (
            f"Raise what the page plays by {gain:.0f} dB, a gain of {10 ** (gain / 20):.1f}." if live else
            f"Raise it by {gain:.1f} dB, with a limiter: ffmpeg -i IN -af \"volume={gain:.1f}dB,{limiter}\" OUT")
            + (" That raises its noise as much: a louder take or render is better." if gain > 20 else ""))
    small = float(db(moving(sound.parts[:, 1:].sum(axis=1), 40).max()))
    if small < FAINT or facts["balance"]["low"] > 95:
        said.append(f"{facts['balance']['low']}% of it is under 200 Hz, which a phone or a laptop hardly plays: there it is close to silent. "
                    "Give it something in the middle.")
    peak = facts["true_peak_db"]
    if facts["clipped"]["count"]:
        said.append(f"It clips in {counted(facts['clipped']['count'], 'place')}, first at {clock(facts['clipped']['at'][0], 2)}: lower the mix before it is written.")
    elif peak is not None and peak > -0.5:
        said.append(f"Its true peak is {peak:+.1f} dB, so an encoder may clip it: keep it under -1 dB.")
    if max(abs(one) for one in sound.offset) > 0.01:
        said.append(f"It has a DC offset of {max(sound.offset, key=abs):+.3f}: take it out with a high-pass at 20 Hz.")
    if stereo := facts.get("stereo"):
        lean = stereo["left_minus_right_db"]
        if abs(lean) > 40:
            said.append(f"Only the {'left' if lean > 0 else 'right'} channel has sound.")
        elif abs(lean) > 5:
            said.append(f"It leans {'left' if lean > 0 else 'right'} by {abs(lean):.0f} dB.")
        if stereo["correlation"] is not None and stereo["correlation"] < -0.2 and abs(lean) < 20:
            said.append(f"Its channels are out of phase (correlation {stereo['correlation']}): on a phone, which adds them, they cancel.")
    if facts["dropouts"]["count"]:
        first = facts["dropouts"]["at"][0]
        said.append(f"It drops out {counted(facts['dropouts']['count'], 'time')}, first at {clock(first['start'], 2)} for {first['ms']} ms, "
                    "unless the stutter is meant." + (" A machine too busy to play the page leaves the same gaps." if live else ""))
    if number := facts["clicks"]["count"]:
        said.append(f"It clicks at {', '.join(clock(one, 2) for one in facts['clicks']['at'][:6])}" + (f" and {number - 6} more" if number > 6 else "")
                    + ": a cut or a start away from zero.")
    ending = float(db(sound.mean_power[-3:].mean()))
    if not live and ending > -30 and sound.seconds > 2:
        said.append(f"It stops dead, still at {ending:.0f} dBFS: right for a loop, and otherwise it wants a fade.")
    return said


# ---------------------------------------------------------------- the picture

INK = {"page": (25, 25, 25), "panel": (17, 18, 20), "line": (56, 57, 60), "text": (240, 240, 238), "soft": (170, 170, 166),
       "wave": (51, 140, 237), "peak": (28, 76, 132), "cue": (242, 166, 0), "bad": (235, 98, 99)}
# One hue from the panel's black to near white, so brighter is always louder
HEAT = ((0.0, INK["panel"]), (0.25, (14, 48, 98)), (0.5, (27, 100, 190)), (0.75, (106, 171, 241)), (1.0, (232, 243, 255)))


def pooled(rows: np.ndarray, width: int, how: Any) -> np.ndarray:
    """Rows of a measurement brought to `width` columns, each `how` (such as `np.max`) of the rows that fall in it."""
    edges = np.linspace(0, len(rows), width + 1)
    return np.stack([how(rows[int(a):max(int(a) + 1, math.ceil(b))], axis=0) for a, b in zip(edges[:-1], edges[1:])])


def draw(path: Path, sound: Sound, facts: dict[str, Any], title: str) -> None:
    """Draw the sound: its waveform (peaks behind, the mean level in front) over its spectrogram, on one time axis.

    Silences are shaded and named, cues are lines through both, and clicks,
    dropouts, and clipping are ticks on the waveform's upper edge.
    """
    from PIL import Image, ImageDraw, ImageFont

    def face(size: int, heavy: bool = False) -> Any:
        try:
            return ImageFont.truetype(INTER_BLACK if heavy else font_file("Inter"), size)
        except OSError:
            return ImageFont.load_default(size)

    width, left, right = 1200, 52, 1184
    span = right - left
    wave_top, wave_height, heat_height = 104, 190, 290
    heat_top = wave_top + wave_height + 14
    bottom = heat_top + heat_height
    image = Image.new("RGB", (width, bottom + 46), INK["page"])
    pen = ImageDraw.Draw(image)
    small, text = face(13), face(15)

    def x(seconds: float) -> float:
        return left + span * min(1.0, max(0.0, seconds / sound.seconds))

    pen.text((left, 14), title, font=face(20, True), fill=INK["text"])
    peak = facts["true_peak_db"]
    line = [clock(sound.seconds, 1), "no loudness" if facts["lufs"] is None else f"{facts['lufs']:.1f} LUFS",
            "no peak" if peak is None else f"{peak:+.1f} dB true peak",
            "low {low}%  middle {mid}%  high {high}%".format(**facts["balance"])]
    if facts["tempo"]["bpm"]:
        line.append(f"about {facts['tempo']['bpm']:.0f} bpm")
    pen.text((left, 42), "   ".join(line), font=text, fill=INK["soft"])
    pen.rectangle((left, wave_top, right, wave_top + wave_height), fill=INK["panel"])

    middle, half = wave_top + wave_height / 2, wave_height / 2 - 6
    low = pooled(sound.low_high[:, 0], span, np.min)
    high = pooled(sound.low_high[:, 1], span, np.max)
    level = np.sqrt(pooled(sound.mean_power, span, np.mean))
    for column in range(span):
        at = left + column
        pen.line((at, middle - half * min(1, high[column]), at, middle - half * max(-1, low[column])), fill=INK["peak"])
        pen.line((at, middle - half * level[column], at, middle + half * level[column]), fill=INK["wave"])
    for mark in (-6, -18):
        for side in (-1, 1):
            y = middle + side * half * 10 ** (mark / 20)
            pen.line((left, y, right, y), fill=INK["line"])
        pen.text((left - 8, middle - half * 10 ** (mark / 20)), f"{mark} dB", font=small, fill=INK["soft"], anchor="rm")

    heat = db(pooled(sound.bands, span, np.mean)).T[::-1]
    top = float(heat.max())
    shade = np.clip((heat - (top - 72)) / 72, 0, 1) if top > -100 else np.zeros_like(heat)
    stops = [one for one, _ in HEAT]
    colors = np.stack([np.interp(shade, stops, [ink[c] for _, ink in HEAT]) for c in range(3)], axis=-1).astype(np.uint8)
    image.paste(Image.fromarray(colors).resize((span, heat_height), Image.Resampling.BILINEAR), (left, heat_top))
    for hertz, label in ((50, "50 Hz"), (200, "200"), (1000, "1 kHz"), (4000, "4"), (12000, "12")):
        y = bottom - heat_height * math.log(hertz / BAND_LOW) / math.log(BAND_HIGH / BAND_LOW)
        pen.line((left - 5, y, left, y), fill=INK["soft"])
        pen.text((left - 8, y), label, font=small, fill=INK["soft"], anchor="rm")

    for one in facts["silences"]:
        a, b = x(one["start"]), x(one["end"])
        pen.rectangle((a, wave_top, max(a + 1, b), wave_top + wave_height), outline=INK["line"])
        if b - a > 60:
            pen.text(((a + b) / 2, wave_top + wave_height - 14), "silent", font=small, fill=INK["soft"], anchor="mm")
    bad = [("clip", at) for at in sound.clipped] + [("click", at) for at in sound.clicks] + [("gap", at) for at, _ in sound.dropouts]
    edge = -100.0
    for name, at in sorted(bad, key=lambda one: one[1])[:400]:
        pen.line((x(at), wave_top, x(at), wave_top + 12), fill=INK["bad"], width=2)
        if x(at) - edge > 64:
            edge = x(at)
            pen.text((edge + 4, wave_top + 1), name, font=small, fill=INK["bad"])

    step = next((one for one in (0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1200) if sound.seconds / one <= 14), 3600)
    for tick in np.arange(0, sound.seconds + 1e-6, step):
        pen.line((x(tick), bottom, x(tick), bottom + 6), fill=INK["soft"])
        pen.text((x(tick), bottom + 18), clock(float(tick), 1 if step < 1 else 0), font=small, fill=INK["soft"], anchor="mm")
    rows = [-100.0, -100.0]
    for cue in sorted(facts.get("cues", []), key=lambda one: one["at"]):
        if "problem" in cue:
            continue
        at = x(cue["at"])
        pen.line((at, wave_top - 4, at, bottom), fill=INK["cue"], width=2)
        label = f"{cue['name']} {clock(cue['at'], 0 if float(cue['at']).is_integer() else 1)}"
        wide = pen.textlength(label, font=small)
        start = min(at + 3, right - wide)
        row = next((one for one in (1, 0) if start > rows[one] + 8), 1)
        rows[row] = start + wide
        pen.text((start, wave_top - 38 + 18 * row), label, font=small, fill=INK["text"])
        pen.line((at, wave_top - 36 + 18 * row, at, wave_top), fill=INK["cue"], width=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


# ---------------------------------------------------------------- a page

# Where a published page may load scripts, style sheets, and fonts from (`moody/ui.json`, `artifact`)
LIBRARIES = "https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://unpkg.com"
SCRIPTS = f"{LIBRARIES} https://cdn.tailwindcss.com https://code.jquery.com"
CHROME = "/opt/hyperframes/chrome/chrome"
STUDIO_PYTHON = "/opt/studio/venv/bin/python"
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
         "--autoplay-policy=document-user-activation-required"]
BUTTONS = """() => [...document.querySelectorAll('button, a[href], [role=button], [onclick], input[type=button], input[type=submit], audio, video')]
  .slice(0, 8).map((e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' "' + (e.innerText || e.value || '').trim().slice(0, 30) + '"')"""

# Run in the page's document before its own scripts. A second output beside each AudioContext's destination, and the
# stream of each media element the page may read, are recorded as uncompressed samples (MediaRecorder's PCM, whose
# times keep a suspension as a gap). Nothing the page made is replaced: it plays as it would without this.
RECORDER = r"""
(() => {
  if (window.__cutroomStop) return;
  // The way out to the harness may be put in place after the page's first scripts have run
  const waiting = [];
  const flush = () => { while (waiting.length && window.__cutroomListen) window.__cutroomListen(waiting.shift()); };
  const tell = (kind, more) => { waiting.push(JSON.stringify({ kind, wall: performance.timeOrigin + performance.now(), ...more })); flush(); };
  setInterval(flush, 50);
  const recorders = [];
  let made = 0;
  const base64 = (buffer) => new Promise((done) => {
    const read = new FileReader();
    read.onload = () => done(String(read.result).split(',')[1] ?? '');
    read.readAsDataURL(new Blob([buffer]));
  });
  const record = (stream, facts, began) => {
    const id = ++made;
    const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=pcm' });
    let chain = Promise.resolve();
    recorder.ondataavailable = (event) => {
      if (event.data.size) chain = chain.then(async () => tell('chunk', { id, frame: self.name + performance.timeOrigin, data: await base64(event.data), began: began() }));
    };
    const ended = new Promise((done) => { recorder.onstop = () => chain.then(done); });
    recorders.push({ recorder, ended });
    tell('stream', { id, frame: self.name + performance.timeOrigin, ...facts });
    recorder.start(400);
  };

  const taps = new Map();
  const numbers = new Map();
  const context = (made) => {
    if (numbers.has(made)) return numbers.get(made);
    const id = numbers.size + 1;
    numbers.set(made, id);
    const say = () => tell('context', { id, state: made.state });
    made.addEventListener('statechange', say);
    say();
    return id;
  };
  const tap = (ctx) => {
    if (taps.has(ctx)) return taps.get(ctx);
    const id = context(ctx);
    const out = new MediaStreamAudioDestinationNode(ctx);
    taps.set(ctx, out);
    const from = ctx.currentTime;
    let start = null;
    const settle = () => { if (start === null && ctx.state === 'running') start = performance.timeOrigin + performance.now() - (ctx.currentTime - from) * 1000; return start; };
    ctx.addEventListener('statechange', settle);
    settle();
    record(out.stream, { source: 'context', context: id }, settle);
    return out;
  };
  for (const name of ['AudioContext', 'webkitAudioContext']) {
    if (!window[name]) continue;
    window[name] = new Proxy(window[name], { construct(target, args, self) { const ctx = Reflect.construct(target, args, self); context(ctx); return ctx; } });
  }
  const speakers = (to) => to instanceof AudioDestinationNode && !(to.context instanceof OfflineAudioContext);
  const { connect, disconnect } = AudioNode.prototype;
  AudioNode.prototype.connect = function (to, ...rest) {
    const result = connect.call(this, to, ...rest);
    if (speakers(to)) connect.call(this, tap(to.context), ...rest.slice(0, 1));
    return result;
  };
  AudioNode.prototype.disconnect = function (to, ...rest) {
    const result = to === undefined && !rest.length ? disconnect.call(this) : disconnect.call(this, to, ...rest);
    if (speakers(to) && taps.has(to.context)) { try { disconnect.call(this, taps.get(to.context), ...rest); } catch {} }
    return result;
  };

  const elements = new Map();
  const address = (el) => el.currentSrc || el.src || el.querySelector?.('source[src]')?.src || '';
  const foreign = (el) => {
    if (el.srcObject || el.crossOrigin !== null) return false;
    try { const url = new URL(address(el), document.baseURI); return /^(https?|file):$/.test(url.protocol) && url.origin !== self.origin; } catch { return false; }
  };
  const routed = (el) => {
    const known = watch(el);
    known.routed = true;
    tell('element', { ...state(el, known), event: 'routed' });
  };
  const state = (el, known) => ({
    id: known.id, frame: self.name + performance.timeOrigin, src: address(el), at: el.currentTime, rate: el.playbackRate, gain: el.muted ? 0 : el.volume,
    playing: !el.paused && !el.ended && el.readyState > 2, foreign: foreign(el), routed: known.routed, crossorigin: el.crossOrigin,
    decoded: el.webkitAudioDecodedByteCount ?? null, tag: el.tagName.toLowerCase(), error: el.error ? el.error.message || 'code ' + el.error.code : null,
  });
  const watch = (el) => {
    if (elements.has(el)) return elements.get(el);
    const known = { id: elements.size + 1, routed: false, began: null, stream: null, recorded: new WeakSet() };
    elements.set(el, known);
    const listen = () => {
      if (known.routed || foreign(el) || !address(el) && !el.srcObject) return;
      try {
        if (!known.stream) { known.stream = el.captureStream(); known.stream.addEventListener('addtrack', listen); }
        for (const track of known.stream.getAudioTracks()) {
          if (known.recorded.has(track)) continue;
          known.recorded.add(track);
          known.began = null;
          record(new MediaStream([track]), { source: 'element', element: known.id }, () => known.began);
        }
      } catch (error) { tell('note', { text: 'an element could not be recorded: ' + error }); }
    };
    for (const event of ['playing', 'pause', 'waiting', 'seeking', 'seeked', 'ended', 'ratechange', 'volumechange', 'emptied', 'error']) {
      el.addEventListener(event, () => {
        if (event === 'playing') { known.began ??= performance.timeOrigin + performance.now(); listen(); }
        tell('element', { ...state(el, known), event });
      });
    }
    listen();
    return known;
  };
  for (const event of ['play', 'playing', 'error']) document.addEventListener(event, (e) => {
    const el = e.target instanceof HTMLSourceElement ? e.target.parentElement : e.target;
    if (el instanceof HTMLMediaElement) { const known = watch(el); tell('element', { ...state(el, known), event: e.target === el ? event : 'error', failed: e.target.src }); }
  }, true);
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    const known = watch(this);
    const promise = play.call(this);
    promise.catch((error) => tell('refused', { id: known.id, src: address(this), text: error.name + ': ' + error.message }));
    return promise;
  };
  const wrap = AudioContext.prototype.createMediaElementSource;
  AudioContext.prototype.createMediaElementSource = function (el) { const node = wrap.call(this, el); routed(el); return node; };
  window.MediaElementAudioSourceNode = new Proxy(window.MediaElementAudioSourceNode, { construct(target, args, self) { const node = Reflect.construct(target, args, self); routed(node.mediaElement); return node; } });
  setInterval(() => { for (const [el, known] of elements) if (!el.paused) tell('element', { ...state(el, known), event: 'beat' }); }, 200);

  for (const event of ['pointerdown', 'keydown']) window.addEventListener(event, (e) => { if (e.isTrusted) tell('press', { wall: performance.timeOrigin + e.timeStamp }); }, true);
  document.addEventListener('securitypolicyviolation', (e) => tell('blocked', { directive: e.effectiveDirective, address: e.blockedURI }));
  Object.defineProperty(window, '__cutroomStop', { value: async () => {
    for (const [el, known] of elements) tell('element', { ...state(el, known), event: 'stop' });
    for (const [ctx, id] of numbers) tell('context', { id, state: ctx.state, tapped: taps.has(ctx) });
    for (const { recorder } of recorders) if (recorder.state !== 'inactive') recorder.stop();
    await Promise.all(recorders.map((one) => one.ended));
    flush();
    return waiting.length === 0;
  } });
})();
"""

TYPES = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg", ".oga": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac",
         ".m4a": "audio/mp4", ".aac": "audio/aac", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
         ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".svg": "image/svg+xml",
         ".avif": "image/avif", ".glb": "model/gltf-binary", ".json": "application/json"}


class Storage(BaseHTTPRequestHandler):
    """Serves the frame at `/`, a page with a query at `/page`, and each of `--media` at `/media/NAME`, as the studio's storage does: typed, open to any origin, a range as a 206."""

    protocol_version = "HTTP/1.1"
    frame = b""
    inner = b""
    media: dict[str, str] = {}

    def log_message(self, *_: Any) -> None:
        """Says nothing for a request."""

    def do_GET(self) -> None:
        """Answers one request."""
        path = self.path.split("?")[0]
        file = Path(self.media[name]) if (name := path.removeprefix("/media/")) in self.media and path.startswith("/media/") else None
        if file is None:
            said = {"/": self.frame, "/page": self.inner}.get(path, b"")
            self.send_response(200 if said or path == "/" else 204 if path == "/favicon.ico" else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(said)))
            self.end_headers()
            self.wfile.write(said)
            return
        size = file.stat().st_size
        asked = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end = 0, size - 1
        if asked and any(asked.groups()):
            first, last = asked.groups()
            start = int(first) if first else max(0, size - int(last))
            end = min(size - 1, int(last)) if first and last else size - 1
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(206 if asked else 200)
        self.send_header("Content-Type", TYPES.get(file.suffix.lower(), "application/octet-stream"))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if asked:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with file.open("rb") as reading:
                reading.seek(start)
                left = end - start + 1
                while left and (part := reading.read(min(left, 1 << 18))):
                    self.wfile.write(part)
                    left -= len(part)
        except (BrokenPipeError, ConnectionResetError):
            # A browser that seeks drops the rest of the answer it was reading
            self.close_connection = True


def attribute(value: str) -> str:
    """A string as the value of a double-quoted HTML attribute."""
    return value.replace("&", "&amp;").replace('"', "&quot;")


def queried(page: str) -> tuple[str, str]:
    """A page file as it is named to the command: its path, and the query after it, `?` and all, or nothing."""
    path, mark, query = page.partition("?")
    return (page, "") if not mark or Path(page).is_file() else (path, mark + query)


def framed(page: str, media: dict[str, str], query: str = "") -> tuple[str, str]:
    """The document the studio runs a published page in (`moody/web/src/studio/ui/sandbox.ts`): a sandboxed frame with the page's policy, its files' names written as their addresses.

    The studio puts a second, empty frame around this one, which only keeps a
    link from leading away and changes nothing a page can hear. The recorder
    is written into the document, since a script Chrome is told to run first
    in every frame may come after the first ones of a sandboxed frame.

    Returns that frame's surroundings and the document in it. The first holds
    the second, as the studio's does; with a `query` it fetches it from `/page`
    instead, since a document held in an attribute has no address to read one from.
    """
    files = " ".join(media.values())
    policy = "; ".join((
        "default-src 'none'", f"script-src 'unsafe-inline' 'wasm-unsafe-eval' {SCRIPTS}", f"style-src 'unsafe-inline' {SCRIPTS} https://fonts.googleapis.com",
        f"img-src data: blob: {files}", f"media-src data: blob: {files}", f"font-src data: https://fonts.gstatic.com {LIBRARIES}",
        "frame-src 'none'", "form-action 'none'", "base-uri 'none'",
    ))
    page = MEDIA_REFERENCE.sub(lambda found: media.get(found[1], found[0]), page)
    inner = (f'<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{attribute(policy)}">'
             f'<meta name="color-scheme" content="light"><script>{RECORDER}</script></head><body>{page}</body></html>')
    holds = f'src="/page{attribute(query)}"' if query else f'srcdoc="{attribute(inner)}"'
    return ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{height:100%;margin:0}iframe{display:block;width:100%;height:100%;border:0}</style>'
            f'</head><body><iframe sandbox="allow-scripts" allow="midi" {holds}></iframe></body></html>'), inner


def served(page: str | None, media: dict[str, str]) -> tuple[ThreadingHTTPServer, str, dict[str, str]]:
    """A server of a page's frame (`framed`) and its library files, running, with its address and each file's."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Storage)
    root = f"http://127.0.0.1:{server.server_port}"
    addresses = {name: f"{root}/media/{name}" for name in media}
    Storage.media = media
    if page:
        path, query = queried(page)
        frame, inner = framed(Path(path).read_text(encoding="utf-8", errors="replace"), addresses, query)
        Storage.frame, Storage.inner = frame.encode(), inner.encode()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, root, addresses


def chrome(playwright: Any, note: Callable[[str, str], None]) -> Any:
    """The image's Chrome, else Playwright's own, started; the script ends, saying why, where neither starts."""
    from playwright.sync_api import Error

    path = os.environ.get("CHROME") or (CHROME if Path(CHROME).exists() else None)
    said = ""
    # Chrome's own sandbox needs a user that is not root and a machine that lets it make namespaces
    for sandbox in (True, False) if os.geteuid() else (False,):
        try:
            return playwright.chromium.launch(executable_path=path, args=FLAGS, chromium_sandbox=sandbox)
        except Error as error:
            said = str(error).strip().splitlines()[0]
            note("launch", said)
    raise SystemExit(f"Chrome did not start: {said}")


def record_page(spec: dict[str, Any]) -> None:
    """Open the page in Chrome, press what starts it, and leave what it sent out in the folder `spec` names.

    Run by the Python that has Playwright (`page_python`), in a process of its
    own: `events.json` holds what the page told of its contexts, elements, and
    errors, and each `N.webm` the samples of one of them.
    """
    from playwright.sync_api import Error, sync_playwright

    folder = Path(spec["folder"])
    events: list[dict[str, Any]] = []
    names: dict[str, int] = {}

    def heard(_: Any, said: str) -> None:
        event = json.loads(said)
        if event["kind"] in ("stream", "chunk"):
            event["file"] = names.setdefault(f"{event.pop('frame')}/{event['id']}", len(names) + 1)
        if event["kind"] == "chunk":
            with (folder / f"{event['file']}.webm").open("ab") as out:
                out.write(base64.b64decode(event.pop("data")))
        events.append(event)

    def note(kind: str, text: str) -> None:
        events.append({"kind": kind, "wall": time.time() * 1000, "text": text})

    server, root, addresses = served(spec["page"], spec["media"])
    with sync_playwright() as p:
        browser = chrome(p, note)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.expose_binding("__cutroomListen", heard)
        if not spec["page"]:
            page.add_init_script(RECORDER)
        page.on("console", lambda said: note("console", said.text) if said.type == "error" else note("aside", said.text))
        page.on("pageerror", lambda error: note("exception", str(error)))
        page.on("requestfailed", lambda request: note("failed", f"{request.url} ({request.failure})"))
        try:
            page.goto(f"{root}/" if spec["page"] else spec["url"], wait_until="load", timeout=30000)
            target = page.main_frame.child_frames[0] if spec["page"] else page.main_frame
            page.wait_for_timeout(400)
            note("ready", "")
            if spec["click"]:
                try:
                    target.locator(spec["click"]).first.click(timeout=8000)
                except Error as error:
                    note("unpressed", f"{str(error).strip().splitlines()[0]} The page has: {', '.join(target.evaluate(BUTTONS)) or 'nothing to press'}.")
            if spec["key"]:
                if not spec["click"]:
                    target.evaluate("() => { document.body.tabIndex = -1; document.body.focus(); }")
                page.keyboard.press(spec["key"])
            if not any(one["kind"] == "unpressed" for one in events):
                # More than is measured: a page's sound begins after the press, and the recording's own end is not to be heard as one
                page.wait_for_timeout(1000 * (spec["seconds"] + STARTS) + 500)
            if target.evaluate("() => window.__cutroomStop?.()") is not True:
                note("trouble", "the page could not be recorded.")
            for frame in page.frames:
                if frame not in (target, page.main_frame):
                    frame.evaluate("() => window.__cutroomStop?.()")
            page.wait_for_timeout(100)
            for address in {one["src"] for one in events if one["kind"] == "element" and one["foreign"] and one["src"].startswith("http")}:
                name = next((name for name, known in addresses.items() if known == address), None)
                kept = Path(spec["media"][name]) if name else folder / f"foreign-{len(names) + len(events)}"
                if not name:
                    kept.write_bytes(page.context.request.get(address, timeout=20000).body())
                events.append({"kind": "source", "wall": 0, "src": address, "path": str(kept)})
        except Error as error:
            note("trouble", str(error).strip().splitlines()[0])
        browser.close()
    server.shutdown()
    (folder / "events.json").write_text(json.dumps(events), encoding="utf-8")


def page_python() -> str:
    """The Python that has Playwright: this one, else the studio's, which every image carries; the script ends where neither does."""
    for python in dict.fromkeys((sys.executable, STUDIO_PYTHON, shutil.which("python3") or "")):
        if python and shutil.which(python) and capture(python, "-c", "import playwright, numpy").returncode == 0:
            return python
    sys.exit("cutroom listen: no Python here has Playwright, which drives Chrome for --page.")


def samples_of(path: Path, rate: int) -> np.ndarray:
    """A file's sound as stereo samples at `rate`, a stretch missing from its times (a suspended context) left as silence.

    A mono sound is given whole to both sides, as a browser does; FFmpeg would lower it by 3 dB.
    """
    channels = min(2, int(stream_of(path).get("channels") or 2))
    done = subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0",
         "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=False)
    held = np.frombuffer(done.stdout[: len(done.stdout) // (4 * channels) * 4 * channels], np.float32).reshape(-1, channels)
    return np.nan_to_num(np.broadcast_to(held, (len(held), 2)))


def lay(mix: np.ndarray, samples: np.ndarray, at: int) -> None:
    """Add samples to the mix from sample `at` on, the part that falls outside it left out."""
    start, end = max(0, at), min(len(mix), at + len(samples))
    if end > start:
        mix[start:end] += samples[start - at:end - at]


def loudness_over(told: list[dict[str, Any]], walls: np.ndarray) -> np.ndarray:
    """An element's volume at each time, 0 where it is muted, from what it told: it holds until the next change."""
    at = np.searchsorted([one["wall"] for one in told], walls, "right") - 1
    return np.array([one["gain"] for one in told], np.float32)[np.maximum(0, at)]


def played(told: list[dict[str, Any]]) -> list[tuple[float, float, float, float]]:
    """The stretches an element played, each as when it began and ended and where in its file, and how fast.

    An element from another origin plays for the person but may not be read,
    so what it sent out is its own file from the place it said it was at. The
    times it tells are a few milliseconds apart from the sound's, so a
    stretch goes on until the two differ by 0.15 s: a seek or a stall.
    """
    found: list[tuple[float, float, float, float]] = []
    run: list[float] | None = None
    for one in told:
        moved = run and abs(run[2] + (one["wall"] - run[0]) / 1000 * run[3] - one["at"]) < 0.15 and one["rate"] == run[3]
        if run and (moved or not one["playing"]):
            run[1] = one["wall"] if moved else run[1]
        if run and (not moved or not one["playing"]):
            found.append((run[0], run[1], run[2], run[3]))
            run = None
        if run is None and one["playing"]:
            run = [one["wall"], one["wall"], one["at"], one["rate"]]
    if run:
        found.append((run[0], run[1], run[2], run[3]))
    return [one for one in found if one[1] > one[0]]


def assembled(events: list[dict[str, Any]], folder: Path, start: float, seconds: float, rate: int = 48000) -> np.ndarray:
    """What came out of the page's speakers from `start` on: every context's output, and every element's that did not go into one, at its volume."""
    mix = np.zeros((max(1, round(seconds * rate)), 2), np.float32)
    elements: dict[int, list[dict[str, Any]]] = {}
    for one in events:
        if one["kind"] == "element":
            elements.setdefault(one["id"], []).append(one)
    routed = {name for name, told in elements.items() if told[-1]["routed"]}
    for stream in (one for one in events if one["kind"] == "stream"):
        told = elements.get(stream.get("element", 0), [])
        began = next((one["began"] for one in events if one["kind"] == "chunk" and one["file"] == stream["file"] and one["began"]), None)
        if began is None or stream.get("element") in routed:
            continue
        samples = samples_of(folder / f"{stream['file']}.webm", rate)
        began = max(began, stream["wall"]) if told else began
        if told and len(samples):
            samples = samples * loudness_over(told, began + np.arange(len(samples)) * 1000 / rate)[:, None]
        lay(mix, samples, round((began - start) / 1000 * rate))
    files = {one["src"]: Path(one["path"]) for one in events if one["kind"] == "source"}
    for name, told in elements.items():
        source = next((one["src"] for one in told if one["foreign"] and one["src"] in files), None)
        if name in routed or source is None or not any(one["decoded"] for one in told):
            continue
        whole = samples_of(files[source], rate)
        for began, ended, at, pace in played([one for one in told if one["src"] == source]):
            wanted = at * rate + np.arange(int((ended - began) / 1000 * rate)) * pace
            part = whole[wanted[wanted < len(whole)].astype(int)]
            lay(mix, part * loudness_over(told, began + np.arange(len(part)) * 1000 / rate)[:, None], round((began - start) / 1000 * rate))
    return mix


def own_start(events: list[dict[str, Any]], start: float, first: float) -> float:
    """How long after the press, in seconds, the page's own sound begins: 0:00 of the file it plays, where the page starts at that, or the `first` sound, whichever is earlier.

    The file's own place tells more than the first sound does, since a song
    may open in silence.
    """
    elements: dict[int, list[dict[str, Any]]] = {}
    for one in events:
        if one["kind"] == "element":
            elements.setdefault(one["id"], []).append(one)
    opened = [stretches[0] for told in elements.values() if (stretches := played(told))]
    begun = [(began - 1000 * at / pace - start) / 1000 for began, _, at, pace in opened if pace > 0 and at < 0.5]
    return max(0.0, min([first, *begun]))


def named(text: str) -> str:
    """An address, or a message with one in it, as the page wrote it: a library file by its name, and cut short."""
    return re.sub(r"http://127\.0\.0\.1:\d+/media/([a-z0-9_-]+)", r"moody-media://\1", text)[:240]


def causes(events: list[dict[str, Any]], pressed: bool, studio: bool) -> list[str]:
    """Why a page is silent, each in a sentence with its remedy, the surest first."""
    said = []
    last = {one["id"]: one for one in events if one["kind"] == "element"}
    contexts = {one["id"]: one for one in events if one["kind"] == "context"}
    for one in last.values():
        if one["routed"] and one["foreign"]:
            said.append(f"The <{one['tag']}> of {named(one['src'])} goes into Web Audio without crossorigin=\"anonymous\". The file is from another "
                        "origin, so the browser hands Web Audio silence: write crossorigin=\"anonymous\" on the element, before its src.")
    for one in events:
        if one["kind"] == "blocked" and re.match(r"(media|connect)-src", one["directive"]):
            place = named(one["address"])
            said.append(f"The page's fetch of {place} was refused: a published page has no network. Play it with an <audio crossorigin=\"anonymous\"> element, "
                        "into createMediaElementSource where Web Audio needs it." if one["directive"].startswith("connect") else
                        f"The page loads sound from {place}, which a published page may not. Address it as moody-media://NAME and give the file with --media.")
        elif one["kind"] == "refused" and not one["text"].startswith("AbortError"):
            said.append(f"The browser refused to play {named(one['src']) or 'an element with no source'}: {one['text']}")
        elif one["kind"] == "element" and one["error"]:
            said.append(f"{named(one['src'])} could not be played: {one['error']}")
    held = [one for one in contexts.values() if one["state"] == "suspended"]
    if held:
        said.append("Its AudioContext stayed suspended, so nothing in it played: call resume() on it in the handler of the press."
                    if pressed else "Its AudioContext is suspended, as a browser keeps it until the person presses something: name what they press with --click or --key.")
    if any(one["gain"] == 0 and one["playing"] for one in last.values()):
        said.append("An element plays, but it is muted or at volume 0.")
    if not said and any(one["state"] == "running" and one.get("tapped") for one in contexts.values()):
        said.append("Its Web Audio ran and sent out zeros: a gain left at 0, a source never started, or an empty buffer.")
    elif not said and contexts:
        said.append("It made an AudioContext, but connected nothing to its destination.")
    elif not said and not last:
        said.append("It never asked for sound: no AudioContext was made and no <audio> or <video> was played" + ("." if pressed else ", with nothing pressed."))
    exceptions = [one["text"] for one in events if one["kind"] == "exception"]
    if exceptions:
        said.append(f"Its script stopped on an error: {exceptions[0].splitlines()[0][:200]}")
    return list(dict.fromkeys(said))


def page_media(page: str, given: Sequence[tuple[str, str]]) -> dict[str, str]:
    """The file of each library name a page file addresses, by its full path; the script ends, naming what is missing."""
    page = queried(page)[0]
    if not Path(page).is_file():
        sys.exit(f"ERROR: {page} is not there.")
    media = {name: str(Path(file).resolve()) for name, file in given}
    asked = set(MEDIA_REFERENCE.findall(Path(page).read_text(encoding="utf-8", errors="replace")))
    if missing := sorted(asked - set(media)):
        sys.exit("ERROR: the page addresses " + ", ".join(f"moody-media://{name}" for name in missing)
                 + ", which --media does not give: add " + " ".join(f"--media {name}=FILE" for name in missing) + ".")
    return media


def check_page(args: argparse.Namespace, folder: Path) -> tuple[Path | None, dict[str, Any]]:
    """Record a page's sound, and say what the page did: the recording from its 0:00 on, and the page's facts."""
    url = args.page if is_url(args.page) else None
    media = {} if url else page_media(args.page, args.media)
    spec = {"folder": str(folder), "page": None if url else str(Path(args.page).resolve()), "url": url,
            "media": media,
            "click": args.click, "key": args.key, "seconds": args.seconds}
    try:
        done = subprocess.run([page_python(), str(Path(__file__).resolve()), "--record-page", json.dumps(spec)], capture_output=True, text=True,
                              errors="replace", check=False, timeout=args.seconds + 150)
    except subprocess.TimeoutExpired:
        sys.exit("ERROR: the page could not be checked: it held Chrome up for over two minutes.")
    if done.returncode or not (folder / "events.json").is_file():
        sys.exit(f"cutroom listen: the page could not be opened: {(done.stderr.strip().splitlines() or ['Chrome said nothing'])[-1]}")
    events = sorted(json.loads((folder / "events.json").read_text(encoding="utf-8")), key=lambda one: one["wall"])
    of = {kind: [one for one in events if one["kind"] == kind] for kind in {one["kind"] for one in events}}
    if trouble := of.get("trouble", []) + of.get("unpressed", []):
        sys.exit(f"ERROR: the page could not be checked: {trouble[0]['text']}")
    pressing = bool(args.click or args.key)
    start = of["press"][0]["wall"] if pressing and "press" in of else of["ready"][0]["wall"]
    if not pressing:
        start = min([start, *(one["wall"] for one in of.get("stream", []) + of.get("element", []))])
    mix = assembled(events, folder, start, args.seconds + STARTS)
    level = db(moving((mix.astype(np.float64) ** 2).mean(axis=1)[: len(mix) // 480 * 480].reshape(-1, 480).mean(axis=1), 3))
    loud = np.flatnonzero(level > FLOOR)
    zero = own_start(events, start, float(loud[0]) / 100) if len(loud) and args.zero == "sound" else 0.0
    mix = mix[round(zero * 48000):][:round(args.seconds * 48000)]
    heard = folder / "heard.wav"
    subprocess.run([tool("ffmpeg"), "-v", "error", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", "-y", str(heard)],
                   input=mix.tobytes(), check=True)
    contexts = {one["id"]: one["state"] for one in of.get("context", [])}
    facts: dict[str, Any] = {
        "page": args.page, "opened_as": "an address" if url else "the studio opens a published page",
        "pressed": " then ".join(filter(None, (args.click, args.key))) or None,
        "first_sound": round(float(loud[0]) / 100, 2) if len(loud) else None, "zero": round(zero, 2),
        "contexts": list(contexts.values()), "stayed_suspended": "suspended" in contexts.values(),
        "played": sorted({named(one["src"]) for one in of.get("element", []) if one["playing"] and one["src"]}),
        "errors": list(dict.fromkeys([named(one["text"]) for one in of.get("exception", []) + of.get("console", [])]))[:8],
        "causes": causes(events, pressing, url is None),
    }
    return heard, facts


# ---------------------------------------------------------------- saying it


def report(facts: dict[str, Any]) -> str:
    """The facts of one sound as lines to read, the verdict last, where it is not missed."""
    page = facts.get("page")
    name = page["page"] if page else facts["file"]
    kind = {1: "mono", 2: "stereo"}.get(facts["channels"], f"{facts['channels']} channels")
    lines = [f"{name}: {clock(facts['seconds'], 1)}" + (" recorded from the page" if page else f", {facts['codec']}, {kind}, {facts['sample_rate']} Hz")]
    if page:
        lines.append(f"  page       opened as {page['opened_as']}, " + (f"pressed {page['pressed']}" if page["pressed"] else "nothing pressed"))
        lines.append("  contexts   " + (", ".join(page["contexts"]) or "none") + ("; one stayed suspended" if page["stayed_suspended"] else ""))
        if page["played"]:
            lines.append("  played     " + ", ".join(page["played"]))
        if page["first_sound"] is not None:
            since = "press" if page["pressed"] else "page opened"
            lines.append(f"  first      sound {page['first_sound']:.2f} s after the {since}")
            lines.append("  0:00       is " + (f"where the page's own sound begins, {page['zero']:.2f} s after the {since}; --zero press counts from there" if page["zero"]
                                               else "the press" if page["pressed"] else "the page's opening"))
        lines += [f"  error      {one}" for one in page["errors"]]
    if facts["state"] != "silent":
        lines.append(f"  like       {facts['sounds_like']}")
        peak = "none" if facts["true_peak_db"] is None else f"{facts['true_peak_db']:+.1f} dB"
        lines.append(f"  loudness   {'no figure' if facts['lufs'] is None else str(facts['lufs']) + ' LUFS'}, range {facts['lra']} LU, true peak {peak}")
        lines.append("  balance    low {low}%, middle {mid}%, high {high}%".format(**facts["balance"]))
        if stereo := facts.get("stereo"):
            lean = stereo["left_minus_right_db"]
            lines.append(f"  stereo     {'centered' if abs(lean) < 1 else f'{abs(lean)} dB to the ' + ('left' if lean > 0 else 'right')}, correlation {stereo['correlation']}")
        beat, scale = facts["tempo"], facts["key"]
        lines.append("  tempo      " + (f"about {beat['bpm']:g} bpm (estimate, {beat['trust']} trust; may be half or double)" if beat["bpm"] else "no steady beat found")
                     + "; key " + (f"{scale['name']} (estimate, {scale['trust']} trust; next {scale['or']})" if scale["name"] else f"none, it centers on {scale['note']}" if "note" in scale else "not clear"))
        faulty = [f"clipping {facts['clipped']['count']}", f"clicks {facts['clicks']['count']}", f"dropouts {facts['dropouts']['count']}",
                  f"DC offset {max(facts['dc_offset'], key=abs):g}"]
        lines.append("  faults     " + ", ".join(faulty))
        if facts["silences"]:
            lines.append("  silent     " + ", ".join(f"{clock(one['start'], 1)}-{clock(one['end'], 1)}" for one in facts["silences"][:12])
                         + (f" and {len(facts['silences']) - 12} more" if len(facts["silences"]) > 12 else ""))
        if facts["jumps"]:
            lines.append("  jumps      " + ", ".join(f"{one['change_db']:+.0f} dB at {clock(one['at'], 1)}" for one in facts["jumps"][:12]))
        lines.append("  section      level  ....................  low mid high %  onsets/s")
        loudest = max(one["level_db"] for one in facts["sections"])
        for one in facts["sections"]:
            bar = "#" * max(0, min(20, round(20 + (one["level_db"] - loudest) / 1.8)))
            lines.append(f"  {clock(one['start']):>7} " + (
                f"{one['level_db']:8.1f} dB  {bar:<20}  {one['low']:3} {one['mid']:3} {one['high']:4}    {one['onsets_per_second']:.1f}"
                if one["level_db"] > FLOOR else "     silent"))
    for cue in facts.get("cues", []):
        lead = f"  cue {clock(cue['at'], 1)} {cue['name']}: "
        if "problem" in cue:
            lines.append(lead + cue["problem"])
            continue
        parts = [f"{cue['before_db']} to {cue['after_db']} dB"]
        for side, what in (("onset_offset", "strong onset"), ("change_offset", f"change of {cue.get('change_db', 0):+.0f} dB")):
            if side in cue:
                parts.append(f"nearest {what} {abs(cue[side]):.2f} s {'late' if cue[side] > 0 else 'early'}" if cue[side] else f"{what} on it")
        lines.append(lead + ", ".join(parts) + ". " + {
            "change": "It lands on the change.", None: "NOTHING LANDS ON IT.",
            "onset": "It lands on an onset" + (f", but one comes {facts['onsets_per_second']:.1f} times a second here, so little marks it."
                                               if facts["onsets_per_second"] > 1 else "."),
        }[cue["lands"]])
    lines += [f"WARNING: {one}" for one in facts["warnings"]]
    if "error" in facts:
        lines.append(f"{'Silence allowed' if facts['allowed'] else 'ERROR'}: {name}: {facts['error']}")
    elif not facts["warnings"]:
        lines.append(f"OK: {name} is heard.")
    else:
        lines.append(f"HEARD, with {len(facts['warnings'])} to look at: {name}")
    return "\n".join(lines)


def parse_cues(value: str) -> list[Cue]:
    """`"18 whale, 1:02 drop"` as [(18.0, "whale"), (62.0, "drop")]."""
    found = []
    for part in (one.strip() for one in value.split(",") if one.strip()):
        at, _, name = part.partition(" ")
        try:
            minutes, _, seconds = at.rpartition(":")
            found.append((60 * float(minutes or 0) + float(seconds), name.strip() or "cue"))
        except ValueError:
            raise argparse.ArgumentTypeError(f"{part!r} is not a time and a name, such as '18 whale' or '1:02 drop'") from None
    return found


def parse_media(value: str) -> tuple[str, str]:
    """A `--media` argument, `NAME=FILE`, whose file is there."""
    name, _, file = value.partition("=")
    if not MEDIA_NAME.fullmatch(name) or not file:
        raise argparse.ArgumentTypeError(f"{value!r} is not NAME=FILE, the name in lowercase letters, digits, '-', and '_'")
    if not Path(file).is_file():
        raise argparse.ArgumentTypeError(f"{file} is not there")
    return name, file


def listen(args: argparse.Namespace) -> list[dict[str, Any]]:
    """Study each file, or the page, and return the facts of each."""
    found = []
    with TemporaryDirectory(prefix="cutroom-listen-") as made:
        page = None
        targets = [Path(one) for one in args.files]
        if args.page:
            heard, page = check_page(args, Path(made))
            targets = [heard]
        for number, path in enumerate(targets):
            stream = stream_of(path)
            if not stream:
                found.append({"file": str(path), "state": "silent", "error": "It has no sound track at all.", "warnings": [], "allowed": args.allow_silence})
                continue
            facts, sound = facts_of(path, stream, args.cues, live=page is not None)
            facts["allowed"] = args.allow_silence
            if page:
                facts["page"], facts["file"] = page, args.save
                if "error" in facts:
                    facts["error"] = " ".join(["The page sends out no sound." if facts["state"] == "silent" else facts["error"], *page["causes"]])
                elif page["first_sound"] is not None and page["first_sound"] > 1:
                    facts["warnings"].append(f"Nothing is heard for {page['first_sound']:.1f} s after the {'press' if page['pressed'] else 'page opens'}.")
                if page["errors"] and "error" not in facts:
                    facts["warnings"].append(f"The page reports {counted(len(page['errors']), 'error')}, listed above.")
                if args.save:
                    Path(args.save).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, args.save)
            if args.picture:
                target = Path(args.picture)
                target = target if number == 0 else target.with_name(f"{target.stem}-{number + 1}{target.suffix}")
                draw(target, sound, facts, Path(args.page or path).name)
                facts["picture"] = str(target)
            found.append(facts)
    return found


def main() -> None:
    """Read the arguments, say what was heard, and end with 1 where something meant to be heard is not."""
    if len(sys.argv) == 3 and sys.argv[1] == "--record-page":
        record_page(json.loads(sys.argv[2]))
        return
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*", metavar="FILE", help="a sound, or a video whose sound is meant")
    ap.add_argument("--page", metavar="FILE.html|URL", help="listen to a web page instead; a file may carry a query, as in page.html?tune=1")
    ap.add_argument("--media", action="append", type=parse_media, default=[], metavar="NAME=FILE", help="the file the page addresses as moody-media://NAME; repeat for each")
    ap.add_argument("--click", metavar="SELECTOR", help="what to click to start the page's sound, as a CSS selector")
    ap.add_argument("--key", help="the key that starts it, such as Space or Enter")
    ap.add_argument("--seconds", type=float, default=12, help="how long to record the page (12)")
    ap.add_argument("--zero", choices=("sound", "press"), default="sound",
                    help="what 0:00 is, for the cues and every time said: where the page's own sound begins (sound), or the press")
    ap.add_argument("--save", metavar="FILE.wav", help="keep what the page sent out")
    ap.add_argument("--cues", type=parse_cues, default=[], help='moments to check: "18 whale, 1:02 drop"')
    ap.add_argument("--picture", metavar="FILE.png", help="draw the waveform and the spectrogram")
    ap.add_argument("--allow-silence", action="store_true", help="do not fail on a sound that is meant to be silent")
    ap.add_argument("--json", action="store_true", help="print the facts as JSON")
    args = ap.parse_args()
    if bool(args.files) == bool(args.page):
        ap.error("name one or more files, or a page with --page")
    if not args.page and (args.media or args.click or args.key or args.save):
        ap.error("--media, --click, --key, and --save are for --page")
    if not args.page and args.zero != "sound":
        ap.error("--zero is for --page")
    if args.page and args.media and is_url(args.page):
        ap.error("--media is for a page given as a file: an address has files of its own")
    if not 0 < args.seconds <= 600:
        ap.error("--seconds is more than 0 and at most 600")
    found = listen(args)
    if args.json:
        print(json.dumps(found[0] if len(found) == 1 else found, indent=1))
    else:
        for facts in found:
            print(report(facts) if "seconds" in facts else f"{'Silence allowed' if facts['allowed'] else 'ERROR'}: {facts['file']}: {facts['error']}")
            if "picture" in facts:
                print(f"picture: {facts['picture']}")
    if any("error" in facts and not facts["allowed"] for facts in found):
        sys.exit(1)


if __name__ == "__main__":
    main()
