# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the machine's rendering tools share: where renders go, frames made a video, pictures laid out on a sheet.

Unreal's tools (`unreal/render.py`, `unreal/unreal_tool.py`) and Blender's
(`blender/blender_tool.py`) each render in their own application and finish
the same way: into `renders/` in the session's project folder, a range of
frames encoded as an H.264 MP4 any browser plays, several pictures side by
side on one sheet, and a failure said in a sentence with an exit status. This
is that finish, written once. It needs no application: FFmpeg for the video,
and Pillow, imported where a sheet is drawn, for the pictures.
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
ENCODE = {
    "glimpse": ["-preset", "veryfast", "-crf", "28"],
    "good": ["-preset", "medium", "-crf", "20"],
    "final": ["-preset", "medium", "-crf", "18"],
}
# What the line starts with on which the part of Blender's tools that runs in Blender answers the part that runs outside
RESULT_PREFIX = "MOODY_TOOL "


def project_folder() -> Path:
    """The session's project folder, where renders are written."""
    finder = shutil.which("selkies-modal-project")
    if finder is not None:
        return Path(subprocess.run([finder], check=True, capture_output=True, text=True).stdout.strip())
    return Path.home() / "workspace" / "projects" / "default"


def renders() -> Path:
    """The project folder's `renders/`, made if it is not there yet."""
    folder = project_folder() / "renders"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def slug(name: str) -> str:
    """A name as a file name: its letters and digits, lowercase, the rest made hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def fail(status: int, message: str) -> NoReturn:
    """Say why the tool did not do its work and end with `status`."""
    print(message, file=sys.stderr)
    sys.exit(status)


def encode(frames_folder: Path, fps: float, video: Path, preset: str, sound: str | None = None) -> None:
    """Make the frames an H.264 MP4 that plays in any browser, with `sound` under them where one is given, cut to their length.

    Raises:
        SystemExit: 5 where ffmpeg fails or there are no frames.
    """
    images = sorted(path for path in frames_folder.iterdir() if path.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not images:
        fail(5, f"The render wrote no frames into {frames_folder}.")
    command = [
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-pattern_type", "glob",
        "-i", str(frames_folder / f"*{images[0].suffix}"), *(["-i", sound, "-c:a", "aac", "-b:a", "192k", "-shortest"] if sound else []),
        "-c:v", "libx264", *ENCODE[preset], "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-movflags", "+faststart", str(video),
    ]
    finished = subprocess.run(command, capture_output=True, text=True)
    if finished.returncode != 0:
        fail(5, f"ffmpeg could not make the video: {finished.stderr.strip()[-300:]}")


def font(size: int):
    """The labels' font: DejaVu Sans where the machine has it, else Pillow's own."""
    from PIL import ImageFont

    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def contact_sheet(entries: list[dict], sheet: Path, cell: int | tuple[int, int] = 256, columns: int = 6) -> Path | None:
    """Lay pictures out in a grid, each labeled under it with its name; returns the sheet, or `None` for none.

    `cell` is a cell's side, or its width and height where the pictures are not square.
    """
    from PIL import Image, ImageDraw

    pictures = [entry for entry in entries if Path(entry["picture"]).is_file()]
    if not pictures:
        return None
    width, height = (cell, cell) if isinstance(cell, int) else cell
    columns = min(columns, len(pictures))
    rows = math.ceil(len(pictures) / columns)
    label = 28
    image = Image.new("RGB", (columns * width, rows * (height + label)), (16, 16, 16))
    draw = ImageDraw.Draw(image)
    lettering = font(15)
    for index, entry in enumerate(pictures):
        row, column = divmod(index, columns)
        with Image.open(entry["picture"]) as picture:
            image.paste(picture.convert("RGB").resize((width, height)), (column * width, row * (height + label)))
        name = entry["name"] if len(entry["name"]) <= 30 else entry["name"][:29] + "…"
        draw.text((column * width + 8, row * (height + label) + height + 5), name, fill=(220, 220, 220), font=lettering)
    image.save(sheet)
    return sheet


def side_by_side(pictures: list[tuple[str, Path]], sheet: Path, scale: float = 0.5) -> Path:
    """Lay labeled pictures out two to a row, each at `scale` of its size (half unless given), the label in its corner."""
    from PIL import Image, ImageDraw

    opened = [(label, Image.open(path).convert("RGB")) for label, path in pictures]
    width, height = (round(side * scale) for side in opened[0][1].size)
    columns = 2 if len(opened) > 1 else 1
    rows = math.ceil(len(opened) / columns)
    image = Image.new("RGB", (columns * width, rows * height), (0, 0, 0))
    draw = ImageDraw.Draw(image)
    lettering = font(max(16, height // 18))
    for index, (label, picture) in enumerate(opened):
        row, column = divmod(index, columns)
        image.paste(picture.resize((width, height)), (column * width, row * height))
        draw.rectangle((column * width, row * height, column * width + len(label) * height // 30 + 24, row * height + height // 12), fill=(0, 0, 0))
        draw.text((column * width + 10, row * height + 6), label, fill=(255, 255, 255), font=lettering)
        picture.close()
    image.save(sheet)
    return sheet
