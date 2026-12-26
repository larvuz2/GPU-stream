# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Measure in a finished video what the Gatekeeper most often sends one back for.

    python3 measure.py <video.mp4> [...] > figures.jsonl

One JSON line per video, read from frames 180 pixels wide, ten a second. "Changed" is a pixel more than 20 levels
off in any channel, so grain and the coder's noise do not count.

- `open`: percent of the picture that changes at any time in the first second, against the first frame.
- `dark`: mean level, 0 to 255, of the first frame.
- `hold`, `hold_open`: seconds of the longest stretch in which under 2 percent of the picture changes from the
  stretch's start, in the whole film and among stretches starting in the first five seconds.
- `thirds`: mean difference, in percent of full scale, between the average pictures of neighboring thirds.
- `later`: median percent of the picture that differs from the picture five seconds on.
- `empty`, `empty_low`: percent of small squares with nothing in them, in the whole frame and its lower 40 percent.
- `cover`: percent of the picture that stands still with detail in it, with movement on three sides or more, in the
  worst two seconds of the first five.
- `tail`: seconds of silence (-45 dB) at the end.
- `sharp`: what a picture loses at half size, against what it loses at a quarter; low is a picture that was enlarged.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

WIDTH, HEIGHT, RATE, CELL = 180, 320, 10, 10


def frames(video: Path) -> np.ndarray:
    """The video as an array of small RGB frames, `RATE` a second."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", str(video), "-vf", f"fps={RATE},scale={WIDTH}:{HEIGHT}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)


def changed(one: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Which pixels differ by more than 20 levels in any channel."""
    return (np.abs(one.astype(np.int16) - other) > 20).any(-1)


def cells(values: np.ndarray, how: str) -> np.ndarray:
    """`values` (height by width) reduced over squares of `CELL` pixels by the array method `how`."""
    tiles = values.reshape(HEIGHT // CELL, CELL, WIDTH // CELL, CELL)
    return getattr(getattr(tiles, how)(3), how)(1)


def holds(film: np.ndarray) -> list[tuple[float, float]]:
    """For a start every half second, the start and the seconds until 2 percent of the picture has changed."""
    found = []
    for start in range(0, len(film) - 1, RATE // 2):
        end = start + 1
        while end < len(film) and changed(film[start], film[end]).mean() < 0.02:
            end += 1
        found.append((start / RATE, (end - start) / RATE))
    return found


def covered(film: np.ndarray) -> float:
    """The largest share of cells, over two-second windows, that are still, detailed, and moved around."""
    worst = 0.0
    for start in range(0, 3 * RATE + 1, RATE // 2):
        window = film[start:start + 2 * RATE]
        moves = cells(np.mean([changed(window[0], frame) for frame in window[1:]], 0), "mean") > 0.05
        gray = window[0].mean(-1)
        detail = cells(gray, "max") - cells(gray, "min") > 60
        reach = 4
        padded = np.pad(moves, reach)
        sides = sum(np.any([np.roll(padded, (dy * step, dx * step), (0, 1)) for step in range(1, reach + 1)], 0).astype(int)
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)))[reach:-reach, reach:-reach]
        worst = max(worst, float((~moves & detail & (sides >= 3)).mean()))
    return worst


def sharpness(video: Path, seconds: float) -> float:
    """Detail lost at half size over detail lost at quarter size, the mean of four frames."""
    ratios = []
    for at in (0.125, 0.375, 0.625, 0.875):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at * seconds:.3f}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        frame = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3)
        gray = Image.fromarray(frame).convert("L")
        full = np.asarray(gray, np.float32)
        lost = [np.std(full - np.asarray(gray.resize((1080 // by, 1920 // by), Image.Resampling.LANCZOS).resize((1080, 1920), Image.Resampling.BICUBIC), np.float32)) for by in (2, 4)]
        ratios.append(lost[0] / max(lost[1], 1e-6))
    return float(np.mean(ratios))


def measure(video: Path) -> dict[str, object]:
    """Every figure of the module's list for one video."""
    film = frames(video)
    seconds = len(film) / RATE
    stretches = holds(film)
    thirds = [part.mean(0) for part in np.array_split(film, 3)]
    grays = [frame.mean(-1) for frame in film[::RATE]]
    blank = np.array([cells(gray, "max") - cells(gray, "min") < 12 for gray in grays])
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "silencedetect=n=-45dB:d=0.3", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    starts, ends = ([float(value) for value in re.findall(rf"silence_{edge}: (-?[\d.]+)", heard)] for edge in ("start", "end"))
    tail = seconds - starts[-1] if starts and (len(ends) < len(starts) or ends[-1] > seconds - 0.15) else 0.0
    figures = {
        "seconds": seconds,
        "open": 100 * np.any([changed(film[0], frame) for frame in film[1:RATE + 1]], 0).mean(),
        "dark": film[0].mean(),
        "hold": max(length for _, length in stretches),
        "hold_open": max(length for start, length in stretches if start <= 5),
        "thirds": np.mean([np.abs(thirds[at] - thirds[at + 1]).mean() for at in (0, 1)]) / 2.55,
        "later": 100 * np.median([changed(film[at], film[at + 5 * RATE]).mean() for at in range(0, len(film) - 5 * RATE, RATE // 2)]),
        "empty": 100 * blank.mean(),
        "empty_low": 100 * blank[:, int(blank.shape[1] * 0.6):].mean(),
        "cover": 100 * covered(film),
        "tail": tail,
        "sharp": sharpness(video, seconds),
    }
    return {"version": video.stem, **{name: round(float(value), 3) for name, value in figures.items()}}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(measure, map(Path, sys.argv[1:])):
            print(json.dumps(result), flush=True)
