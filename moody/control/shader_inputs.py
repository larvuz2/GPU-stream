# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a shader reads besides its own passes: a picture, a video, or a sound of the project's library.

A picture or a video bound to an `iChannel` is decoded here into the raw RGBA
rows a texture is made of, bottom row first, as a WebGL page uploads a
picture with `UNPACK_FLIP_Y_WEBGL` (so `uv` (0, 0) is the picture's lower
left, as on Shadertoy). A video's frame for a time is the video at that time
modulo its length (`VideoFeed`): it loops, as the live page's video element
does, and it advances with `iTime`.

A sound is analyzed once into `Analysis`: `ANALYSIS_RATE` frames a second of
the sound's first `SOUND_SECONDS` (its period: a longer sound is heard and
read as that much of it, looping), each frame `BINS` spectrum levels,
`WAVE` waveform samples, and the five levels the shader reads as uniforms
(`SCALARS`), every one a byte. The bytes are the one truth both sides read:
the live page carries them as data and plays the sound beside them, and a
render reads them for each frame's time, so a shader reacts to the same
values live and in a clip. The spectrum is the one a Web Audio
`AnalyserNode` gives (a Blackman window of `WINDOW` samples at `SAMPLE_RATE`,
magnitudes smoothed over frames by `SMOOTHING`, decibels from `FLOOR_DB` to
`CEILING_DB` mapped to 0 to 1), averaged into `BINS` linear bands; the
`TEXTURE_WIDTH` by 2 texture a shader samples Shadertoy's way (spectrum on
row 0, waveform on row 1) is those bands drawn out by linear interpolation
(`stretched`), a rule the player page repeats to the last bit. The analysis
wraps at the period, so a looping sound reads on with no seam.

Every decoder here is ffmpeg run as `looking.py` runs it: another user where
the worker is root, an empty environment, files only (`-protocol_whitelist
file`), in a directory made for the render.
"""

from __future__ import annotations

import cmath
import math
import os
import shutil
import signal
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from looking import NoPicture, run, unprivileged
from thumbs import Unavailable

# The longest stretch of a sound read and heard: a longer sound loops at this length
SOUND_SECONDS = 60.0
# Analysis frames a second, the sample rate the sound is analyzed at, and the window of one frame
ANALYSIS_RATE = 30
SAMPLE_RATE = 22050
WINDOW = 1024
# How much of the previous frame's magnitude each frame keeps, and the decibel range mapped to 0 to 1 (an AnalyserNode's defaults)
SMOOTHING = 0.8
FLOOR_DB, CEILING_DB = -100.0, -30.0
# Spectrum bands and waveform samples kept per frame, and the width of the texture a shader samples
BINS = 64
WAVE = 64
TEXTURE_WIDTH = 512
# The levels a shader reads as uniforms, each 0 to 1
SCALARS = ("iBass", "iMid", "iTreble", "iLevel", "iBeat")
FRAME_BYTES = BINS + WAVE + len(SCALARS)
# The bands of the spectrum each level averages, in hertz
BASS, MID, TREBLE = (20.0, 250.0), (250.0, 2000.0), (2000.0, SAMPLE_RATE / 2)
# A beat: bass energy this many times its last second's mean, at least this far apart, fading over this long
BEAT_RISE, BEAT_GAP, BEAT_FADE = 1.35, 0.25, 0.18
# The largest library file a shader reads, and the largest picture and video frame it takes
INPUT_BYTES = 64 * 1024 * 1024
PICTURE_SIDE = 4096
VIDEO_PIXELS = 1920 * 1080
# How long one decoder may run over a file
DECODE_SECONDS = 120


@dataclass(frozen=True)
class Analysis:
    """A sound read for a shader: its period in seconds and `FRAME_BYTES` bytes for each analysis frame."""

    period: float
    frames: bytes

    @property
    def count(self) -> int:
        """How many analysis frames the period has."""
        return len(self.frames) // FRAME_BYTES

    def index(self, seconds: float) -> int:
        """The analysis frame heard at `seconds` into the sound, which loops at its period."""
        place = math.fmod(max(seconds, 0.0), self.period) if self.period > 0 else 0.0
        return min(int(math.floor(place * ANALYSIS_RATE)), self.count - 1)

    def frame(self, seconds: float) -> bytes:
        """The bytes of the analysis frame at `seconds`."""
        start = self.index(seconds) * FRAME_BYTES
        return self.frames[start : start + FRAME_BYTES]

    def texture(self, seconds: float) -> bytes:
        """The `TEXTURE_WIDTH` by 2 texture at `seconds`, as single bytes: the spectrum's row, then the waveform's."""
        frame = self.frame(seconds)
        return stretched(frame[:BINS], TEXTURE_WIDTH) + stretched(frame[BINS : BINS + WAVE], TEXTURE_WIDTH)

    def values(self, seconds: float) -> dict[str, float]:
        """The levels at `seconds`, each 0 to 1, by uniform name."""
        frame = self.frame(seconds)
        return {name: frame[BINS + WAVE + offset] / 255.0 for offset, name in enumerate(SCALARS)}


def stretched(levels: bytes, width: int) -> bytes:
    """Levels drawn out to `width` by linear interpolation, each rounded half up: the rule the player page repeats."""
    last = len(levels) - 1
    out = bytearray(width)
    for index in range(width):
        place = index * last / (width - 1)
        low = int(math.floor(place))
        high = min(low + 1, last)
        value = levels[low] + (levels[high] - levels[low]) * (place - low)
        out[index] = int(math.floor(value + 0.5))
    return bytes(out)


def ffmpeg_programs() -> tuple[str, str]:
    """Where ffmpeg and ffprobe are.

    Raises:
        Unavailable: The machine lacks either.
    """
    found, probe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if found is None or probe is None:
        raise Unavailable("the machine this turn runs on has no ffmpeg and ffprobe, which read a shader's library files")
    return found, probe


def placed(folder: Path, name: str, data: bytes) -> Path:
    """Write a library file into the render's directory, readable by the user its decoders run as."""
    path = folder / name
    path.write_bytes(data)
    path.chmod(0o644)
    return path


def facts(folder: Path, name: str) -> tuple[int, int, float]:
    """A picture's or a video's width, height, and length in seconds (0 for a picture), as ffprobe reads them.

    Raises:
        ValueError: ffprobe found no picture in it, in words for the model.
    """
    _, probe = ffmpeg_programs()
    try:
        ran = run(folder, [probe, "-v", "error", "-protocol_whitelist", "file", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height:format=duration", "-of", "default=noprint_wrappers=1", name], DECODE_SECONDS)
    except NoPicture as reason:
        raise ValueError(str(reason)) from None
    found = dict(line.split("=", 1) for line in ran.stdout.splitlines() if "=" in line)
    try:
        width, height = int(found["width"]), int(found["height"])
    except (KeyError, ValueError):
        raise ValueError("it has no picture ffmpeg can read") from None
    try:
        seconds = max(float(found.get("duration", "0")), 0.0)
    except ValueError:
        seconds = 0.0
    return width, height, seconds


def picture_rows(folder: Path, name: str, width: int, height: int) -> bytes:
    """A picture's pixels as RGBA, bottom row first, as a texture takes them.

    Raises:
        ValueError: ffmpeg could not decode it.
    """
    found, _ = ffmpeg_programs()
    out = f"{name}.rgba"
    try:
        ran = run(folder, [found, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-i", name,
                           "-frames:v", "1", "-vf", "vflip", "-pix_fmt", "rgba", "-f", "rawvideo", out], DECODE_SECONDS)
    except NoPicture as reason:
        raise ValueError(str(reason)) from None
    path = folder / out
    if ran.returncode != 0 or not path.is_file() or path.is_symlink():
        raise ValueError(ran.stderr.strip()[-300:] or "ffmpeg could not decode it")
    data = path.read_bytes()
    if len(data) != width * height * 4:
        raise ValueError("it decoded to another size than it said")
    return data


class VideoFeed:
    """A video's frames at a render's rate, bottom row first, for a run of times that mostly follow one another.

    The frame at a time is the video's at that time modulo its length. One
    ffmpeg decodes from a time on, looping the file, and each next frame of
    the render is its next frame; a time that does not follow (a render
    that jumps) starts the decoder again there.
    """

    def __init__(self, folder: Path, name: str, width: int, height: int, seconds: float, fps: float) -> None:
        self.folder, self.name, self.width, self.height = folder, name, width, height
        self.seconds, self.fps = seconds, fps
        self.process: subprocess.Popen[bytes] | None = None
        self.next = -1.0

    def start(self, at: float) -> None:
        """Start decoding at `at` seconds into the video."""
        self.close()
        found, _ = ffmpeg_programs()
        try:
            account = unprivileged()
        except NoPicture as reason:
            raise Unavailable(str(reason)) from None
        self.process = subprocess.Popen(
            [found, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-stream_loop", "-1", "-ss", f"{at:.6f}",
             "-i", self.name, "-vf", f"fps={self.fps:g},vflip", "-pix_fmt", "rgba", "-f", "rawvideo", "pipe:1"],
            cwd=self.folder, env={"PATH": os.defpath}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, start_new_session=True, **account,
        )
        self.next = at

    def frame(self, seconds: float) -> bytes:
        """The video's frame at `seconds` of the shader.

        Raises:
            Unavailable: The decoder ended without a frame.
        """
        at = math.fmod(max(seconds, 0.0), self.seconds) if self.seconds > 0 else 0.0
        if self.process is None or abs(at - self.next) > 0.5 / self.fps and abs(at - self.next + self.seconds) > 0.5 / self.fps:
            self.start(at)
        assert self.process is not None and self.process.stdout is not None
        size = self.width * self.height * 4
        held = bytearray()
        while len(held) < size:
            chunk = self.process.stdout.read(size - len(held))
            if not chunk:
                raise Unavailable("a video a shader reads ended before its frame")
            held += chunk
        self.next = math.fmod(at + 1.0 / self.fps, self.seconds) if self.seconds > 0 else 0.0
        return bytes(held)

    def close(self) -> None:
        """End the decoder."""
        if self.process is not None:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            self.process.wait()
            if self.process.stdout is not None:
                self.process.stdout.close()
            self.process = None


def sound_samples(folder: Path, name: str) -> tuple[list[int], float]:
    """A sound's first `SOUND_SECONDS`, mono at `SAMPLE_RATE` as 16-bit samples, and its period in seconds.

    Raises:
        ValueError: ffmpeg found no sound in it.
    """
    found, _ = ffmpeg_programs()
    out = f"{name}.pcm"
    try:
        ran = run(folder, [found, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-i", name, "-vn",
                           "-t", f"{SOUND_SECONDS:g}", "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", out], DECODE_SECONDS)
    except NoPicture as reason:
        raise ValueError(str(reason)) from None
    path = folder / out
    if ran.returncode != 0 or not path.is_file() or path.is_symlink():
        raise ValueError(ran.stderr.strip()[-300:] or "ffmpeg could not decode it")
    raw = path.read_bytes()
    samples = [int.from_bytes(raw[index : index + 2], "little", signed=True) for index in range(0, len(raw) - 1, 2)]
    if len(samples) < WINDOW:
        raise ValueError("it is shorter than a twentieth of a second, or silent to ffmpeg")
    return samples, len(samples) / SAMPLE_RATE


def analyzed(data: bytes) -> Analysis:
    """A sound's bytes read for a shader (`analyze`), decoded in a directory made for it.

    Raises:
        ValueError: ffmpeg found no sound in it.
        Unavailable: The machine has no ffmpeg.
    """
    with tempfile.TemporaryDirectory(prefix="moody-sound-") as made:
        folder = Path(made)
        # The decoder is another user, which writes its samples here
        folder.chmod(0o777)
        placed(folder, "sound", data)
        samples, period = sound_samples(folder, "sound")
    return analyze(samples, period)


def sound_period_wave(folder: Path, name: str, period: float, out: str) -> Path:
    """The sound's period as a 48 kHz stereo WAV, which a clip's sound track loops.

    Raises:
        ValueError: ffmpeg could not decode it.
    """
    found, _ = ffmpeg_programs()
    try:
        ran = run(folder, [found, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-i", name, "-vn",
                           "-t", f"{period:.6f}", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", out], DECODE_SECONDS)
    except NoPicture as reason:
        raise ValueError(str(reason)) from None
    path = folder / out
    if ran.returncode != 0 or not path.is_file() or path.is_symlink():
        raise ValueError(ran.stderr.strip()[-300:] or "ffmpeg could not decode it")
    return path


class Transform:
    """An in-place radix-2 FFT of `WINDOW` points with its bit reversal and twiddles made once."""

    def __init__(self, size: int) -> None:
        bits = size.bit_length() - 1
        self.size = size
        self.order = [int(format(index, f"0{bits}b")[::-1], 2) for index in range(size)]
        self.twiddles = [cmath.exp(-2j * math.pi * k / size) for k in range(size // 2)]

    def magnitudes(self, values: list[float]) -> list[float]:
        """The magnitudes of the first half of the transform of `values`, each over the window's length."""
        size = self.size
        data = [complex(values[index]) for index in self.order]
        span = 2
        while span <= size:
            half, step = span // 2, size // span
            turns = self.twiddles[::step][:half]
            for start in range(0, size, span):
                for k in range(half):
                    low = start + k
                    high = low + half
                    turned = turns[k] * data[high]
                    data[high] = data[low] - turned
                    data[low] = data[low] + turned
            span *= 2
        return [abs(value) / size for value in data[: size // 2]]


def analyze(samples: list[int], period: float) -> Analysis:
    """Read a sound for a shader: the spectrum, waveform, and levels of each analysis frame of its period.

    A frame's window is centered on its time and wraps at the period, and the
    smoothing runs a second over the period's end first, so frame 0 follows
    the last frame as the sound loops. Each level is the band's mean,
    scaled by the band's own 95th percentile over the period so a quiet track
    still spans 0 to 1. A beat is a jump of bass energy over its last
    second's mean (`BEAT_RISE`), the energy the frame's own magnitudes
    carry (unsmoothed and in linear power, where a thump stands out and the
    decibel levels would flatten it), and `iBeat` is 1 on it, fading over
    `BEAT_FADE`.
    """
    total = len(samples)
    count = max(1, int(math.floor(period * ANALYSIS_RATE)))
    transform = Transform(WINDOW)
    window = [0.42 - 0.5 * math.cos(2 * math.pi * n / WINDOW) + 0.08 * math.cos(4 * math.pi * n / WINDOW) for n in range(WINDOW)]
    hertz = SAMPLE_RATE / WINDOW
    bands = [range(max(1, int(low / hertz)), max(int(low / hertz) + 1, int(high / hertz))) for low, high in (BASS, MID, TREBLE)]
    warm = min(ANALYSIS_RATE, count)
    smoothed = [0.0] * (WINDOW // 2)
    spectra: list[list[float]] = []
    waves: list[bytes] = []
    loudness: list[float] = []
    energy: list[float] = []
    for step in range(-warm, count):
        index = step % count
        center = int(index / ANALYSIS_RATE * SAMPLE_RATE)
        chunk = [samples[(center - WINDOW // 2 + n) % total] / 32768.0 for n in range(WINDOW)]
        magnitudes = transform.magnitudes([value * weight for value, weight in zip(chunk, window)])
        smoothed = [SMOOTHING * old + (1 - SMOOTHING) * new for old, new in zip(smoothed, magnitudes)]
        if step < 0:
            continue
        levels = [min(max((20 * math.log10(value + 1e-12) - FLOOR_DB) / (CEILING_DB - FLOOR_DB), 0.0), 1.0) for value in smoothed]
        spectra.append(levels)
        group = len(levels) // BINS
        stride = WINDOW // WAVE
        waves.append(bytes(min(255, max(0, int(math.floor((chunk[n * stride] * 0.5 + 0.5) * 255 + 0.5)))) for n in range(WAVE)))
        loudness.append(math.sqrt(sum(value * value for value in chunk) / WINDOW))
        energy.append(sum(magnitudes[k] ** 2 for k in bands[0]))
    spectrum_bytes = [bytes(min(255, int(math.floor(sum(levels[b * group : (b + 1) * group]) / group * 255 + 0.5))) for b in range(BINS))
                      for levels in spectra]
    raw = [[sum(levels[k] for k in band) / len(band) for band in bands] for levels in spectra]
    scales = [percentile([row[which] for row in raw], 0.95) or 1.0 for which in range(3)]
    beats = beat_levels(energy)
    frames = bytearray()
    for index in range(count):
        level = min(max((20 * math.log10(loudness[index] + 1e-9) + 60.0) / 60.0, 0.0), 1.0)
        scalars = [min(raw[index][which] / scales[which], 1.0) for which in range(3)] + [level, beats[index]]
        frames += spectrum_bytes[index] + waves[index] + bytes(int(math.floor(value * 255 + 0.5)) for value in scalars)
    return Analysis(period=count / ANALYSIS_RATE, frames=bytes(frames))


def percentile(values: list[float], share: float) -> float:
    """The value `share` of the way up the sorted values."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))] if ordered else 0.0


def beat_levels(energy: list[float]) -> list[float]:
    """`iBeat` for each frame: 1 on a beat, fading over `BEAT_FADE`, read around the period so it wraps."""
    count = len(energy)
    history = ANALYSIS_RATE
    floor = percentile(energy, 0.5) * 0.5
    beats: list[int] = []
    last = -10**9
    for index in range(count):
        before = [energy[(index - back) % count] for back in range(1, history + 1)]
        mean = sum(before) / len(before)
        if energy[index] > BEAT_RISE * mean and energy[index] > floor and index - last >= BEAT_GAP * ANALYSIS_RATE:
            beats.append(index)
            last = index
    levels = [0.0] * count
    if not beats:
        return levels
    for index in range(count):
        since = min((index - beat) % count for beat in beats) / ANALYSIS_RATE
        levels[index] = math.exp(-since / BEAT_FADE)
    return levels
