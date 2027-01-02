# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sounds, pictures, and videos in and out, as NumPy arrays, through FFmpeg and OpenCV.

A sound is `(channels, samples)` of 32-bit floats. A picture is `(height,
width, 3)` of 32-bit floats from 0 to 1 in red, green, and blue, as the codes
of an sRGB file; `to_light` and `to_code` go between those codes and linear
light, where adding and averaging mean what they mean to a camera.

A video is read as frames at one exact rate: FFmpeg repeats or drops a frame
of a file whose rate varies, so frame `n` is what shows at `n / fps`. It is
written as H.264 in Rec. 709, tagged so, with its sound encoded beside it.

What is written comes to its place whole (`replacing`): it is made under
another name beside it, so a file may be read and written by one command, and
one that fails leaves what was there. A sample that is no number, or
infinite, is read as 0, and how many were is said.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import IO, Any

import numpy as np

from moody_sound.cli import Wrong

RATE = 48000
"""The sample rate sounds are read at unless asked otherwise."""
STILLS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
"""The endings of a picture."""
FASTEST = 240
"""The most frames a second a video's header is believed to have: one a browser recorded says 1,000, which is its clock."""
SOUNDS = {".wav", ".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac", ".aif", ".aiff"}
"""The endings of a sound."""


def tool(name: str) -> str:
    """The path of a program, or a refusal that names it."""
    path = shutil.which(name)
    if path is None:
        raise Wrong(f"{name} is not installed on this machine")
    return path


def a_file(path: str | Path) -> Path:
    """A path to a file that is there."""
    path = Path(path)
    if not path.is_file():
        raise Wrong(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def kind_of(path: str | Path) -> str:
    """Whether a name is that of a `sound`, a `picture`, or a `video`, by its ending."""
    ending = Path(path).suffix.lower()
    return "sound" if ending in SOUNDS else "picture" if ending in STILLS else "video"


def address(path: str | Path) -> str:
    """A file as FFmpeg takes it whatever is in its name: a colon would start a protocol, and a dash an option."""
    return f"file:{path}"


def part_of(path: str | Path) -> tuple[Path, Path]:
    """The name a file is made under, and the one it then has; the same for what is no file, such as `/dev/null`."""
    place = Path(os.path.realpath(path))
    place.parent.mkdir(parents=True, exist_ok=True)
    return place if place.exists() and not place.is_file() else place.with_name(f".{os.getpid()}-{place.name}"), place


@contextmanager
def replacing(path: str | Path) -> Iterator[Path]:
    """A name to write to, which takes the place of `path` when all went well and is gone when it did not."""
    part, place = part_of(path)
    try:
        yield part
        os.replace(part, place)
    finally:
        if part != place:
            part.unlink(missing_ok=True)


def run(command: list[Any], what: str, data: bytes | None = None, out: IO[bytes] | None = None) -> bytes | None:
    """Runs a program and gives what it printed, or puts that in the file `out`; a failure is refused with its last words."""
    done = subprocess.run([str(part) for part in command], input=data, stdout=out or subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if done.returncode:
        said = " ".join(done.stderr.decode(errors="replace").split())[-400:]
        raise Wrong(f"{what}: {said or f'exit {done.returncode}'}")
    return done.stdout


def probe(path: Path) -> dict[str, Any]:
    """What FFprobe says of a file's streams and length."""
    fields = "format=duration:stream=codec_type,width,height,avg_frame_rate,r_frame_rate,channels,sample_rate,duration:stream_disposition=attached_pic:stream_side_data=rotation"
    return json.loads(run([tool("ffprobe"), "-v", "error", "-show_entries", fields, "-of", "json", address(path)], f"{path} cannot be read"))


def stream(info: dict[str, Any], kind: str) -> dict[str, Any] | None:
    """The first stream of a kind, a cover picture not counted as video."""
    for made in info.get("streams", []):
        if made.get("codec_type") == kind and not made.get("disposition", {}).get("attached_pic"):
            return made
    return None


def read_sound(path: str | Path, rate: int = RATE, channels: int = 2) -> np.ndarray:
    """A file's first sound stream; one that has none is refused."""
    path = a_file(path)
    if stream(probe(path), "audio") is None:
        raise Wrong(f"{path} has no sound")
    how = ["-map", "0:a:0", "-ac", channels, "-ar", rate, "-f", "f32le", "-"]
    with tempfile.TemporaryFile() as held:
        run([tool("ffmpeg"), "-v", "error", "-i", address(path), *how], f"no sound could be read from {path}", out=held)
        whole = held.tell() // (4 * channels) * channels
        sound = np.memmap(held, np.float32, "r", shape=(whole // channels, channels)).T.copy() if whole else np.zeros((channels, 0), np.float32)
    return sound


def sound_to_measure(path: str | Path, rate: int = RATE, channels: int = 2) -> np.ndarray:
    """A file's sound as `read_sound` gives it, its samples that are no numbers or infinite put to 0, since one would empty every measure after it; says how many."""
    sound = read_sound(path, rate, channels)
    if not np.isfinite(sound.sum(dtype=np.float64)):
        wrong = ~np.isfinite(sound)
        sound[wrong] = 0
        print(f"NOTE: {wrong.sum()} of the {sound.size} samples of {path} are no numbers, or infinite, and are read as 0", file=sys.stderr)
    return sound


def native_sound(path: str | Path) -> tuple[np.ndarray, int]:
    """A file's sound to measure, with the sample rate and the channels it has."""
    found = stream(probe(a_file(path)), "audio")
    if found is None:
        raise Wrong(f"{path} has no sound")
    rate, channels = int(found["sample_rate"]), min(2, int(found["channels"]))
    return sound_to_measure(path, rate, channels), rate


def write_sound(path: str | Path, sound: np.ndarray, rate: int = RATE) -> None:
    """Writes a sound, a WAV as 32-bit floats so that nothing over full scale is lost, any other kind as FFmpeg makes it."""
    path = Path(path)
    sound = np.atleast_2d(np.asarray(sound, dtype=np.float32))
    how = ["-c:a", "pcm_f32le"] if path.suffix.lower() == ".wav" else []
    given = ["-f", "f32le", "-ar", rate, "-ac", sound.shape[0], "-i", "-"]
    with replacing(path) as part:
        run([tool("ffmpeg"), "-v", "error", "-y", *given, *how, address(part)], f"{path} could not be written", sound.T.tobytes())


def to_light(code: np.ndarray) -> np.ndarray:
    """sRGB codes from 0 to 1 as linear light."""
    return np.where(code <= 0.04045, code / 12.92, ((np.maximum(code, 0) + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_code(light: np.ndarray) -> np.ndarray:
    """Linear light as sRGB codes; what is over 1 stays over 1."""
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * np.maximum(light, 0) ** (1 / 2.4) - 0.055).astype(np.float32)


def read_picture(path: str | Path) -> np.ndarray:
    """A picture's codes from 0 to 1, in red, green, and blue."""
    import cv2

    made = cv2.imdecode(np.frombuffer(a_file(path).read_bytes(), np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_ANYDEPTH)
    if made is None:
        raise Wrong(f"{path} is not a picture OpenCV can read")
    return made[..., ::-1].astype(np.float32) / np.iinfo(made.dtype).max


def write_picture(path: str | Path, codes: np.ndarray) -> None:
    """Writes a picture of codes from 0 to 1, 8 bits a channel."""
    import cv2

    done, data = cv2.imencode(Path(path).suffix or ".png", bytes_of(codes)[..., ::-1])
    if not done:
        raise Wrong(f"{path} could not be written")
    with replacing(path) as part:
        part.write_bytes(data.tobytes())


def bytes_of(codes: np.ndarray) -> np.ndarray:
    """Codes from 0 to 1 as bytes, rounded."""
    return (np.clip(codes, 0, 1) * 255 + 0.5).astype(np.uint8)


@dataclass(frozen=True)
class Video:
    """A video's file with its size, its rate, how many frames it has at that rate, and whether it has sound."""

    path: Path
    width: int
    height: int
    fps: Fraction
    frames: int
    sound: bool

    @property
    def seconds(self) -> float:
        """Its length."""
        return float(self.frames / self.fps)


def open_video(path: str | Path, fps: float | Fraction | None = None) -> Video:
    """A video's facts, its rate its own unless one is given."""
    path = a_file(path)
    info = probe(path)
    found = stream(info, "video")
    if found is None:
        raise Wrong(f"{path} has no picture")
    rate = Fraction(fps).limit_denominator(1001) if fps else _rate(path, found)
    width, height = int(found["width"]), int(found["height"])
    turned = next((int(side["rotation"]) for side in found.get("side_data_list", []) if "rotation" in side), 0)
    if turned % 180:
        width, height = height, width
    length = seconds_of(path, "video", info)
    return Video(path, width, height, rate, max(1, round(length * rate)), stream(info, "audio") is not None)


def packets(path: Path, kind: str) -> np.ndarray:
    """The start and the length, in seconds, of every packet of the first stream of a kind, in the order they show."""
    fields = ["-select_streams", f"{kind[0]}:0", "-show_entries", "packet=pts_time,duration_time", "-of", "json"]
    found = json.loads(run([tool("ffprobe"), "-v", "error", *fields, address(path)], f"{path} cannot be read"))
    rows = [(float(row["pts_time"]), float(row.get("duration_time", 0))) for row in found.get("packets", []) if "pts_time" in row]
    return np.array(sorted(rows)).reshape(-1, 2)


def seconds_of(path: str | Path, kind: str = "audio", info: dict[str, Any] | None = None) -> float:
    """How long a file's first stream of a kind is; read from its packets where its header does not say, as in what a browser records."""
    path = a_file(path)
    info = info or probe(path)
    told = (stream(info, kind) or {}).get("duration") or info.get("format", {}).get("duration")
    if told:
        return float(told)
    rows = packets(path, kind)
    if not len(rows):
        raise Wrong(f"{path} has no {'sound' if kind == 'audio' else 'picture'} in it")
    last = rows[-1, 1] or (float(np.median(np.diff(rows[:, 0]))) if len(rows) > 1 else 0.0)
    return float(rows[-1, 0] + last)


def _rate(path: Path, found: dict[str, Any]) -> Fraction:
    """A stream's average rate; where the header has none, or the ticks of a clock in its place, the whole rate nearest to how its frames come."""
    for field in ("avg_frame_rate", "r_frame_rate"):
        top, _, bottom = str(found.get(field, "0/0")).partition("/")
        if float(top or 0) > 0 and float(bottom or 0) > 0 and (rate := Fraction(int(top), int(bottom))) <= FASTEST:
            return rate
    at = packets(path, "video")[:, 0]
    return Fraction(min(FASTEST, max(1, round((len(at) - 1) / (at[-1] - at[0]))))) if len(at) > 1 and at[-1] > at[0] else Fraction(30)


def frames_of(video: Video, size: tuple[int, int] | None = None, gray: bool = False, start: int = 0) -> Iterator[np.ndarray]:
    """Each frame of a video as bytes, at its exact rate: `(height, width, 3)`, or `(height, width)` in gray, from frame `start` on.

    Raises:
        Wrong: FFmpeg failed on the way, so there are fewer frames than the video has.
    """
    width, height = size or (video.width, video.height)
    shape = (height, width) if gray else (height, width, 3)
    form = "gray" if gray else "rgb24"
    filters = f"fps={video.fps}:round=near,scale={width}:{height}:flags=bicubic+accurate_rnd+full_chroma_int"
    sought = ["-ss", f"{max(0.0, float((start - 0.25) / video.fps)):.6f}"] if start else []
    command = [tool("ffmpeg"), "-v", "error", *sought, "-i", address(video.path), "-map", "0:v:0", "-vf", filters, "-f", "rawvideo", "-pix_fmt", form, "-"]
    size_in = int(np.prod(shape))
    with tempfile.TemporaryFile() as said, subprocess.Popen([str(part) for part in command], stdout=subprocess.PIPE, stderr=said) as reader:
        try:
            while len(data := reader.stdout.read(size_in)) == size_in:
                yield np.frombuffer(data, np.uint8).reshape(shape)
            if reader.wait():
                said.seek(0)
                raise Wrong(f"{video.path} could not be read to its end: {' '.join(said.read().decode(errors='replace').split())[-400:]}")
        finally:
            reader.stdout.close()
            reader.terminate()


class VideoWriter:
    """Writes frames of bytes as H.264, with the sound of a file beside them from its start; used with `with`."""

    def __init__(
        self,
        path: str | Path,
        size: tuple[int, int],
        fps: Fraction,
        sound: str | Path | None = None,
        seconds: float | None = None,
        quick: bool = False,
        sound_from: float = 0.0,
    ) -> None:
        """Starts FFmpeg for a picture of `size` (width and height, cut to even numbers), the sound read from `sound_from` seconds on."""
        self.path = Path(path)
        self.part, self.place = part_of(self.path)
        width, height = size
        command = [tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", fps, "-i", "-"]
        if sound is not None:
            command += [*(["-ss", f"{sound_from:.6f}"] if sound_from else []), "-i", address(sound), "-map", "0:v", "-map", "1:a:0", "-c:a", "aac", "-b:a", "256k"]
        command += ["-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2:0:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"]
        command += ["-c:v", "libx264", "-preset", "ultrafast" if quick else "medium", "-crf", "28" if quick else "17"]
        command += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
        if seconds is not None:
            command += ["-t", f"{seconds:.6f}"]
        self.process = subprocess.Popen([str(part) for part in [*command, address(self.part)]], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, frame: np.ndarray) -> None:
        """Adds one frame."""
        try:
            self.process.stdin.write(frame.tobytes())
        except BrokenPipeError:
            self._end()

    def _end(self) -> None:
        """Waits for FFmpeg, and refuses with its last words where it failed."""
        said = self.process.communicate()[1]
        if self.process.returncode:
            raise Wrong(f"{self.path} could not be written: {' '.join(said.decode(errors='replace').split())[-400:]}")

    def __enter__(self) -> VideoWriter:
        return self

    def __exit__(self, kind: type[BaseException] | None, *rest: object) -> None:
        try:
            if kind is None:
                self._end()
                os.replace(self.part, self.place)
            else:
                self.process.kill()
                self.process.communicate()
        finally:
            if self.part != self.place:
                self.part.unlink(missing_ok=True)
