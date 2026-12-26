<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: moving-tiles

A is without the idea: every frame whole. B has it: one plate, then only the rectangles around the marbles. Chosen by a random
draw. Frames 290 to 319 of V28, a region of 810x1440 of its plate, Cycles at 12 samples with the denoiser and one seed.

| | Seconds, 4 cores |
|---|---|
| A, 30 whole frames | 424 (14.1 a frame) |
| B, its 107 rectangles | 52, and 14 for the plate |

B took 6.4 times less for this second, 8.2 without the plate. A few short tests ran beside A for part of it, so its time is a little
high; the times in `ideas/moving-tiles.md` had the machine to themselves.

Over the 30 frames, of 255: the mean difference is at most 0.23, and about 10 pixels a frame differ by more than 12, on the marbles'
highlights. The largest weakness seen: the soft shadow above a marble reaches past its rectangle, so B has a faint straight edge there on
the plain board, enlarged and looked for. A larger rectangle would cure it.

`draw.py` (with V28's `run.py` and `render.py` beside it), then `pair.py`; `bench.py` is the timing.
