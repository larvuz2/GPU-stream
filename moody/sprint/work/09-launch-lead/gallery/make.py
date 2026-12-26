# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Compose the Product Hunt gallery slides (1270x760) from stills of the passed videos.

    python3 moody/sprint/tools/setup.py
    git fetch origin claude/sprint-07-sound-designer
    /opt/moody-tools/bin/python moody/sprint/work/09-launch-lead/gallery/make.py <output folder>

The videos are read from the Sound designer's branch, so no video or frame is committed here.
"""

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
SOURCE = "origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media"
SIZE = (1270, 760)

# File name, headline, note under the frames, and the frames as (card, seconds).
SLIDES: list[tuple[str, str, str, list[tuple[str, float]]]] = [
    ("1-look", "Choose the look before the film is made", "The studio chat is an illustration, shortened.",
     [("V35", 3.9), ("V35", 7.9), ("V35", 13.5)]),
    ("3-six-looks", "3D films drawn in code: one street, six looks", "Frames from one film made with Moody's tools.",
     [("V25", 2.0), ("V25", 5.0), ("V25", 8.0), ("V25", 11.0), ("V25", 14.0), ("V25", 17.5)]),
    ("4-memory", "Tell it your style once", "The studio chat is an illustration, shortened.",
     [("V36", 2.2), ("V36", 8.6), ("V36", 14.8)]),
    ("5-explainers", "Explainers drawn in code, timed to a voice", "Frames from one film made with Moody's tools.",
     [("V01", 1.5), ("V01", 13.0), ("V01", 19.0)]),
    ("7-floor-plan", "Describe a flat, get a plan drawn to scale",
     "A real CADCraft drawing. The studio chat is an illustration, shortened.",
     [("V41", 8.0), ("V41", 11.0), ("V41", 13.0)]),
    ("6-motion", "Map stories, word videos, and loops", "Frames from films made with Moody's tools.",
     [("V13", 1.0), ("V14", 13.0), ("V03", 3.0)]),
]


def frame(video: Path, seconds: float) -> Image.Image:
    """The picture `video` shows at `seconds`."""
    png = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(video), "-frames:v", "1", "-f", "image2pipe",
         "-c:v", "png", "-"],
        check=True, capture_output=True,
    ).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def slide(headline: str, note: str, frames: list[Image.Image]) -> Image.Image:
    """A dark slide with the headline on top, the frames in a row, and the note under them."""
    canvas = Image.new("RGB", SIZE, "#15100d")
    draw = ImageDraw.Draw(canvas)
    draw.text((SIZE[0] // 2, 56), headline, "#fbf3ea", ImageFont.truetype(BLACK, 40), anchor="mm")
    gap = 16
    height = 580
    width = min(height * 9 // 16, (SIZE[0] - 60 - gap * (len(frames) - 1)) // len(frames))
    height = width * 16 // 9
    left = (SIZE[0] - width * len(frames) - gap * (len(frames) - 1)) // 2
    top = 110 + (580 - height) // 2
    for index, picture in enumerate(frames):
        canvas.paste(picture.resize((width, height), Image.Resampling.LANCZOS), (left + index * (width + gap), top))
    draw.text((SIZE[0] // 2, 724), note, "#cdbbaa", ImageFont.truetype(BLACK, 20), anchor="mm")
    return canvas


def main(out: Path) -> None:
    """Write every slide into `out`."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        videos: dict[str, Path] = {}
        for name, headline, note, shots in SLIDES:
            for card, _ in shots:
                if card not in videos:
                    videos[card] = Path(folder) / f"{card}.mp4"
                    blob = subprocess.run(["git", "show", f"{SOURCE}/{card}.mp4"], check=True, capture_output=True)
                    videos[card].write_bytes(blob.stdout)
            slide(headline, note, [frame(videos[card], at) for card, at in shots]).save(out / f"{name}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
