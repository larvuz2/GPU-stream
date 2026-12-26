# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Find the moments of a video in which a part of the picture changes from one frame to the next.

A thing that arrives moves, so the pixels it crosses change over several frames. A thing that was never drawn arriving
is absent in one frame and whole in the next, and the same spot is still before and after. That is what is looked for:
a patch whose change at one frame is large and whose changes in the frames around it are small. A cut changes most of
the picture and is left out, since a cut is meant.

It cannot tell a fault from a choice: a caption, a light switched on, and a blink are jumps, too. It says where to look,
and `--sheet` draws the frame before and the frame after, side by side, for a person or an agent to decide.

It was tried on films with known faults and found one of four (`ideas/way-in.md`), so it is kept as the record of that
and is not a check to rely on.

    python3 jumps.py VIDEO [VIDEO ...] [--skip TOP-BOTTOM] [--sheet FOLDER] [--most N]
"""

import argparse
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

WIDTH, HEIGHT, FPS = 216, 384, 30
CELL = 8
"""The side of a patch, in pixels of the reduced picture: a twenty-seventh of the width."""
STEP = 22.0
"""The least mean change of a patch, of 255, that a viewer would see as something new."""
CALM = 0.3
"""The most a patch may change in the frames around, as a share of its jump."""
AROUND = 3
CUT = 0.4
"""The share of patches changing at once from which a frame is a cut."""


@dataclass
class Jump:
    """One patch or more changing at `frame`; the box is in patches, `size` their count, `step` their mean change."""

    frame: int
    size: int
    step: float
    box: tuple[int, int, int, int]


def frames(video: Path) -> np.ndarray:
    """Every frame of `video`, reduced, as `(count, HEIGHT, WIDTH, 3)`: read once, since reading is the slow part."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT}:flags=area,format=rgb24",
         "-f", "rawvideo", "-"],
        check=True, capture_output=True,
    ).stdout  # fmt: skip
    return np.frombuffer(raw, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)


def groups(mask: np.ndarray) -> list[np.ndarray]:
    """The connected groups of set patches, each as an array of `(row, column)`; diagonal neighbors touch."""
    left = {(int(r), int(c)) for r, c in np.argwhere(mask)}
    found = []
    while left:
        todo, group = [left.pop()], []
        while todo:
            r, c = todo.pop()
            group.append((r, c))
            near = {(r + i, c + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
            left -= near
            todo += near
        found.append(np.array(group))
    return found


def jumps(film: np.ndarray, skip: tuple[float, float] | None) -> list[Jump]:
    """The jumps of `film`, the largest first; `skip` is a band of the height, as shares, where captions stand."""
    gray = film.mean(axis=3, dtype=np.float32)
    change = np.abs(np.diff(gray, axis=0))
    count = len(change)
    patches = change.reshape(count, HEIGHT // CELL, CELL, WIDTH // CELL, CELL).mean(axis=(2, 4))
    if skip:
        patches[:, int(skip[0] * HEIGHT / CELL) : int(np.ceil(skip[1] * HEIGHT / CELL))] = 0
    found = []
    for at in range(count):
        now = patches[at]
        if (now > STEP / 2).mean() > CUT:
            continue
        around = [patches[n] for n in range(max(0, at - AROUND), min(count, at + AROUND + 1)) if n != at]
        # The largest and not the median: a moving edge also leaves most of its neighbors calm.
        calm = np.max(around, axis=0) <= CALM * now
        for group in groups((now > STEP) & calm):
            (top, left), (bottom, right) = group.min(axis=0), group.max(axis=0)
            step = float(now[group[:, 0], group[:, 1]].mean())
            found.append(Jump(at + 1, len(group), step, (int(left), int(top), int(right) + 1, int(bottom) + 1)))
    return sorted(found, key=lambda jump: -jump.size * jump.step)


def sheet(film: np.ndarray, found: list[Jump], out: Path) -> None:
    """Draw each jump as the frame before and the frame after, the place framed in red."""
    tiles = []
    for jump in found:
        pair = film[jump.frame - 1 : jump.frame + 1].copy()
        left, top, right, bottom = (side * CELL for side in jump.box)
        for picture in pair:
            picture[top:bottom, [left, right - 1]] = (255, 0, 0)
            picture[[top, bottom - 1], left:right] = (255, 0, 0)
        tiles.append(np.concatenate([*pair, np.zeros((HEIGHT, 8, 3), np.uint8)], axis=1))
    rows = [tiles[n : n + 4] for n in range(0, len(tiles), 4)]
    blank = np.zeros_like(tiles[0])
    Image.fromarray(np.concatenate([np.concatenate(r + [blank] * (4 - len(r)), axis=1) for r in rows])).save(out)


def main() -> None:
    """Print the jumps of every video named, and draw them where asked."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("videos", nargs="+", type=Path)
    parser.add_argument("--skip", help="a band of the height to leave out, such as 0.72-0.86")
    parser.add_argument("--sheet", type=Path, help="a folder for a picture of each video's jumps")
    parser.add_argument("--most", type=int, default=12)
    options = parser.parse_args()
    skip = tuple(float(part) for part in options.skip.split("-")) if options.skip else None
    for video in options.videos:
        film = frames(video)
        found = jumps(film, skip)
        print(f"{video.stem}: {len(found)} jumps")
        for jump in found[: options.most]:
            left, top, right, bottom = (side * CELL * 1080 // WIDTH for side in jump.box)
            print(f"  {jump.frame / FPS:6.2f} s  {jump.size:3} patches  {jump.step:4.0f}  x {left}-{right} y {top}-{bottom}")
        if options.sheet and found:
            options.sheet.mkdir(parents=True, exist_ok=True)
            sheet(film, found[: options.most], options.sheet / f"{video.stem}.jpg")


if __name__ == "__main__":
    main()
