# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V136's sound: the maker's picnic band and line, with recorded paper, pebbles, hats, goat, and footsteps.

    /opt/moody-tools/bin/python v136.py <empty work folder>

The maker's `bed.py` is run as far as its band, so their electronic swooshes, snaps, and bells are never made; CC0
recordings take their place, each on the second of what is seen. The first pebble's marimba note moves to the frame
the pebble lands. The goat's bite is the last joke: the band stops around it (`BITE`).
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film
from foley import Foley

SEAT = "04-motion-designer"
COMMIT = "912dc525"
SECONDS = 28.9
BITE = (25.35, 25.9)
# "lost?" ends softly
SOFT = ((22.0, -2.0),)


def speak(card: Path) -> np.ndarray:
    """The maker's take, made as their `remake.sh` makes it, peaking at 0.6; leaves the word times beside it."""
    seat = card.parents[1]
    subprocess.run([sys.executable, seat / "read_aloud.py", "script.txt", "--out", "voice", "--voice",
                    (card / "voice-name").read_text().strip(), "--speed", (card / "speed").read_text().strip(),
                    "--gap", "0.14"], cwd=card, check=True, stdout=subprocess.DEVNULL)
    name = card.relative_to(seat)
    subprocess.run(["cutroom", "motion", "time", name, "--voice", name / "voice.wav", "--script", name / "script.txt",
                    "--words", name / "voice.motion.json"], cwd=seat, check=True, stdout=subprocess.DEVNULL)
    said, rate = soundfile.read(card / "voice.wav")
    spoken = np.interp(np.arange(round(len(said) * RATE / rate)) / RATE, np.arange(len(said)) / rate, said)
    return fit(np.repeat(0.6 * spoken[:, None] / np.abs(spoken).max(), 2, axis=1), round(SECONDS * RATE))


def score(card: Path) -> tuple[np.ndarray, ModuleType]:
    """The maker's music, and the `band` module it was played with."""
    source = (card / "bed.py").read_text(encoding="utf-8")
    source = source[: source.index("talking = np.zeros")]
    note = '"marimba", [(6.5, 0.6'
    assert note in source
    (card / "music.py").write_text(source.replace(note, '"marimba", [(6.2, 0.6'), encoding="utf-8")
    sys.path.insert(0, str(card.parents[1]))
    made = runpy.run_path(str(card / "music.py"), run_name="__main__")
    return made["music"], sys.modules["band"]


def things(band: ModuleType, sounds: Foley) -> np.ndarray:
    """The recordings, each on the second of what it is seen to be, on the scale of a voice peaking at 0.6."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        band.place(total, sounds(name, pitch, seconds, low=low), at, gain)

    stone, earth = "impact-sounds/impactMining_000", "impact-sounds/impactSoft_heavy_000"
    place("opengameart/zipper-1", 0.53, -10, 1.4, 0.4)  # the map tears
    place("opengameart/paper-2", 0.55, -9, 0.8)
    place("opengameart/paper-4", 1.0, -20)
    place("opengameart/pop-1", 1.55, -24, 0.8)  # the wish
    place("rpg-audio/cloth1", 4.2, -19, 1.2, 0.4)  # the umbrella taken up
    place(earth, 4.88, -13, 0.9)  # planted
    for at in (6.2, 13.9):  # a pebble set down on earth
        place(stone, at, -18, 1.5, 0.12, low=4000)
        place(earth, at, -17, 1.4, 0.15, low=900)
    for at, name in ((8.45, "rpg-audio/cloth2"), (8.6, "rpg-audio/cloth3")):  # the hats go up
        place(name, at, -18, 1.3, 0.4)
    for i, at in enumerate((9.3, 9.85, 10.4)):  # the goat eats lunch
        place(f"opengameart/eat-{1 + i}", at, -19 - 2 * i, 1.0, 0.35)
    for i in range(4):  # a quarter of an hour
        place(f"opengameart/clock_tick-{1 + i % 2}", 10.45 + 0.25 * i, -22, 1.0, 0.15)
    for i in range(3):  # the goat strolls up to the answer
        place(f"impact-sounds/footstep_grass_00{i}", 18.05 + 0.28 * i, -24, 1.3)
    for i in range(6):  # off they go
        place(f"impact-sounds/footstep_grass_00{i % 5}", 19.6 + 0.3 * i, -21, 1.0 + 0.1 * (i % 2))
    for i in range(5):  # the goat trots in
        place(f"impact-sounds/footstep_grass_00{(i + 2) % 5}", 23.85 + 0.17 * i, -21, 1.5)
    place("opengameart/chop_food-1", 25.5, -10, 1.0, 0.18)  # the bite
    place("opengameart/eat-2", 25.68, -15, 1.0, 0.3)
    return total


def main(work: Path) -> None:
    """Write `V136.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V136", COMMIT, ["motion/V136", "band.py", "read_aloud.py"])
    card = home / "motion/V136"
    voice = speak(card)
    music, band = score(card)
    count = round(SECONDS * RATE)
    music = fit(music, count) * 0.8
    clock = np.arange(count) / RATE
    music *= np.interp(clock, (BITE[0] - 0.1, BITE[0], BITE[1], BITE[1] + 0.1), (1.0, 0.0, 0.0, 1.0))[:, None]
    deliver(work, "V136", voice, music + things(band, Foley(work)), SOFT)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
