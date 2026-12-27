# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A film maker's own score and voice, taken apart, for a mix that keeps their notes and replaces their effects.

The makers who score with `band.py` write one `score` function that renders the players, drops Sonic Pi hits on
them, ducks, and lays the spoken invitation in. `parts` runs that function as it stands with `band`'s `hit`,
`place`, and `mix` replaced, so that the players and the voice come back apart and no hit is heard.
"""

from __future__ import annotations

import importlib
import importlib.util
from collections.abc import Callable
from pathlib import Path

import numpy as np
from finalmix import RATE, fit, fetch_at, open_film

READER = "moody/sprint/work/12-scout/tools/read_aloud.py"


def parts(work: Path, seat: str, card: str, commit: str,
          rescore: Callable[[str, list], list[tuple[str, list]]] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """`(players, voice)` of the card's `score`, both 30 s of stereo on the maker's own scale.

    `rescore` is handed each instrument and its notes, and returns the `(instrument, notes)` to play instead.
    """
    folder = card.lower()
    home = open_film(work, seat, card, commit, [folder, "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", READER))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location(f"{folder}_film", home / folder / "make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    taken: dict[str, np.ndarray] = {}
    kept = band.hit, band.place, band.mix
    play = band.Band.play
    if rescore:
        def replay(self: object, instrument: str, notes: list, *args: object, **kwargs: object) -> None:
            for other, theirs in rescore(instrument, notes):
                play(self, other, theirs, *args, **kwargs)

        band.Band.play = replay
    band.hit = lambda *_, **__: np.zeros((1, 2))
    band.place = lambda _, sound, at, gain=0.0: taken.update(voice=(sound, at)) if len(sound) > 1 else None
    band.mix = lambda _, music, *__: taken.update(music=music)
    try:
        maker.score(work / "unused.wav", work, work / "moody/sprint/factory/tools", work / "read_aloud.py")
    finally:
        band.hit, band.place, band.mix = kept
        band.Band.play = play
    length = round(maker.SECONDS * RATE)
    spoken, at = taken["voice"]
    voice = fit(np.concatenate([np.zeros((round(at * RATE), 2)), spoken]), length)
    return fit(taken["music"], length), voice * 0.6 / np.abs(voice).max()
