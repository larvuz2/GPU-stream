# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the commands that play and bend sounds say and ask alike: settings, paths, units, and what came out."""

from __future__ import annotations

import argparse
import re
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from moody_sound import media
from moody_sound.cli import Wrong

LENGTH = re.compile(r"(-?\d+(?:\.\d+)?)\s*(ms|s)?")
OUT = (".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aiff")


def seconds(text: str) -> float:
    """A time as `0.08`, `80ms`, or `2s`, for argparse."""
    found = LENGTH.fullmatch(text.strip())
    if not found:
        raise argparse.ArgumentTypeError(f'"{text}" is not a time; write 80ms or 0.08')
    return float(found[1]) * (0.001 if found[2] == "ms" else 1.0)


def settings(given: Sequence[str]) -> dict[str, str]:
    """`NAME=VALUE` words as settings."""
    found = {}
    for one in given:
        name, _, value = one.partition("=")
        if not name.strip() or not value.strip():
            raise Wrong(f'--set takes NAME=VALUE, as "Decay=6", and not "{one}"')
        found[name.strip()] = value.strip()
    return found


def moving(parser: argparse.ArgumentParser, what: str) -> None:
    """Adds `--automate` and `--control`."""
    parser.add_argument("--automate", nargs="+", default=[], action="extend", metavar="NAME=PATH", help=f'move {what} over time: "NAME=0:200 3:4000" (second:value), or a mapping as JSON, or @FILE.json')
    parser.add_argument("--control", metavar="TRACK", help="the control track a mapping reads, as `moody-sound map` writes one of a sound or a film")


def output(path: str) -> Path:
    """The file a sound is written to, refused where it is of no kind that is known."""
    out = Path(path)
    if out.suffix.lower() not in OUT:
        raise Wrong(f"{path} has to end in one of {', '.join(OUT)}")
    return out


def wrote(path: Path, sound: np.ndarray) -> None:
    """Writes a sound, and says its length, its level, and what to mind about it."""
    from moody_sound.libraries import measure

    media.write_sound(path, sound)
    print(f"{path}: {measure.said(sound)}")
    top = measure.peak(sound)
    if top >= 0.05:
        print(f"  its peak is {top:.1f} dB over full scale: turn it down by that much before a file of whole numbers is made of it")
    elif top < -80:
        print("  it is silent")


def turned(shown: dict[str, str]) -> None:
    """Says what the plug-in shows for each parameter that was set."""
    if shown:
        print("  set: " + "; ".join(f"{name} = {value}" for name, value in shown.items()))
