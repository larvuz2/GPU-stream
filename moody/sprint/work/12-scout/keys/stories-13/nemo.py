# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How often a station passes over the loneliest place at sea: `python3 nemo.py`.

A circular orbit 420 km up, tilted 51.6 degrees, once round in 92.9 minutes, over a round Earth that turns; sixty days,
a step every ten seconds. Not a forecast for any day. Prints how near it comes, and the gaps between passes.
"""

import numpy as np

EARTH, UP, TILT, ROUND, DAY = 6371.0, 420.0, np.radians(51.6), 92.9 * 60, 86164.0
LAT, LON = np.radians(-48.877), np.radians(-123.393)


def main() -> None:
    t = np.arange(0, 60 * 86400, 10.0)
    a = 2 * np.pi * t / ROUND
    node = -np.radians(5.0) * t / 86400
    x, y, z = np.cos(a), np.sin(a) * np.cos(TILT), np.sin(a) * np.sin(TILT)
    ship = (EARTH + UP) * np.stack(
        [x * np.cos(node) - y * np.sin(node), x * np.sin(node) + y * np.cos(node), z], 1
    )
    lon = LON + 2 * np.pi * t / DAY
    here = EARTH * np.stack(
        [
            np.cos(LAT) * np.cos(lon),
            np.cos(LAT) * np.sin(lon),
            np.full_like(t, np.sin(LAT)),
        ],
        1,
    )
    far = np.linalg.norm(ship - here, axis=1)
    seen = ((ship - here) * here).sum(1) > 0
    starts = np.flatnonzero(np.diff(seen.astype(int)) == 1)
    ends = np.flatnonzero(np.diff(seen.astype(int)) == -1)
    ends = ends[ends > starts[0]]
    passes = [
        (t[s], far[s:e].min(), t[e] - t[s]) for s, e in zip(starts, ends, strict=False)
    ]
    gaps = np.diff([p[0] for p in passes]) / 60
    print(
        f"{len(passes) / 60:.1f} passes a day above the horizon; nearest {min(p[1] for p in passes):.0f} km"
    )
    runs, now = [], 1
    for gap in gaps:
        if gap < 100:
            now += 1
        else:
            runs, now = [*runs, now], 1
    print("passes in a row, how often:", {n: runs.count(n) for n in sorted(set(runs))})
    print(
        f"longest pass {max(p[2] for p in passes) / 60:.0f} min; {np.mean(gaps < 100):.0%} of the next ones within 100 min"
    )
    print(
        f"typical short gap {np.median(gaps[gaps < 100]):.0f} min; share of the time nearer than 2688 km {np.mean(far < 2688):.0%}"
    )


if __name__ == "__main__":
    main()
