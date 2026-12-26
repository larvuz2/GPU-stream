# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cuts the waiting out of V55, V29, and V30, and lays both versions of each out for the readers.

`python3 cut.py FROM TO`: FROM holds the Sound designer's three films, TO gets `<card>-short.mp4` and, for each
reader, a folder with a film's parts of four seconds, two frames a second. A folder's name does not say which version it holds.
"""

import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FPS = 30
# The frames that stay, first and one past the last. None is the end of the film.
KEEP = {
    "V55": [(0, 78), (178, None)],
    "V29": [(0, 42), (150, 186), (210, None)],
    "V30": [(0, 42), (255, None)],
}
SECONDS = {"V55": 19.5, "V29": 20.0, "V30": 18.0}
# For each reader the three films in the order shown, and whether each is the short version.
READERS = [
    [("V55", 1), ("V29", 0), ("V30", 1)],
    [("V55", 0), ("V29", 1), ("V30", 0)],
    [("V29", 1), ("V30", 1), ("V55", 0)],
    [("V29", 0), ("V30", 0), ("V55", 1)],
    [("V30", 1), ("V55", 1), ("V29", 0)],
    [("V30", 0), ("V55", 0), ("V29", 1)],
    [("V55", 1), ("V30", 0), ("V29", 1)],
    [("V55", 0), ("V30", 1), ("V29", 0)],
]


def ffmpeg(*args: str) -> None:
    """Runs ffmpeg, and stops at its first error."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def shorten(src: pathlib.Path, out: pathlib.Path, card: str) -> None:
    """Joins the kept frames, with a fade of 20 ms at each seam of the sound so that it does not click."""
    parts, names = [], ""
    for i, (a, b) in enumerate(KEEP[card]):
        b = b or round(SECONDS[card] * FPS)
        length = (b - a) / FPS
        parts.append(
            f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]"
        )
        parts.append(
            f"[0:a]atrim={a / FPS}:{b / FPS},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.02,afade=t=out:st={length - 0.02}:d=0.02[a{i}]"
        )
        names += f"[v{i}][a{i}]"
    graph = ";".join(parts) + f";{names}concat=n={len(KEEP[card])}:v=1:a=1[v][a]"
    video = ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]
    sound = ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    ffmpeg(
        "-i",
        str(src),
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-map",
        "[a]",
        *video,
        *sound,
        str(out),
    )


def sheets(film: pathlib.Path, folder: pathlib.Path) -> None:
    """Writes `part-1.jpg` and on, eight frames each."""
    folder.mkdir(parents=True, exist_ok=True)
    ffmpeg(
        "-i",
        str(film),
        "-vf",
        "fps=2,scale=270:-1,tile=4x2:padding=6",
        "-q:v",
        "3",
        str(folder / "part-%d.jpg"),
    )


def main() -> None:
    """Makes the three short films, then the folders of the eight readers."""
    src, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    films = {(card, 0): src / f"{card}.mp4" for card in KEEP}
    films |= {(card, 1): out / f"{card}-short.mp4" for card in KEEP}
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda card: shorten(films[card, 0], films[card, 1], card), KEEP))
        jobs = [
            pool.submit(sheets, films[pick], out / f"reader-{r}" / f"video-{n}")
            for r, picks in enumerate(READERS, 1)
            for n, pick in enumerate(picks, 1)
        ]
        for job in jobs:
            job.result()


main()
