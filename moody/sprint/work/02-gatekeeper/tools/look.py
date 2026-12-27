# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Everything the Gatekeeper looks at before a verdict, for one or more videos.

    python3 moody/sprint/work/02-gatekeeper/tools/look.py <out folder> <video.mp4> [...]

For each video it writes `<name>-sheet.jpg` (one frame a second), `<name>-hook.jpg` (the first three
seconds, every third frame, read left to right), and `<name>-safe.jpg` (six moments with the unsafe
top 250, right 130, and bottom 370 pixels of a 1080x1920 frame tinted red), and prints one JSON line:
size, rate, length, file size, loudness, true peak, silences, the silences on a phone's speaker (all below
`PHONE` Hz taken away) that the full mix does not have, and what breaks the sprint's rules (`flags`). Flags are measurements, never a verdict: the pictures still have to be looked at.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


PHONE = 350


def silences(log: str, end: float) -> list[tuple[float, float]]:
    """Every silence `silencedetect` reports in `log`, as its start and end; one that runs out ends at `end`."""
    starts = [max(0.0, float(value)) for value in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(value) for value in re.findall(r"silence_end: ([\d.]+)", log)]
    return list(zip(starts, [*ends, end], strict=False))


def ffmpeg(video: Path, *arguments: str) -> str:
    """Run ffmpeg on `video` and return its log, which is where its measuring filters report."""
    done = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(video), *arguments], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"{video}: {done.stderr.strip()[-400:]}")
    return done.stderr


def number(pattern: str, text: str) -> float | None:
    """The last number `pattern` captures in `text`; the loudness summary is printed at the end."""
    found = re.findall(pattern, text)
    return float(found[-1]) if found else None


def look(out: Path, video: Path) -> dict[str, object]:
    """Write the three pictures of `video` and return its measurements."""
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout)
    picture = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    sounds = any(stream["codec_type"] == "audio" for stream in probe["streams"])
    seconds = float(probe["format"]["duration"])
    top, right, bottom = "ih*250/1920", "iw*130/1080", "ih*370/1920"
    tint = "color=red@0.35:t=fill"
    zones = (f"drawbox=0:0:iw:{top}:{tint},drawbox=0:ih-{bottom}:iw:{bottom}:{tint},"
             f"drawbox=iw-{right}:{top}:{right}:ih-{top}-{bottom}:{tint}")
    rows = -(-int(seconds + 0.999) // 6)
    ffmpeg(video, "-vf", f"fps=1:start_time=0:round=up,scale=270:-2,tile=6x{rows}:padding=6:color=gray", "-frames:v", "1", "-q:v", "3", str(out / f"{video.stem}-sheet.jpg"))
    ffmpeg(video, "-t", "3", "-vf", "fps=10,scale=200:-2,tile=10x3:padding=4:color=gray", "-frames:v", "1", "-q:v", "3", str(out / f"{video.stem}-hook.jpg"))
    ffmpeg(video, "-vf", f"fps=6/{seconds:.3f},{zones},scale=360:-2,tile=6x1:padding=6:color=gray", "-frames:v", "1", "-q:v", "3", str(out / f"{video.stem}-safe.jpg"))
    result: dict[str, object] = {
        "video": video.name, "size": f"{picture['width']}x{picture['height']}", "codec": picture["codec_name"], "fps": picture["avg_frame_rate"],
        "seconds": round(seconds, 2), "megabytes": round(int(probe["format"]["size"]) / 1e6, 2),
    }
    flags: list[str] = []
    if result["size"] != "1080x1920":
        flags.append("not 1080x1920")
    if picture["codec_name"] != "h264":
        flags.append("not H.264")
    if picture["avg_frame_rate"] != "30/1":
        flags.append("not 30 fps")
    if not 15 <= seconds <= 30:
        flags.append("not 15 to 30 s")
    if int(probe["format"]["size"]) >= 12_000_000:
        flags.append("12 MB or more")
    still = ffmpeg(video, "-vf", "freezedetect=n=-60dB:d=1", "-an", "-f", "null", "-")
    result["frozen"] = [float(value) for value in re.findall(r"freeze_start: ([\d.]+)", still)]
    if not sounds:
        return {**result, "flags": [*flags, "no sound"]}
    heard = ffmpeg(video, "-vn", "-af", "silencedetect=n=-45dB:d=0.4,ebur128=peak=true:framelog=quiet", "-f", "null", "-")
    loudness, peak = number(r"I:\s+(-?[\d.]+) LUFS", heard), number(r"Peak:\s+(-?[\d.]+) dBFS", heard)
    quiet = silences(heard, seconds)
    phone = ffmpeg(video, "-vn", "-af", f"highpass=f={PHONE},highpass=f={PHONE},silencedetect=n=-40dB:d=0.8", "-f", "null", "-")
    lost = [[round(start, 2), round(end, 2)] for start, end in silences(phone, seconds) if not any(a < end and b > start for a, b in quiet)]
    result |= {"lufs": loudness, "true_peak": peak, "silences_from": [round(start, 2) for start, _ in quiet], "lost_on_a_phone": lost}
    if loudness is None or abs(loudness + 14) > 1:
        flags.append("loudness off -14 LUFS by more than 1")
    if peak is None or peak > -1:
        flags.append("true peak over -1 dBTP")
    if quiet and quiet[0][0] < 0.1:
        flags.append("silent start")
    return {**result, "flags": flags}


def main() -> int:
    """Look at every video named, two at a time so a shift's renders keep the machine's other cores."""
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for result in pool.map(lambda name: look(out, Path(name)), sys.argv[2:]):
            print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
