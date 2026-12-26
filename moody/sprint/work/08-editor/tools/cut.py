# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cut a passed video into the openings and covers a post needs.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/cut.py SOURCE SPEC --out DIR [--sheet sheet.jpg]

SPEC is JSON::

    {"card": "V01",
     "openings": [{"id": "a"},
                  {"id": "b", "headline": "What would you see?", "until": 2.0, "y": 300, "box": [90, 285, 990, 480]},
                  {"id": "c", "cold_open": {"from": 14.2, "seconds": 1.2}}],
     "cover": {"at": 3.0, "headline": "A clock falls in"}}

An opening changes only the first seconds, so that openings can be compared. A headline is a plate of
words over the picture until ``until``; its plate also covers ``box``, where the video
has words of its own that the headline replaces. A cold open puts a moment of the video, picture and its own
sound, in front of the whole video, so captions still match what is heard; a headline then lies over
it. An opening with neither is the video as delivered, copied byte for byte when it is under 12 MB and encoded
to fit when it is not.

One file serves TikTok, Reels, Shorts, and X: the sprint's one safe box and its 15 to 30 seconds are
kept for all four, so nothing is written per network. A headline is drawn inside that box, and inside
the middle 4:5 of the frame, which a profile grid shows of a cover.

Writes ``<card>-<id>.mp4``, ``<card>-cover.jpg``, and ``<card>-cuts.json`` with each file's length,
size, loudness, and true peak, and what of the sprint's limits it misses. Exits 1 if any does.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1080, 1920
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
LEFT, RIGHT = 90, WIDTH - 130
TOP, BOTTOM = 285, HEIGHT - 370
MOST_BYTES = 12_000_000
AUDIO_BITS = 192_000
LOUDNESS, SLACK, PEAK = -14.0, 1.0, -1.0
SHORTEST, LONGEST = 15.0, 30.0


def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run a command, and raise with the end of what it said if it fails."""
    done = subprocess.run(arguments, capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"{arguments[0]} failed: {done.stderr.strip()[-600:]}")
    return done


def probe(path: Path) -> dict[str, Any]:
    """The streams and format of a media file, as ffprobe names them."""
    return json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)).stdout)


def headline_picture(text: str, y: int, out: Path, box: list[int] | None = None) -> None:
    """Draw a frame-sized transparent picture of the words on a dark plate whose top is at `y`.

    Words wrap to the safe width; a newline breaks a line. The plate grows to cover `box`, given as
    left, top, right, bottom; only the words are held to the safe box. Raises `ValueError` where
    the words would leave it.
    """
    picture = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype(FONT, 76)
    pad, leading = 40, 96
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            longer = f"{line} {word}".strip()
            if line and draw.textlength(longer, font=font) > RIGHT - LEFT - 2 * pad:
                lines.append(line)
                line = word
            else:
                line = longer
        lines.append(line)
    widest = max(draw.textlength(line, font=font) for line in lines)
    height = leading * len(lines) + 2 * pad
    if widest > RIGHT - LEFT - 2 * pad or y < TOP or y + height > BOTTOM:
        raise ValueError(f"the headline does not fit the safe box: {text!r} at y={y}")
    center = (LEFT + RIGHT) / 2
    plate = [center - widest / 2 - pad, y, center + widest / 2 + pad, y + height]
    if box:
        plate = [min(plate[0], box[0]), min(plate[1], box[1]), max(plate[2], box[2]), max(plate[3], box[3])]
    draw.rounded_rectangle(plate, 32, fill=(14, 12, 20, 255))
    for row, line in enumerate(lines):
        draw.text((center, y + pad + leading * row + leading / 2), line, font=font, fill="white", anchor="mm")
    picture.save(out)


def cut(source: Path, opening: dict[str, Any], seconds: float, out: Path, work: Path) -> None:
    """Write one opening of a source that lasts `seconds`."""
    cold, headline = opening.get("cold_open"), opening.get("headline")
    if not cold and not headline and source.stat().st_size < MOST_BYTES:
        shutil.copyfile(source, out)
        return
    inputs, graph, picture, sound, length = ["-i", str(source)], [], "0:v", "0:a", seconds
    if cold:
        start, taken = float(cold["from"]), float(cold["seconds"])
        if not (0 <= start and 0 < taken and start + taken <= seconds):
            raise ValueError(f"the cold open is outside the video: {cold}")
        span = f"start={start}:duration={taken}"
        graph += [
            f"[0:v]trim={span},setpts=PTS-STARTPTS[cv]",
            f"[0:a]atrim={span},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0, taken - 0.04)}:d=0.04[ca]",
            "[cv][ca][0:v][0:a]concat=n=2:v=1:a=1[joined][sound]",
        ]
        picture, sound, length = "joined", "[sound]", seconds + taken
    if headline:
        plate = work / "headline.png"
        headline_picture(headline, int(opening.get("y", 300)), plate, opening.get("box"))
        inputs += ["-i", str(plate)]
        graph.append(f"[{picture}][1:v]overlay=enable='lt(t,{float(opening.get('until', 2.0))})'[words]")
        picture = "words"
    most = int(MOST_BYTES * 8 * 0.95 / length) - AUDIO_BITS
    run(
        "ffmpeg", "-v", "error", "-y", *inputs, *(["-filter_complex", ";".join(graph)] if graph else []),
        "-map", f"[{picture}]" if graph else picture, "-map", sound,
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", str(most), "-bufsize", str(2 * most),
        "-pix_fmt", "yuv420p", "-r", "30",
        *(["-c:a", "aac", "-b:a", str(AUDIO_BITS)] if cold else ["-c:a", "copy"]),
        "-movflags", "+faststart", str(out),
    )  # fmt: skip


def measure(path: Path) -> dict[str, Any]:
    """A cut's length, size, loudness, and true peak, and each limit of the sprint it misses."""
    found = probe(path)
    video = next(stream for stream in found["streams"] if stream["codec_type"] == "video")
    said = run("ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet", "-vn", "-f", "null", "-").stderr
    loudness = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", said)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", said)[-1])
    seconds, size = float(found["format"]["duration"]), path.stat().st_size
    checks = {
        "not H.264 1080x1920 at 30 fps": (video["codec_name"], video["width"], video["height"], video["r_frame_rate"])
        != ("h264", WIDTH, HEIGHT, "30/1"),
        f"not {SHORTEST:.0f} to {LONGEST:.0f} s": not SHORTEST <= seconds <= LONGEST + 0.05,
        "12 MB or more": size >= MOST_BYTES,
        "not about -14 LUFS": abs(loudness - LOUDNESS) > SLACK,
        "true peak not under -1 dBTP": peak >= PEAK,
    }
    return {
        "file": path.name,
        "seconds": round(seconds, 2),
        "bytes": size,
        "lufs": loudness,
        "peak_dbtp": peak,
        "misses": [name for name, missed in checks.items() if missed],
    }


def cover(source: Path, wanted: dict[str, Any], out: Path, work: Path) -> None:
    """Write the frame at `wanted["at"]` as a JPEG, with its headline if it has one."""
    frame = work / "frame.png"
    run("ffmpeg", "-v", "error", "-y", "-ss", str(float(wanted["at"])), "-i", str(source), "-frames:v", "1", str(frame))
    picture = Image.open(frame).convert("RGBA")
    if wanted.get("headline"):
        plate = work / "cover.png"
        headline_picture(wanted["headline"], int(wanted.get("y", 300)), plate, wanted.get("box"))
        picture.alpha_composite(Image.open(plate))
    picture.convert("RGB").save(out, quality=92)


def sheet(files: list[Path], out: Path, work: Path) -> None:
    """A row for each file of its first three seconds, two frames a second, to compare the openings."""
    rows: list[Image.Image] = []
    for index, path in enumerate(files):
        row = work / f"row{index}.png"
        run("ffmpeg", "-v", "error", "-y", "-t", "3", "-i", str(path), "-vf", "fps=2,scale=270:480,tile=6x1", "-frames:v", "1", str(row))
        rows.append(Image.open(row).convert("RGB"))
    whole = Image.new("RGB", (rows[0].width, sum(row.height + 8 for row in rows)), "white")
    for index, row in enumerate(rows):
        whole.paste(row, (0, index * (row.height + 8)))
    whole.save(out, quality=88)


def cut_all(source: Path, spec: dict[str, Any], out: Path, sheet_path: Path | None = None) -> list[dict[str, Any]]:
    """Write every opening and the cover of a spec into `out`, and return what each cut measures."""
    found = probe(source)
    if not any(stream["codec_type"] == "audio" for stream in found["streams"]):
        raise ValueError(f"{source} has no sound")
    seconds = float(found["format"]["duration"])
    out.mkdir(parents=True, exist_ok=True)
    measured: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        files = [out / f"{spec['card']}-{opening['id']}.mp4" for opening in spec["openings"]]
        for opening, path in zip(spec["openings"], files):
            cut(source, opening, seconds, path, work)
            measured.append({"opening": opening["id"], **measure(path)})
        if "cover" in spec:
            cover(source, spec["cover"], out / f"{spec['card']}-cover.jpg", work)
        if sheet_path:
            sheet(files, sheet_path, work)
    (out / f"{spec['card']}-cuts.json").write_text(json.dumps(measured, indent=2) + "\n", encoding="utf-8")
    return measured


def main() -> int:
    """Cut what the command line names, and print each cut's measurements."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sheet", type=Path)
    arguments = parser.parse_args()
    spec = json.loads(arguments.spec.read_text(encoding="utf-8"))
    measured = cut_all(arguments.source, spec, arguments.out, arguments.sheet)
    for row in measured:
        print(json.dumps(row))
    return int(any(row["misses"] for row in measured))


if __name__ == "__main__":
    sys.exit(main())
