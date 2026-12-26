# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# This file incorporates work covered by the following copyright and
# permission notice:
#
#   MIT License
#
#   Copyright (c) 2026 Bodila51
#
#   Permission is hereby granted, free of charge, to any person obtaining a copy
#   of this software and associated documentation files (the "Software"), to deal
#   in the Software without restriction, including without limitation the rights
#   to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#   copies of the Software, and to permit persons to whom the Software is
#   furnished to do so, subject to the following conditions:
#
#   The above copyright notice and this permission notice shall be included in all
#   copies or substantial portions of the Software.
#
#   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#   IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#   FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#   LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#   OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#   SOFTWARE.
"""What the Cut Room's scripts share: where work lives, and how FFmpeg, yt-dlp, and the speech models are reached.

Work is kept per source in `jobs/<name>-<hash>` under the folder a script
runs in, which `cutroom` makes the session's project folder: the footage, its
sound, its transcript, the moments found in it, and the cuts made from it
(`edits/`). Every path a script keeps or prints is relative to that folder, as
the caller gave it, so a job made in one session reads the same in the next,
wherever the machine mounts the folder.

The speech models and the face detector are files of the image
(`CUTROOM_MODELS`, `/opt/cutroom/models`), put there when it was built, so no
session downloads one. A machine without that folder, such as one running the
tests, falls back on the model's name, which faster-whisper fetches.

A command that fails ends the script with its last words, since the caller is
an agent reading the output, and a traceback of this module tells it nothing.

A glimpse is a result made small and quick, for the person to judge before
the slow work is done. Every script that makes one encodes it the same way
(`GLIMPSE_ENCODER`, x264's quickest preset) and names it the same way
(`glimpse_of`); `glimpsed` makes a finished filter graph's picture small.

Music under a voice starts at one level wherever it is laid (`MUSIC_GAIN`).

Words drawn large, an explainer's headline and a reveal's word, are measured
or drawn by Pillow in the heaviest face the image carries (`INTER_BLACK`).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

JOBS = Path("jobs")
GLIMPSE_ENCODER = [
    "-c:v",
    "libx264",
    "-preset",
    "ultrafast",
    "-crf",
    "28",
    "-pix_fmt",
    "yuv420p",
]
MUSIC_GAIN = 0.16
# The highest true peak an encoded sound may have, in dBTP: under the -1 that platforms ask for, by the tenth it is measured to
SOUND_PEAK = -1.1
ENCODE_TRIES = 5
FADE_SECONDS = 0.05
LIMITER = f"alimiter=limit={10 ** (-1.5 / 20):.4f}:level=0:latency=1"
INTER_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MODELS = Path(os.environ.get("CUTROOM_MODELS", "/opt/cutroom/models"))
FACE_MODEL = MODELS / "face_detection_yunet_2023mar.onnx"


def tool(name: str) -> str:
    """The path of a program the image carries, such as `ffmpeg`; the script ends where it is missing."""
    path = shutil.which(name)
    if not path:
        sys.exit(f"{name} not found on this machine.")
    return path


def run(
    cmd: Sequence[Any], check: bool = True, capture: bool = False
) -> subprocess.CompletedProcess[str]:
    """Run a command, ending the script with the tail of its errors where it fails and `check` is set."""
    done = subprocess.run(
        [str(part) for part in cmd],
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )
    if check and done.returncode != 0:
        said = (done.stderr or "")[-1500:] if capture else ""
        sys.exit(
            f"command failed ({done.returncode}): {' '.join(map(str, cmd))[:200]}\n{said}"
        )
    return done


def _ffmpeg(args: Sequence[Any], level: str = "error") -> str:
    """Run FFmpeg and return what it logged; `RuntimeError` with its last words where it fails."""
    done = run([tool("ffmpeg"), "-hide_banner", "-v", level, *args], check=False, capture=True)
    if done.returncode != 0:
        raise RuntimeError(f"the sound could not be encoded: {done.stderr.strip()[-600:]}")
    return done.stderr


def true_peak(path: str | Path) -> float:
    """A file's true peak in dBTP, as FFmpeg's `ebur128` measures it, to a tenth; minus infinity for silence."""
    report = _ffmpeg(["-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], level="info")
    return float(report[report.rindex("Peak:") :].split()[1])


def encode_sound(source: Path, out: Path, bitrate: str = "192k") -> Path:
    """A file's sound as AAC whose true peak is no higher than `SOUND_PEAK`, its picture, if any, copied.

    AAC puts back other samples than it was given, and their peaks can stand
    decibels above the source's, by an amount no setting of the encoder
    bounds. Most of it is in the first hundredth of a second of a sound that
    opens hard, so where the file made measures over, it is made again with
    its first `FADE_SECONDS` faded in, after a limiter that takes off what an
    earlier encoding already added. That leaves the rest as loud as it was.
    Only while it is still over is it made that much quieter; a quieter copy
    is quantized anew and can peak elsewhere, so each is measured,
    `ENCODE_TRIES` files at most. The encoder's noise substitution is
    off: it has each player draw noise of its own, whose peaks no
    measurement holds. `RuntimeError` where FFmpeg fails.
    """
    gain, shaped = 0.0, "volume=0dB"
    for tried in range(ENCODE_TRIES):
        sound = ["-af", shaped, "-c:a", "aac", "-b:a", bitrate, "-aac_pns", "0"]
        _ffmpeg(["-y", "-i", source, "-map", "0:v?", "-map", "0:a", "-c:v", "copy", *sound, "-movflags", "+faststart", out])
        over = true_peak(out) - SOUND_PEAK
        if over <= 0:
            break
        gain -= over if tried else 0
        shaped = f"{LIMITER},afade=t=in:d={FADE_SECONDS},volume={gain:.2f}dB"
    return out


def hold_peak(video: Path, bitrate: str) -> None:
    """Make a finished video's sound again (`encode_sound`) where it peaks over `SOUND_PEAK`; one under it, or silent, is left as it is.

    For a video whose picture and sound are encoded in one pass: the mix is
    gone by then, so the sound is encoded a second time, and only where the
    first came out over.
    """
    if any(s["codec_type"] == "audio" for s in ffprobe(video)["streams"]) and true_peak(video) > SOUND_PEAK:
        encode_sound(video, video.with_suffix(f".tmp{video.suffix}"), bitrate).replace(video)


def ytdlp_base() -> list[str]:
    """The yt-dlp command of this environment, quiet enough to read its JSON."""
    return [sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-progress"]


def ytdlp_json(url: str, extra: Sequence[str] = ()) -> dict[str, Any]:
    """What yt-dlp knows of a video without downloading it."""
    return json.loads(run([*ytdlp_base(), "-J", *extra, url], capture=True).stdout)


def is_url(source: str) -> bool:
    """Whether a source is a web address and not a file."""
    return bool(re.match(r"https?://", source))


def job_dir(source: str) -> Path:
    """The folder a source's work is kept in, made if missing: a readable stem and a hash of the source."""
    key = hashlib.sha1(source.encode()).hexdigest()[:8]
    name = (
        source.split("v=")[-1].split("/")[-1] if is_url(source) else Path(source).stem
    )
    stem = re.sub(r"[^a-z0-9]+", "-", name.lower())[:24].strip("-")
    folder = JOBS / f"{stem or 'job'}-{key}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def ffprobe(path: str | Path) -> dict[str, Any]:
    """A file's duration and format and, for each stream, its kind, size, frame rates (named and average), color matrix, and whether it is a cover picture."""
    done = run(
        [
            tool("ffprobe"),
            "-v",
            "error",
            "-show_entries",
            "format=duration,format_name:stream=codec_type,width,height,r_frame_rate,avg_frame_rate,color_space"
            ":stream_disposition=attached_pic",
            "-of",
            "json",
            str(path),
        ],
        capture=True,
    )
    return json.loads(done.stdout)


def duration(path: str | Path) -> float:
    """A file's length in seconds."""
    return float(ffprobe(path)["format"]["duration"])


def first_video(info: dict[str, Any]) -> dict[str, Any] | None:
    """The first video stream in what `ffprobe` said of a file, or nothing; the cover picture a sound file carries is not one."""
    for stream in info.get("streams", []):
        cover = stream.get("disposition", {}).get("attached_pic")
        if stream.get("codec_type") == "video" and not cover:
            return stream
    return None


def video_stream(path: str | Path) -> dict[str, Any] | None:
    """The first video stream `ffprobe` reports for a file, or nothing."""
    return first_video(ffprobe(path))


def glimpse_of(path: str | Path) -> Path:
    """Where a file's glimpse is written: beside it, with `-glimpse` after its name."""
    path = Path(path)
    return path.with_name(f"{path.stem}-glimpse{path.suffix}")


def glimpsed(graph: str) -> str:
    """A filter graph whose `[vo]` picture comes out at half its size, as a glimpse shows it.

    The graph draws at the full size first, so captions and titles sit where
    the finished cut has them, and the picture is scaled last.
    """
    return graph.replace("[vo]", "[full]", 1) + ";[full]scale=iw/2:ih/2[vo]"


def save_json(path: str | Path, value: Any) -> None:
    """Write a value as indented UTF-8 JSON."""
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def load_json(path: str | Path) -> Any:
    """Read a JSON file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def whisper_source(name: str) -> str:
    """Where faster-whisper loads a model from: the image's copy of it, else its name."""
    local = MODELS / f"faster-whisper-{name}"
    return str(local) if (local / "model.bin").exists() else name


def subtitles_path(path: str | Path) -> str:
    """A file's path as FFmpeg's `subtitles` filter takes it inside a filter graph."""
    return str(path).replace("\\", "/").replace(":", "\\:")


@lru_cache(maxsize=None)
def font_file(name: str) -> str:
    """The file of the font fontconfig matches to a name, as `drawtext` takes it in `fontfile=`.

    A `drawtext` given a font's name asks fontconfig itself, which reads
    every font the image carries each time: 1.1 s for each filter on a session
    machine, against 0.1 s with the file named. The name is matched once a
    script, here.
    """
    done = run([tool("fc-match"), "-f", "%{file}", name], capture=True)
    return subtitles_path(done.stdout.strip())
