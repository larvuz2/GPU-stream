# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Per stretch, how many samples late a finished file's sound is against its source, and how alike.

    cutroom lag SOURCE FINISHED [SECONDS] [MOST]

Decodes the first sound stream of both files to 48 kHz mono and, for every
stretch of `SECONDS` (1 unless given) of SOURCE, finds the shift within
`MOST` samples either way (4800, a tenth of a second, unless given) at which
FINISHED's sound correlates best with it. Prints the sample counts, then a
line per stretch, here for a copy made 37 samples late:

    364364 source samples, 364544 finished samples
       0.10 s  late by +37 samples  r 1.0000
       1.10 s  late by +37 samples  r 1.0000

`late by` is how many samples later FINISHED's sound is (negative: earlier),
and `r` the correlation of the two stretches at that shift, 1 where they are
the same. A lag of exactly `MOST` either way is marked
`AT THE EDGE OF THE SEARCH`: the true lag may be further, so search wider.
On sound that repeats (a steady tone, a loop) every whole period matches as
well, so such a stretch reads a lag that is not there; check it where the
sound starts or ends. Stretches start `MOST` samples in, so the search never
leaves either file.

The correlation is NumPy's FFT over each stretch's search window, the
`valid` part of a cross-correlation, so the command needs no package beyond
NumPy.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000
"""The sample rate both sounds are decoded at."""


def sound(path: str) -> np.ndarray:
    """A file's first sound stream as 48 kHz mono float32 samples; the script ends where it has none to decode."""
    done = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
        capture_output=True,
    )
    if done.returncode != 0:
        sys.exit(f"no sound could be read from {path}: {done.stderr.decode(errors='replace').strip()[-400:]}")
    return np.frombuffer(done.stdout, np.float32)


def correlate_valid(window: np.ndarray, stretch: np.ndarray) -> np.ndarray:
    """The `valid` cross-correlation of a window with a shorter stretch: entry `k` is `sum(window[k + n] * stretch[n])`.

    Computed as a circular correlation the window's length long: with the
    stretch padded to that length, the shifts 0 to `len(window) -
    len(stretch)` never wrap, so they are the valid part exactly.
    """
    size = len(window)
    full = np.fft.irfft(np.fft.rfft(window, size) * np.conj(np.fft.rfft(stretch, size)), size)
    return full[: size - len(stretch) + 1]


def lags(a: np.ndarray, b: np.ndarray, step: int, most: int) -> list[str]:
    """The line printed for each stretch of `step` samples of `a`, searched in `b` within `most` samples."""
    lines = []
    for s in range(most, min(len(a), len(b)) - step - most + 1, step):
        lag = int(np.argmax(correlate_valid(b[s - most : s + step + most], a[s : s + step]))) - most
        r = np.corrcoef(a[s : s + step], b[s + lag : s + lag + step])[0, 1]
        edge = "  AT THE EDGE OF THE SEARCH" * (abs(lag) == most)
        lines.append(f"{s / RATE:7.2f} s  late by {lag:+d} samples  r {r:.4f}{edge}")
    return lines


def a_file(path: str) -> str:
    """An argument naming a file to read: one that is not there is refused with the folder it was looked for in."""
    if not Path(path).is_file():
        raise argparse.ArgumentTypeError(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def main() -> None:
    """Read both sounds and print each stretch's lag."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("source", type=a_file)
    ap.add_argument("finished", type=a_file)
    ap.add_argument("seconds", nargs="?", type=float, default=1.0, help="the length of a stretch")
    ap.add_argument("most", nargs="?", type=int, default=4800, help="samples searched either way")
    a = ap.parse_args()
    source, finished = sound(a.source), sound(a.finished)
    print(f"{len(source)} source samples, {len(finished)} finished samples")
    for line in lags(source, finished, int(RATE * a.seconds), a.most):
        print(line)


if __name__ == "__main__":
    main()
