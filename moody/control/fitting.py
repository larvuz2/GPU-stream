# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A file made to fit storage's cap on one file: a video or a sound over it encoded again, smaller, and kept.

Storage takes a file up to a size (`Config.storage_file_limit_bytes`, from
`MOODY_STORAGE_FILE_MB`), and a generation can come back larger: a long take
at a high bitrate is 1.2 to 1.5 MB a second, so 45 seconds is past the 50 MB
of a small plan. A refusal there loses a generation that is made and paid
for, so every file stored goes through `fit` first (`Sessions.fitted`), and a
video or a sound over the cap is encoded again under it instead.

What the fit keeps: the frame size, the frame rate, the length, and the sound.
What it costs: a second encode at a lower bitrate, so fine detail and grain
soften a little, and the seconds the encode takes on the worker. The bitrate
is computed from the measured length so the file lands under the cap with a
margin (`FIT_MARGIN`): H.264 for the picture, AAC for the sound, and the index
at the front of the file (`+faststart`) so it plays while it loads. One pass
at an average bitrate can overshoot, so a result over the cap is encoded once
more at a bitrate lowered by how far over it landed (`SECOND_STEP`). A sound
alone becomes AAC in an M4A. Where the bitrate the cap leaves is too low to
watch or hear (`LOWEST_VIDEO_KBPS`, `LOWEST_AUDIO_KBPS`), or the file is
another kind, the file is not stored and `Unfit` says why in plain words.

The file is one a model generated or a person uploaded, so it is parsed as
`look` parses one (`looking.py`): in a directory made for it, by a child that
is not the worker's user, with an empty environment, reading files and
nothing over the network, for `FIT_SECONDS` at most, a frame of more than
`thumbs.MAX_PIXELS` declined before it is decoded, and nothing written past
twice the cap.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from looking import SOURCE, NoPicture, holding, length, run
from thumbs import MAX_PIXELS

MEGABYTE = 1024 * 1024
# The share of the cap a fitted file aims at, the rest kept for the encoder's drift and the container
FIT_MARGIN = 0.9
# How much further under the cap the second encode aims, beside the share it landed over
SECOND_STEP = 0.9
# The bitrate of a fitted video's sound, and the most a fitted sound alone is given
VIDEO_AUDIO_KBPS = 128
HIGHEST_AUDIO_KBPS = 256
# The lowest bitrates a fit goes to: below them the picture or the sound is not worth keeping
LOWEST_VIDEO_KBPS = 300
LOWEST_AUDIO_KBPS = 48
# How long one encode may take
FIT_SECONDS = 300
# What an encode writes in the file's directory
FITTED = {"video": "fitted.mp4", "audio": "fitted.m4a"}
CONTENT_TYPES = {"video": "video/mp4", "audio": "audio/mp4"}


class Unfit(Exception):
    """Why a file over the cap could not be made to fit, in plain words for the person and the agent."""


@dataclass(frozen=True)
class Fitted:
    """A file as it is stored: as it came where it fit, else encoded again under the cap."""

    data: bytes
    content_type: str
    name: str
    original_bytes: int | None = None
    """The size it came at, where it was encoded again to fit; nothing where it was stored as it came."""


def said_size(size: int) -> str:
    """A size in whole megabytes past one, as a refusal says it: `62 MB`."""
    return f"{size / MEGABYTE:.0f} MB" if size >= MEGABYTE else f"{max(1, round(size / 1024))} KB"


def limited(command: list[str], most: int) -> list[str]:
    """A command that may write no file larger than `most` bytes, where the machine has `prlimit` to say so."""
    prlimit = shutil.which("prlimit")
    return [prlimit, f"--fsize={most}", "--", *command] if prlimit else command


def encode_command(kind: str, video_kbps: int, audio_kbps: int) -> list[str]:
    """The encode of the file held as `SOURCE` into `FITTED[kind]`, at these bitrates.

    A video keeps its frame size (rounded down to even, which H.264's 4:2:0
    needs) and its frame rate (`-fps_mode passthrough`, no frame dropped or
    repeated), and its first sound track where it has one.
    """
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    base = [ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS), "-i", SOURCE]
    sound = ["-c:a", "aac", "-b:a", f"{audio_kbps}k"]
    if kind == "audio":
        return [*base, "-map", "0:a:0", "-vn", *sound, "-movflags", "+faststart", FITTED[kind]]
    return [
        *base, "-map", "0:v:0", "-map", "0:a:0?", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-fps_mode", "passthrough",
        "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{video_kbps}k", "-maxrate", f"{video_kbps}k",
        "-bufsize", f"{video_kbps * 2}k", "-pix_fmt", "yuv420p", *sound, "-movflags", "+faststart", FITTED[kind],
    ]


def bitrates(kind: str, seconds: float, aim: float) -> tuple[int, int]:
    """The video and sound bitrates, in kilobits a second, at which `seconds` of `kind` come to `aim` bytes.

    Raises:
        Unfit: The bitrate left is under what is worth keeping.
    """
    total_kbps = aim * 8 / seconds / 1000
    if kind == "audio":
        audio_kbps = min(HIGHEST_AUDIO_KBPS, int(total_kbps))
        if audio_kbps < LOWEST_AUDIO_KBPS:
            raise Unfit(f"at {seconds:.0f} seconds it would have to sound too poor to fit")
        return 0, audio_kbps
    video_kbps = int(total_kbps - VIDEO_AUDIO_KBPS)
    if video_kbps < LOWEST_VIDEO_KBPS:
        raise Unfit(f"at {seconds:.0f} seconds it would have to look too poor to fit")
    return video_kbps, VIDEO_AUDIO_KBPS


def encoded(folder: Path, kind: str, video_kbps: int, audio_kbps: int, cap: int) -> bytes:
    """One encode of the held file at these bitrates, and what it wrote.

    Raises:
        Unfit: ffmpeg made nothing of it, or took longer than `FIT_SECONDS`.
    """
    out = folder / FITTED[kind]
    out.unlink(missing_ok=True)
    try:
        ran = run(folder, limited(encode_command(kind, video_kbps, audio_kbps), cap * 2), FIT_SECONDS)
    except NoPicture as reason:
        raise Unfit(str(reason)) from None
    if ran.returncode != 0 or not out.is_file() or out.is_symlink() or not out.stat().st_size:
        raise Unfit("it could not be read to make it smaller")
    return out.read_bytes()


def fit(data: bytes, content_type: str, name: str, cap: int) -> Fitted:
    """The file as it is stored: as it came where it is at most `cap` bytes, else a video or a sound encoded to fit.

    Raises:
        Unfit: A file over the cap that is not a video or a sound, or one that cannot be made to fit,
            with why in plain words (the caller names the file and the cap).
    """
    if len(data) <= cap:
        return Fitted(data, content_type, name)
    kind = content_type.split("/")[0]
    if kind not in FITTED:
        raise Unfit("only a video or a sound is made smaller to fit")
    if shutil.which("ffmpeg") is None:
        raise Unfit("the machine this runs on has no ffmpeg to make it smaller")
    aim = cap * FIT_MARGIN
    with holding(data) as folder:
        try:
            seconds = length(folder)
        except NoPicture as reason:
            raise Unfit(str(reason)) from None
        if seconds <= 0:
            raise Unfit("its length cannot be read")
        video_kbps, audio_kbps = bitrates(kind, seconds, aim)
        made = encoded(folder, kind, video_kbps, audio_kbps, cap)
        if len(made) > cap:
            lower = SECOND_STEP * aim / len(made)
            made = encoded(folder, kind, int(video_kbps * lower), int(audio_kbps * lower) if kind == "audio" else audio_kbps, cap)
        if len(made) > cap:
            raise Unfit(f"made smaller it was still {said_size(len(made))}")
    stem = PurePosixPath(name).stem or "file"
    return Fitted(made, CONTENT_TYPES[kind], f"{stem}{PurePosixPath(FITTED[kind]).suffix}", len(data))
