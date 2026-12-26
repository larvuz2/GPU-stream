# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cuts the waiting out of V55, V29, and V30, and lays the versions out for the readers.

`python3 cut.py FROM TO ROUND`: FROM holds the Sound designer's three films, TO gets the cuts that the round shows and, for
each reader, a folder with a film's parts of four seconds, two frames a second. A folder's name does not say which version
it holds. Round 1 compares each film with its short version; round 2 shows `V29-shorter` beside two whole films;
round 3 compares V30 with `V30-fewer`, each beside the same two films.
"""

import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FPS = 30
SECONDS = {"V55": 19.5, "V29": 20.0, "V30": 18.0}
# The frames that stay, first and one past the last. None is the end of the film.
KEEP = {
    "V55-short": [(0, 78), (178, None)],
    "V29-short": [(0, 42), (150, 186), (210, None)],
    "V30-short": [(0, 42), (255, None)],
    "V29-shorter": [(0, 42), (150, 186), (210, 300), (390, None)],
    "V30-fewer": [(0, 42), (120, None)],
}
# For each round, what each reader sees, in the order shown.
ROUNDS = {
    "1": [
        ["V55-short", "V29", "V30-short"],
        ["V55", "V29-short", "V30"],
        ["V29-short", "V30-short", "V55"],
        ["V29", "V30", "V55-short"],
        ["V30-short", "V55-short", "V29"],
        ["V30", "V55", "V29-short"],
        ["V55-short", "V30", "V29-short"],
        ["V55", "V30-short", "V29"],
    ],
    "2": [
        ["V55", "V29-shorter", "V30"],
        ["V29-shorter", "V30", "V55"],
        ["V30", "V55", "V29-shorter"],
        ["V30", "V29-shorter", "V55"],
    ],
    "3": [
        ["V30", "V55", "V29-shorter"],
        ["V30-fewer", "V55", "V29-shorter"],
        ["V55", "V30-fewer", "V29-shorter"],
        ["V55", "V30", "V29-shorter"],
        ["V29-shorter", "V55", "V30"],
        ["V29-shorter", "V55", "V30-fewer"],
        ["V29-shorter", "V30-fewer", "V55"],
        ["V29-shorter", "V30", "V55"],
    ],
}


def ffmpeg(*args: str) -> None:
    """Runs ffmpeg, and stops at its first error."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def shorten(src: pathlib.Path, out: pathlib.Path, name: str) -> None:
    """Joins the kept frames, with a fade of 20 ms at each seam of the sound so that it does not click."""
    parts, names = [], ""
    for i, (a, b) in enumerate(KEEP[name]):
        b = b or round(SECONDS[name[:3]] * FPS)
        length = (b - a) / FPS
        parts.append(
            f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]"
        )
        parts.append(
            f"[0:a]atrim={a / FPS}:{b / FPS},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.02,afade=t=out:st={length - 0.02}:d=0.02[a{i}]"
        )
        names += f"[v{i}][a{i}]"
    graph = ";".join(parts) + f";{names}concat=n={len(KEEP[name])}:v=1:a=1[v][a]"
    video = [
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-maxrate",
        "6500k",
        "-bufsize",
        "13000k",
        "-pix_fmt",
        "yuv420p",
    ]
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
    """Makes the cuts of one round, then the folders of its readers."""
    src, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    readers = ROUNDS[sys.argv[3]]
    cuts = sorted({name for picks in readers for name in picks if name in KEEP})
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                lambda name: shorten(
                    src / f"{name[:3]}.mp4", out / f"{name}.mp4", name
                ),
                cuts,
            )
        )
        jobs = [
            pool.submit(
                sheets,
                (out if name in KEEP else src) / f"{name}.mp4",
                out / f"reader-{r}" / f"video-{n}",
            )
            for r, picks in enumerate(readers, 1)
            for n, name in enumerate(picks, 1)
        ]
        for job in jobs:
            job.result()


main()
