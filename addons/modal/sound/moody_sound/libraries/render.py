# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Runs a plug-in on notes or on a sound, each job in a process of its own (`host`).

`play` and `effect` are for other commands to build on. A parameter is moved
by a `Move`, which `moves.move` makes from points or from a mapping and a
control track: that is how a picture or another sound drives a synth.

A parameter named `cc1` (any controller, 0 to 127) or `bend` (-1 to 1, as far
as the patch lets its wheel go) is sent as MIDI. That is how the SFZ
instruments are moved, since a sampler's own parameters are not its patch's.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound.cli import Wrong
from moody_sound.libraries import index, places
from moody_sound.libraries.host import LIVE
from moody_sound.libraries.moves import Move

RATE = 48000
LONGEST = 900.0
"""The seconds one render may take."""
MOST = 600.0
"""The seconds one render may last."""

WHEEL = re.compile(r"cc ?(\d{1,3})|bend|pressure", re.IGNORECASE)
STEP = 0.005
"""The seconds between two readings of a moving controller."""

Event = tuple[bytes, float]
"""A MIDI message and its second."""


@dataclass
class Made:
    """What a plug-in made."""

    sound: np.ndarray
    set: dict[str, str] = field(default_factory=dict)
    """Each parameter that was set, and what the plug-in shows for it."""
    state: bytes = b""
    """The plug-in's state as a `.vstpreset`, where it was asked for."""


def host(job: Mapping[str, Any], files: Mapping[str, bytes | np.ndarray] | None = None, seed: int = 0) -> tuple[dict[str, Any], dict[str, Path], tempfile.TemporaryDirectory[str]]:
    """Runs one job, and gives its result, the files it left, and the folder they are in, which goes when it is closed.

    Raises:
        Wrong: The job asks for what is not there, or the plug-in crashed.
    """
    folder = tempfile.TemporaryDirectory(prefix="moody-sound-")
    at = Path(folder.name)
    (at / "job.json").write_text(json.dumps(job), encoding="utf-8")
    for name, data in (files or {}).items():
        if isinstance(data, np.ndarray):
            np.save(at / name, data)
        else:
            (at / name).write_bytes(data)
    env = {**os.environ, "MOODY_SOUND_SEED": str(seed), "PYTHONPATH": str(Path(__file__).resolve().parents[2]), "HOME": str(at), "PYTHONDONTWRITEBYTECODE": "1"}
    if places.clock().is_file() and Path(str(job["plugin"])).stem not in LIVE:
        env["LD_PRELOAD"] = str(places.clock())
    with open(at / "log", "wb") as log:
        try:
            done = subprocess.run([sys.executable, "-P", "-m", "moody_sound.libraries.host", str(at)], stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env, timeout=LONGEST, check=False)
            failed = done.returncode
        except subprocess.TimeoutExpired:
            failed = -1
    if failed or not (at / "result.json").is_file():
        words = (at / "log").read_bytes().decode(errors="replace").strip().splitlines()
        why = f"took longer than {LONGEST:.0f} s" if failed == -1 else f"ended with {failed}"
        raise Wrong(f"{Path(str(job['plugin'])).stem} {why}: {' '.join(words[-2:])[-300:]}")
    result = json.loads((at / "result.json").read_text(encoding="utf-8"))
    if "wrong" in result:
        raise Wrong(result["wrong"])
    return result, {file.name: file for file in at.iterdir()}, folder


def _asked(lanes: Sequence[Move]) -> list[dict[str, Any]]:
    """Paths as a job has them."""
    return [{"parameter": made.parameter, "times": list(made.times), "values": list(made.values), "raw": made.raw} for made in lanes]


def wheel(name: str, value: float) -> bytes:
    """The MIDI message that puts a controller, the pitch wheel, or the pressure on the keys at a value."""
    number = name.lower().removeprefix("cc").strip()
    if number == "bend":
        turned = round(8192 + 8191 * float(np.clip(value, -1, 1)))
        return bytes([0xE0, turned & 127, turned >> 7])
    if number == "pressure":
        return bytes([0xD0, round(float(np.clip(value, 0, 127)))])
    if int(number) > 127:
        raise Wrong(f"there is no controller {name}; they go from cc0 to cc127")
    return bytes([0xB0, int(number), round(float(np.clip(value, 0, 127)))])


def wheels(settings: Mapping[str, str | float], lanes: Sequence[Move], seconds: float) -> list[Event]:
    """What is set and moved by MIDI, a moving controller as one message for each of its steps."""
    try:
        found = [(wheel(name, float(value)), 0.0) for name, value in settings.items()]
    except ValueError as problem:
        raise Wrong(f"a controller takes a number, 0 to 127: {problem}") from problem
    times = np.arange(0, seconds, STEP)
    for lane in lanes:
        last = b""
        for second, value in zip(times, lane.at(times), strict=True):
            message = wheel(lane.parameter, value * 127 if lane.raw and lane.parameter.lower() != "bend" else value)
            if message != last:
                found.append((message, float(second)))
                last = message
    return found


def play(
    instrument: str | index.Entry,
    events: Sequence[Event],
    seconds: float,
    settings: Mapping[str, str | float] | None = None,
    lanes: Sequence[Move] = (),
    seed: int = 0,
    keep: bool = False,
) -> Made:
    """An instrument, by the name the index gives it or a patch's file, playing MIDI.

    Args:
        instrument: The name `moody-sound instruments` lists, a plug-in's own
            name, the path of a patch, or an entry of the index.
        events: The MIDI messages, each with its second.
        seconds: How long the sound is, the tail of its last note with it.
        settings: Parameters to set first, in the plug-in's units or as "@0.4",
            or a controller, as `{"cc1": 90}`.
        lanes: Parameters to move while it plays.
        seed: Chooses the synth's free phases, drift, and noise.
        keep: Whether to bring back the plug-in's state.

    Raises:
        Wrong: There is no such instrument or parameter, or nothing sounds.
    """
    entry = instrument if isinstance(instrument, index.Entry) else index.instrument(instrument)
    if not 0 < seconds <= MOST:
        raise Wrong(f"{seconds:g} s cannot be rendered; it goes up to {MOST:g}")
    given = dict(settings or {})
    if entry.press and not any(name.lower() == "pressure" for name in (*given, *(lane.parameter for lane in lanes))):
        given["pressure"] = entry.press
    turned = wheels({name: value for name, value in given.items() if WHEEL.fullmatch(name)}, [lane for lane in lanes if WHEEL.fullmatch(lane.parameter)], seconds)
    midi = sorted([*turned, *events], key=lambda event: event[1])
    rest = {name: value for name, value in given.items() if not WHEEL.fullmatch(name)}
    return _run(entry, {"midi": [[list(event), at] for event, at in midi], "seconds": seconds}, {}, rest, [lane for lane in lanes if not WHEEL.fullmatch(lane.parameter)], seed, keep)


def effect(name: str | index.Entry, sound: np.ndarray, settings: Mapping[str, str | float] | None = None, lanes: Sequence[Move] = (), tail: float = 0.0, seed: int = 0, keep: bool = False) -> Made:
    """A sound at 48 kHz through an effect, with `tail` more seconds for what rings on after it."""
    entry = name if isinstance(name, index.Entry) else index.plugin(name, "effect")
    padded = np.pad(np.atleast_2d(np.asarray(sound, dtype=np.float32)), ((0, 0), (0, round(tail * RATE))))
    if padded.shape[0] == 1:
        padded = np.repeat(padded, 2, axis=0)
    return _run(entry, {}, {"input.npy": padded}, settings, lanes, seed, keep)


def _run(entry: index.Entry, job: dict[str, Any], files: dict[str, bytes | np.ndarray], settings: Mapping[str, str | float] | None, lanes: Sequence[Move], seed: int, keep: bool) -> Made:
    job = {**entry.job(), **job, "rate": RATE, "set": {**entry.set, **(settings or {})}, "lanes": _asked(lanes), "keep": keep}
    if state := entry.state():
        files["preset.bin"] = state
    result, left, folder = host(job, files, seed)
    with folder:
        return Made(np.load(left["output.npy"]), result["set"], left["state.bin"].read_bytes() if keep else b"")


def parameters(name: str | index.Entry, word: str = "", ids: bool = False) -> dict[str, Any]:
    """A plug-in's or a patch's parameters that have a word in their name, each with its range and where it is now, and with `ids` the number SoundCraft knows it by."""
    entry = name if isinstance(name, index.Entry) else index.plugin(name)
    state = entry.state()
    result, _, folder = host({**entry.job(), "rate": RATE, "set": entry.set, "list": word, "ids": ids}, {"preset.bin": state} if state else {})
    folder.cleanup()
    return result
