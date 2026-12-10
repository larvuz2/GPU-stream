# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The small picture of a stored file that the page draws at once: which files have one, and how it is made.

A library tile, an entry opened, and a preview in the conversation are drawn
from files that run to megabytes (a generated PNG is 4 MB on average), and
Storage on the project's plan has no transformations to scale one down. So
the control plane makes the small picture itself: a JPEG no larger than
`THUMB_PIXELS` on its long side, of a picture scaled down, of a video's
opening, or of a PDF's first page, stored in the `library` bucket beside the
file (`path_of`) and kept on the file's media item as `thumb`, which a
reading signs with the file (`Sessions.shown_assets`, `Sessions.shown_events`).

A video's picture is the first of its opening frames that is not black and
not still fading in (`opening_frame`), looked for over its first
`OPENING_SECONDS`: a film that fades in, or opens on a few seconds of black,
would otherwise stand in the grid, a card, or a player as a black square. A
film whose whole opening is black has no picture (`NoThumb`), so the page
draws its neutral placeholder rather than a black one.

The file is one a model generated or a person uploaded, so it is parsed the
way `look` parses one (`looking.py`): in a directory made for it, by a child
that is not the worker's user, with an empty environment, reading files and
nothing over the network, and for `THUMB_SECONDS` at most, so a file that
arrives is never held up for long by its picture. A file over
`THUMB_SOURCE_BYTES` is not read for one, and ffmpeg refuses a picture or a
frame of more than `MAX_PIXELS` before decoding it, so a small file that
declares a vast picture (a decompression bomb) cannot take the worker's
memory.

Two failures are told apart. `NoThumb` is the file's own verdict (it is not
what it says, it declares too many pixels, it took too long), which the
control plane remembers so the file is never read for a picture again.
`Unavailable` is the machine's fault (no ffmpeg, no pdftoppm, no account to
run the child as, a program that would not start), which is never
remembered: a later job tries the file again. Nothing fails for either.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from looking import SOURCE, NoPicture, holding, run, unprivileged
from reading import limited

# The long side of a picture, in pixels; a smaller original keeps its size
THUMB_PIXELS = 512
# ffmpeg's JPEG quality, 2 (best) to 31: a 512-pixel photograph comes out at 25 to 45 KB, pure noise at 70
THUMB_QUALITY = "5"
# The largest picture kept: anything over it is not a small picture
THUMB_BYTES = 200 * 1024
# How long making one picture may take
THUMB_SECONDS = 15
# The largest file read for a picture
THUMB_SOURCE_BYTES = 100 * 1024 * 1024
# The most pixels ffmpeg decodes of one picture or frame: an 8K frame is 33 million
MAX_PIXELS = 50_000_000
# How much of a video's opening is looked at, and how many frames a second of it: long enough for a slow fade
# or a title card's black lead-in, short enough that a 4K film is decoded well inside `THUMB_SECONDS`
OPENING_SECONDS = 10
OPENING_RATE = 2
# How far ahead a frame is compared with, in seconds: one under half as bright as a frame this soon after it is
# still fading in
FADE_SECONDS = 4
# The mean brightness (0 to 255) under which a frame is black, whatever the rest are
BLACK_LEVEL = 24
# What a picture's path ends with, beside its file's path
SUFFIX = ".thumb.jpg"
PICTURE = "thumb.jpg"
# What the picture fits in: its long side `THUMB_PIXELS`, never larger than the original
FIT = f"scale='min({THUMB_PIXELS},iw)':'min({THUMB_PIXELS},ih)':force_original_aspect_ratio=decrease"


class NoThumb(Exception):
    """Why no picture can be made of a file: the file's own verdict, which is kept."""


class Unavailable(Exception):
    """Why this machine could make no picture now, which says nothing of the file: it is tried again."""


def source_of(item: dict[str, Any]) -> str | None:
    """What a media item's picture is made from: `image`, `video`, `pdf`, or nothing for a file that has none.

    A PDF is a `file` to the library (`service.media_kind`), known by its
    content type or else its name.
    """
    if item.get("kind") in ("image", "video"):
        return str(item["kind"])
    name = str(item.get("name") or item.get("path") or "").lower()
    if item.get("kind") == "file" and (item.get("content_type") == "application/pdf" or name.endswith(".pdf")):
        return "pdf"
    return None


def path_of(path: str) -> str:
    """Where the picture of the file at `path` is stored: beside it, in the same folder of the same bucket."""
    return f"{path}{SUFFIX}"


def opening_frame(levels: list[float]) -> int | None:
    """Which of a video's opening frames stands for it, by each one's mean brightness; `None` where all are black.

    The first that is not black and at least half as bright as the
    brightest of the frames within `FADE_SECONDS` after it, so a fade in, fast
    or slow, is passed over while a dark scene that holds is not. Comparing
    with the frames just ahead, rather than the brightest of the whole
    opening, keeps a dark first shot from being passed over for a bright one
    seconds later.
    """
    ahead = FADE_SECONDS * OPENING_RATE
    return next(
        (
            index
            for index, level in enumerate(levels)
            if level >= BLACK_LEVEL and level >= max(levels[index : index + ahead + 1]) / 2
        ),
        None,
    )


def ffmpeg() -> str:
    """Where ffmpeg is.

    Raises:
        Unavailable: The machine has none.
    """
    found = shutil.which("ffmpeg")
    if found is None:
        raise Unavailable("this machine has no ffmpeg")
    return found


def command(source: str) -> list[str]:
    """The command that makes the picture of a file held as `looking.SOURCE`, in the directory that holds it.

    A picture and a PDF write `PICTURE`. A video writes its opening frames,
    `frame1.jpg` on, with each one's mean brightness in `levels.txt`, which
    `opening_frame` chooses among.

    Every ffmpeg reading declines a picture of more than `MAX_PIXELS`
    (`-max_pixels`, an input option), before it decodes a pixel.

    Raises:
        Unavailable: The machine has no program that reads the file.
    """
    if source == "pdf":
        pdftoppm = shutil.which("pdftoppm")
        if pdftoppm is None:
            raise Unavailable("this machine has no pdftoppm")
        return limited(
            [pdftoppm, "-f", "1", "-l", "1", "-singlefile", "-scale-to", str(THUMB_PIXELS), "-jpeg", "-jpegopt",
             "quality=80", SOURCE, Path(PICTURE).stem]
        )
    base = [ffmpeg(), "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS)]
    if source == "video":
        stats = "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=levels.txt"
        return limited(
            [*base, "-t", str(OPENING_SECONDS), "-i", SOURCE, "-vf", f"fps={OPENING_RATE},{FIT},{stats}",
             "-frames:v", str(OPENING_SECONDS * OPENING_RATE), "-q:v", THUMB_QUALITY, "frame%d.jpg"]
        )
    return limited([*base, "-i", SOURCE, "-frames:v", "1", "-vf", FIT, "-q:v", THUMB_QUALITY, PICTURE])


def make(data: bytes, source: str) -> bytes:
    """The picture of a file, as a JPEG: `source` is what `source_of` said of it.

    Raises:
        NoThumb: The file is too large to read for one, declares more than `MAX_PIXELS`, took longer
            than `THUMB_SECONDS`, made no picture of a size to keep, or is a video whose opening is black throughout.
        Unavailable: This machine cannot read it now: its program is missing or would not start,
            or there is no account to run it as.
    """
    if len(data) > THUMB_SOURCE_BYTES:
        raise NoThumb(f"it is over the {THUMB_SOURCE_BYTES // (1024 * 1024)} MB read for a picture")
    try:
        # What `run` would raise for a missing account is the machine's fault, so it is asked first
        unprivileged()
    except NoPicture as reason:
        raise Unavailable(str(reason)) from None
    try:
        with holding(data) as folder:
            try:
                ran = run(folder, command(source), THUMB_SECONDS)
            except NoPicture as reason:
                raise NoThumb(str(reason)) from None
            return chosen(folder, source, ran.returncode, ran.stderr)
    except OSError as error:
        raise Unavailable(str(error)) from None


def chosen(folder: Path, source: str, returncode: int, stderr: str) -> bytes:
    """The picture a finished command left in `folder`.

    Raises:
        NoThumb: It made none, one too large to keep, or, of a video, read only black frames.
    """
    picture = folder / PICTURE
    if source == "video":
        stats = folder / "levels.txt"
        text = stats.read_text(errors="replace") if stats.is_file() and not stats.is_symlink() else ""
        levels = [float(level) for level in re.findall(r"YAVG=([0-9.]+)", text)]
        index = opening_frame(levels)
        if returncode == 0 and levels and index is None:
            raise NoThumb(f"its first {OPENING_SECONDS} seconds are black")
        picture = folder / f"frame{(index or 0) + 1}.jpg"
    if returncode != 0 or not picture.is_file() or picture.is_symlink():
        raise NoThumb(stderr.strip()[-300:] or "it made no picture")
    if not 0 < picture.stat().st_size <= THUMB_BYTES:
        raise NoThumb("its picture came out too large to keep")
    return picture.read_bytes()
