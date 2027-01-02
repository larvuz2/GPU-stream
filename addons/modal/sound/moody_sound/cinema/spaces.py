# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The rooms the layers stand in (`spaces.toml`), each of them one reverb all layers of a sound share.

A layer says how much of it a room gets, and the room gives back only what it
adds. In each the first walls come before the tail, and what is under about
120 Hz is kept out, since a low note that rings on in a hall is mud and not
weight. A return is trimmed so that a steady noise comes back as loud as it
was sent, so a send's level says how far behind the sound its room is.

The halls are Dragonfly's, turned to keep moving: with little modulation a few
of their echoes line up and ring at one pitch. `plate` is the score player's,
which is a noise that dies away and has no pitch at all.
"""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.cinema import effects, signal, words
from moody_sound.libraries import render

from scorekit import spaces as own  # noqa: E402
from scorekit.notation import Space  # noqa: E402


@lru_cache(maxsize=1)
def spaces() -> dict[str, dict[str, Any]]:
    """Every room by its name."""
    return tomllib.loads((Path(__file__).resolve().parent / "spaces.toml").read_text(encoding="utf-8"))


def respond(name: str, sent: np.ndarray, decay: float, bench: effects.Bench) -> np.ndarray:
    """What a room adds to a sound.

    Args:
        name: The room.
        sent: What it is sent.
        decay: Octaves its tail is longer by.
        bench: The clock and the lot the effects on its way draw from.
    """
    made = spaces()[name]
    length = sent.shape[1]
    for text in made["pre"]:
        called = words.call(text)
        sent = signal.fitted({**effects.EFFECTS, **effects.MAKES}[called.name](sent, called, bench), length)
    long = float(np.clip(made["set"]["Decay"] * 2**decay, 0.2, 10.0))
    if made["plugin"] == "plate":
        given = made["set"]
        out = own.respond(Space(name, "plate", given["Predelay"], given["Low Cut"], given["High Cut"], 0.0, long), sent, length)
    else:
        out = render.effect(made["plugin"], sent, {"Dry Level": 0, **made["set"], "Decay": long}, seed=bench.seed()).sound
    for text in made["post"]:
        called = words.call(text)
        out = effects.EFFECTS[called.name](out, called, bench)
    return out * np.float32(signal.gain(made["trim"]))
