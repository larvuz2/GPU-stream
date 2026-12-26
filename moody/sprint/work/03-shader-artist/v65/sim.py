# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The fireflies of V65: a pulse-coupled model of blinking, run once for the picture and the sound.

Every firefly blinks every `PERIOD` seconds. When one it can see (one of its `SEEN` nearest) blinks, a firefly
that is watching moves its own next blink a little toward that moment. Nobody leads. The order in which they
start to watch is staged, outward from the hero, so that the story can be followed: the hero first, watching its
one neighbor, then the others. At `GUST` they are all set back to the phases that run into the opening ones, so
the film loops.

`python3 sim.py` writes `track.glsl`, the whole film's table, which `v65.glsl` reads; `make.py` draws the film
in parts, each with the part's own table.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

SECONDS, FPS, PERIOD = 22.0, 30, 1.25
COUNT, SEEN, STEP = 150, 40, 0.002
NOTICE, SPREAD, GUST = 3.0, 8.4, 20.6
HERO, NEIGHBOR = (0.40, 0.85), (0.74, 1.26)


def places(random: np.random.Generator) -> np.ndarray:
    """The hero, its neighbor, and the rest scattered through the wood, clear of those two."""
    spots = [HERO, NEIGHBOR]
    while len(spots) < COUNT:
        spot = (random.uniform(-0.6, 1.6), random.uniform(0.05, 1.95))
        near_two = np.hypot(spot[0] - HERO[0], spot[1] - HERO[1]) < 0.3 or np.hypot(spot[0] - NEIGHBOR[0], spot[1] - NEIGHBOR[1]) < 0.17
        if not near_two and min(np.hypot(spot[0] - x, spot[1] - y) for x, y in spots) > 0.085:
            spots.append(spot)
    return np.array(spots)


def run() -> tuple[np.ndarray, list[list[float]]]:
    """Where the fireflies are, and when each one blinks."""
    random = np.random.default_rng(65)
    spots = places(random)
    apart = np.linalg.norm(spots[:, None] - spots[None], axis=2)
    seen = np.zeros((COUNT, COUNT), bool)
    for i in range(COUNT):
        seen[i, np.argsort(apart[i])[1 : SEEN + 1]] = True
    around_hero = seen[0].copy()
    seen[0] = False
    seen[0, 1] = True
    from_hero = apart[0] / apart[0].max()
    watches = SPREAD + 3.0 * from_hero + random.uniform(0, 0.3, COUNT)
    watches[0], watches[1] = NOTICE, SPREAD
    # A phase is the fraction of a period since the last blink. The neighbor blinks at 0.01 s, the hero 0.5 s later.
    phase = random.uniform(0, 1, COUNT)
    # The neighbor and the dozen lights nearest the hero open already in step, so the hero is seen to be out.
    phase[np.argsort(apart[0])[1:13]] = 1 - 0.012 / PERIOD
    phase[1] = 1 - 0.012 / PERIOD
    phase[0] = 1 - 0.55 / PERIOD
    start = phase.copy()
    blinks: list[list[float]] = [[] for _ in range(COUNT)]
    gusted = False
    for n in range(round(SECONDS / STEP)):
        now = n * STEP
        if now >= GUST and not gusted:
            gusted = True
            phase = (start - (SECONDS - now) / PERIOD) % 1.0
        phase = phase + STEP / PERIOD
        if now >= SPREAD:
            seen[0] = around_hero
        fired = np.flatnonzero(phase >= 1.0)
        phase[fired] -= 1.0
        for j in fired:
            blinks[j].append(round(now + STEP, 3))
        if gusted:
            continue
        for j in fired:
            for i in np.flatnonzero(seen[:, j] & (watches <= now)):
                error = phase[i] - round(phase[i])
                pull = 0.44 if i == 0 and now < SPREAD else 2.0 / SEEN
                phase[i] = (phase[i] - pull * error) % 1.0
    return spots, blinks


def envelope(since: np.ndarray) -> float:
    """The light of one firefly `since` seconds after each of its blinks, as `shine` in `v65.glsl` draws it."""
    return float(min(1.0, np.where(since < 0, np.exp(-(since**2) / 0.0016), np.exp(-np.maximum(since, 0) / 0.18)).sum()))


def together(blinks: list[list[float]], at: float) -> float:
    """The share of fireflies whose blink nearest to `at` is within 0.1 s of it."""
    return float(np.mean([min(abs(t - at) for t in own) < 0.1 for own in blinks]))


def table(spots: np.ndarray, blinks: list[list[float]], start: float, end: float) -> str:
    """The GLSL table for the frames from `start` to `end`.

    Only the blinks those frames can show are written: SwiftShader, which draws them, slows with the size of a
    constant array, so a film is drawn in short parts, each with its own table.
    """
    rows = [[t for t in own if start - 0.9 < t < end + 0.2] for own in blinks]
    width = max(1, *(len(row) for row in rows))
    rows = [row + [999.0] * (width - len(row)) for row in rows]
    first = round(start * FPS)
    glow = [
        sum(envelope(frame / FPS - np.array(own)) for own in blinks) / COUNT
        for frame in range(first, round(end * FPS))
    ]
    text = [
        f"const int COUNT = {COUNT};",
        f"const int BLINKS = {width};",
        f"const int GLOW_FIRST = {first};",
        f"const float GROUP = {np.sort(np.linalg.norm(spots - spots[0], axis=1))[12] + 1e-3:.4f};",
        "const vec2 SPOT[COUNT] = vec2[](" + ",".join(f"vec2({x:.4f},{y:.4f})" for x, y in spots) + ");",
        "const float BLINK[COUNT * BLINKS] = float[](" + ",".join(f"{t:.3f}" for row in rows for t in row) + ");",
        f"const float GLOW[{len(glow)}] = float[](" + ",".join(f"{v:.4f}" for v in glow) + ");",
    ]
    return "\n".join(text) + "\n"


def main() -> None:
    """Write the table and say how close to one the wood gets."""
    spots, blinks = run()
    print("hero", blinks[0][:9])
    print("neighbor", blinks[1][:9])
    for at in blinks[0]:
        if at > 10:
            print(f"{at:6.2f} together {together(blinks, at):.2f}")
    (Path(__file__).resolve().parent / "track.glsl").write_text(table(spots, blinks, 0, SECONDS), encoding="utf-8")


if __name__ == "__main__":
    main()
