# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `cutroom score` leaves in its folder, read as what a control track needs, so that nothing is estimated that is known.

The folder holds `mix.wav`, `stems/`, the score as it was played
(`score.json`, or `score-played.json`), and the same as a MIDI file. The cues
come from the first in seconds, and the tempo from it where it is one number.
A tempo that changes is read from the MIDI file by the Cut Room's own reader
(`scorekit.midi`), and the beats are then written one by one.

`scripts` puts the Cut Room's scripts within reach of an import: they are in
`cutroom/scripts` beside this folder in the repository, and at
`/opt/cutroom/scripts` in the image. `CUTROOM_SCRIPTS` names another folder.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from moody_sound.control import Tempo

CUTROOM = Path("/opt/cutroom/scripts")


def scripts() -> Path | None:
    """The Cut Room's scripts, made importable, or nothing where they are not on this machine."""
    beside = Path(__file__).resolve().parents[2] / "cutroom" / "scripts"
    given = os.environ.get("CUTROOM_SCRIPTS")
    for folder in ([Path(given)] if given else [beside, CUTROOM]):
        if (folder / "scorekit").is_dir():
            if str(folder) not in sys.path:
                sys.path.append(str(folder))
            return folder
    return None


@dataclass
class Played:
    """A score as it was played."""

    title: str
    mix: Path
    stems: dict[str, Path]
    cues: list[tuple[float, str]]
    tempo: Tempo | None = None
    beats: list[float] = field(default_factory=list)
    """Every beat, where the tempo changes; else they are on the tempo's own grid."""


def _meter(text: str) -> tuple[int, int]:
    """`6/8` as its two numbers."""
    beats, _, unit = text.partition("/")
    return int(beats), int(unit or 4)


def _changing(folder: Path, seconds: float) -> tuple[Tempo, list[float]] | None:
    """The mean tempo and every beat, from the MIDI file beside the score; nothing where either it or its reader is missing."""
    files = sorted(folder.glob("*.mid"))
    if not files or scripts() is None:
        return None
    from scorekit import midi

    line = midi.read(files[0]).timeline
    beats, quarters = [], 0.0
    while (at := line.seconds(quarters)) <= seconds:
        beats.append(at)
        quarters += line.meter(line.place(quarters)[0]).beat
    if len(beats) < 2:
        return None
    return Tempo(60 * (len(beats) - 1) / (beats[-1] - beats[0]), beats[0], line.meters[0].beats, 1.0), beats


def found(folder: Path) -> Played | None:
    """The score a folder holds, or nothing where it is no such folder."""
    mix = folder / "mix.wav"
    for name in ("score-played.json", "score.json"):
        path = folder / name
        if not path.is_file() or not mix.is_file():
            continue
        data: Any = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("played"), dict):
            continue
        return _read(folder, mix, data)
    return None


def _read(folder: Path, mix: Path, data: dict[str, Any]) -> Played:
    played = data["played"]
    names = [str(name) for name in played.get("stems", []) if "/" not in str(name) and not str(name).endswith("-return.wav")]
    stems = {Path(name).stem: folder / "stems" / name for name in names if (folder / "stems" / name).is_file()}
    made = Played(str(data.get("title") or folder.name), mix, stems, [(float(at), str(name)) for at, name in played.get("cues", [])])
    tempo, meter = data.get("tempo", 90), data.get("meter", "4/4")
    steady = isinstance(tempo, (int, float)) and isinstance(meter, str) and "midi" not in data
    if steady:
        beats, unit = _meter(meter)
        made.tempo = Tempo(float(tempo) * unit / 4, 0.0, beats, 1.0)
    elif changing := _changing(folder, float(played.get("seconds", 0))):
        made.tempo, made.beats = changing
    return made
