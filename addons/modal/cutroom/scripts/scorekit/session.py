# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A score as a SoundCraft session: the requests that build it, one JSON object a line.

`selkies-modal-soundcraft` takes the lines on its standard input. What they
build is a session a person can go on mixing: a stereo track for each stem,
each space as an aux track of its own with a bus the parts send to, the
tempo, the meters, and the cues on the ruler.

A stem already has its part's level, volume, and pan in it, so the faders
stand at 0 dB and a stereo track's two pans at the sides; the sends are the
score's own. The spaces are SoundCraft's reverb and delay with the score's
settings, live, so they are close to the returns in `stems/` and not the same
sound: each aux fader makes up for how much quieter SoundCraft's reverb
answers (`ANSWER_DB`, measured with noise and with a piano). The score's own `volume`,
which is over the returns as well, is automation on the aux faders.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

from .mixing import corners
from .notation import SILENT_DB, Score, Space

MASTER = "Master 1"
"""What SoundCraft names a session's master track, whatever name it is given."""
ANSWER_DB = {"hall": 6.5, "room": 4.5, "plate": 5.0}
"""How far a reverb's fader stands over 0 dB, at a decay of one second, to give back as much as the space it stands for:
SoundCraft's answers quieter the shorter it is, by 7 dB for a tenth of the decay."""


def commands(score: Score, stems: dict[str, Path], session: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """Each command of SoundCraft's that builds the session, with its parameters, in order."""
    yield "session.save", {}
    yield "session.new", {"name": score.title, "sample_rate": 48000, "bit_depth": 24}
    yield "session.save_as", {"path": str(session)}
    line = score.timeline
    for meter in line.meters:
        yield "event.meter", {"numerator": meter.beats, "denominator": meter.unit, "at": _at(line.seconds(meter.quarters))}
    for quarters, bpm in line.steps():
        yield "event.tempo", {"bpm": round(bpm, 3), "at": _at(line.seconds(quarters))}
    tracks = [track.name for track in score.tracks]
    rows = [{"kind": "audio", "format": "stereo", "name": name} for name in tracks]
    rows += [{"kind": "aux", "format": "stereo", "name": space.name} for space in score.spaces]
    yield "track.new", {"rows": [*rows, {"kind": "master", "format": "stereo"}]}
    for name in tracks:
        yield "file.import_audio", {"path": str(stems[name]), "track": name, "new_tracks": False, "at": 0}
    everything = [*tracks, *(space.name for space in score.spaces)]
    yield "mix.volume", {"tracks": everything, "db": 0}
    for side, pan in enumerate((-1, 1)):
        yield "mix.pan", {"tracks": everything, "index": side, "pan": pan}
    for space in score.spaces:
        yield from _space(score, space)
    for track in score.tracks:
        for space, level in track.sends.items():
            yield "mix.send", {"track": track.name, "bus": f"{space} send", "level_db": level}
    # Its ceiling is a sample's peak, and the peak between two samples lies up to half a decibel over it
    yield "mix.insert", {"track": MASTER, "plugin": "maximizer", "params": {"threshold": 0, "ceiling": score.peak - 0.5}}
    for seconds, name in score.cues:
        yield "markers.add", {"name": name, "at": _at(seconds)}
    yield "view.zoom_fit", {}
    yield "session.save", {}


def _space(score: Score, space: Space) -> Iterator[tuple[str, dict[str, Any]]]:
    """A space's bus, its aux track's input and effects, and its fader."""
    bus = f"{space.name} send"
    yield "mix.new_bus", {"name": bus}
    yield "track.input", {"tracks": [space.name], "input": bus}
    if space.type == "delay":
        if space.predelay >= 1:
            yield "mix.insert", {"track": space.name, "plugin": "mod_delay", "params": _delay(space.predelay, 0, 20000)}
        yield "mix.insert", {"track": space.name, "plugin": "mod_delay", "params": _delay(space.time * 1000, space.feedback * 100, space.high_cut)}
    else:
        yield "mix.insert", {
            "track": space.name,
            "plugin": "plate_reverb" if space.type == "plate" else "room_reverb",
            "params": {
                "mix": 100,
                "pre_delay": space.predelay,
                "decay": space.decay,
                "size": {"hall": 90, "room": 35, "plate": 60}[space.type],
                "damping": float(np.clip(space.high_cut, 1000, 20000)),
                "low_cut": space.low_cut,
                "width": 100,
            },
        }
    cuts = {"hpf_on": 1, "hpf_freq": max(10, space.low_cut), "hpf_slope": 1, "lpf_on": 1, "lpf_freq": max(1000, space.high_cut), "lpf_slope": 1}
    yield "mix.insert", {"track": space.name, "plugin": "eq_7band", "params": cuts}
    level = space.level + (0.0 if space.type == "delay" else ANSWER_DB[space.type] - 7 * float(np.log10(space.decay)))
    level = round(min(level, 12.0), 2)
    yield "mix.volume", {"tracks": [space.name], "db": level}
    for seconds, db in zip(*corners(score.volume)) if score.volume else ():
        value = -144 if db <= SILENT_DB else level + db
        yield "automation.set_point", {"track": space.name, "param": "volume", "at": _at(seconds), "value": value}


def _delay(milliseconds: float, feedback: float, high_cut: float) -> dict[str, float]:
    """An unmodulated delay with nothing of the dry sound."""
    return {"time": milliseconds, "feedback": feedback, "mix": 100, "mod_depth": 0, "lpf": high_cut}


def _at(seconds: float) -> int:
    """A time as SoundCraft's position in samples."""
    return round(seconds * 48000)


def lines(score: Score, stems: dict[str, Path], session: Path) -> str:
    """The commands as the requests of SoundCraft's control channel, one a line."""
    requests = ({"method": "engine.execute", "params": {"command": name, "params": given}} for name, given in commands(score, stems, session))
    return "".join(json.dumps(request, ensure_ascii=False) + "\n" for request in requests)
