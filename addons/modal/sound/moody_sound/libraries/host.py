# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The process a plug-in runs in: one job, one plug-in, and then gone.

    python -m moody_sound.libraries.host JOB_FOLDER

`render` writes the job (`job.json`, and `input.npy` for an effect) and reads
what comes back (`result.json`, `output.npy`). A plug-in has a process of its
own because it is a stranger's native code that may crash, print what it
likes, or keep a thread; and because a second render in the same process would
go on from the first one's random numbers. With `steady.c` preloaded the same
job gives the same samples, but for three plug-ins that draw on more than the
time of day: OB-Xf, Cardinal, and CHOW Tape Model, whose wow and flutter are
about 30 dB under the sound from take to take.

**Parameters** are set in the words the plug-in shows them in ("440 Hz",
"Saw"), or from 0 to 1 as `@0.4`. What a plug-in makes of a text is not to be
relied on, so a `Scale` reads what it shows along its range and finds the
place by that.

**Loading.** Pedalboard reads a thousand places of every parameter as it opens
a plug-in, 40 seconds for one of 2,000; the host leaves that out and reads
only what a job names. Some synths load a patch behind the call that hands it
over, so `Hosted.load` waits until it is there: Surge XT's state changes as it
has, and sfizz answers a note. Surge XT shows a patch's parameters only once it
is handed the patch again, so a job that names or lists any has it do so.
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

BLOCK = 256
"""The samples between two moves of an automated parameter: 5.3 ms at 48 kHz."""
LONG_BLOCK = 8192
ANSWER = 3.0
"""The seconds an SFZ instrument is given to answer on a key, which it may not have."""
PLACES = 129
"""How many places along a parameter's range its scale is read at."""
SETTLE = 0.6
"""The seconds of silence in which a synth glides to what was set."""
READY = 0.05
"""The seconds sfizz has to start over, twice."""
WAIT = 20.0
"""The seconds a patch is waited for."""
LIVE = {"CardinalSynth"}
"""The plug-ins that go by the time of day as they run, and take a patch only once they have played."""
ECHOED = {"Dexed"}
"""The plug-ins that keep a program that is set, and play it only once they are handed their own state."""
HIDDEN = re.compile(r"MIDI (CC|Ch)|Controller \d+$|Aftertouch \d|Pitch ?bend \d|param_\d+$|-( \d+)?$|Buffer Size$|Sample Rate$", re.IGNORECASE)
"""The parameters a VST3 wrapper adds for MIDI and for itself, and the unused ones, which a listing leaves out."""
NUMBER = re.compile(r"\s*([-+]?\d*\.?\d+(?:e[-+]?\d+)?)\s*([a-zA-Z%\u00b5]*)")
UNITS = {"khz": ("hz", 1e3), "hz": ("hz", 1.0), "ms": ("s", 1e-3), "s": ("s", 1.0), "sec": ("s", 1.0), "us": ("s", 1e-6), "\u00b5s": ("s", 1e-6)}
"""The units that stand for another: what they are of, and how much."""


def number(text: str) -> tuple[float, str] | None:
    """The number a text begins with and its unit, kilohertz as hertz and milliseconds as seconds."""
    if re.match(r"\s*-\s*(inf|\u221e)", text, re.IGNORECASE):
        return -200.0, "db"
    found = NUMBER.match(text)
    if not found:
        return None
    unit = found[2].lower()
    unit, factor = UNITS.get(unit, (unit, 1.0))
    return float(found[1]) * factor, unit


class Scale:
    """What one parameter shows along its range, from 0 to 1."""

    def __init__(self, parameter: Any) -> None:
        self.parameter = parameter
        steps = int(parameter.num_steps)
        self.stepped = bool(parameter.is_discrete or parameter.is_boolean) and 2 <= steps <= 512
        self.places = np.linspace(0, 1, steps if self.stepped else PLACES)
        self.plain = False
        self.texts = [self.text(place) for place in self.places]
        self.plain = len(set(self.texts)) == 1
        """Whether the plug-in shows the same wherever it stands, as Surge XT does for a macro; its places are then its values."""
        if self.plain:
            self.texts = [self.text(place) for place in self.places]
        read = [number(text) for text in self.texts]
        self.numbers: np.ndarray | None = None
        self.unit = ""
        if all(read):
            values = np.array([value for value, _ in read if value is not None])
            if (np.diff(values) >= 0).all() or (np.diff(values) <= 0).all():
                self.numbers = values
                self.unit = next((unit for _, unit in read if unit), "")

    def text(self, place: float) -> str:
        """What the plug-in shows at a place, with its unit and without zeros that say nothing."""
        if self.plain:
            return f"{float(place):.3f}".rstrip("0").rstrip(".")
        said = re.sub(r"\d+\.\d+", lambda found: found[0].rstrip("0").rstrip("."), str(self.parameter.get_text_for_raw_value(float(place)))).strip()
        label = str(self.parameter.label or "").strip()
        return f"{said} {label}" if label and not said.lower().endswith(label.lower()) else said

    def place(self, value: str | float) -> float:
        """Where on the range a value is.

        Raises:
            ValueError: The plug-in has nothing of that name or number there.
        """
        text = str(value).strip()
        if text.startswith("@"):
            return float(np.clip(float(text[1:]), 0, 1))
        for place, shown in zip(self.places, self.texts, strict=True):
            if shown.lower() == text.lower() or shown.split(" ")[0].lower() == text.lower() and number(text) is None:
                return float(place)
        given = number(text)
        if given is None or self.numbers is None:
            shown = list(dict.fromkeys(self.texts))
            what = ", ".join(shown[:24]) + (", ..." if len(shown) > 24 else "") if self.numbers is None else self.span()
            raise ValueError(f'"{text}" is not a value of {self.parameter.name}; it takes {what}, or a place on its range as @0.5')
        amount, unit = given
        if not unit and self.unit == "s" and any("ms" in shown for shown in self.texts):
            amount /= 1000
        return float(self.at(np.array([amount]))[0])

    def at(self, values: np.ndarray) -> np.ndarray:
        """Where on the range each number is, held at its ends."""
        if self.numbers is None:
            return np.clip(values, 0, 1)
        rising = self.numbers[-1] >= self.numbers[0]
        numbers, places = (self.numbers, self.places) if rising else (self.numbers[::-1], self.places[::-1])
        kept = np.concatenate([[True], np.diff(numbers) > 0])
        found = np.interp(values, numbers[kept], places[kept])
        return self.places[np.abs(self.places[None] - found[:, None]).argmin(axis=1)] if self.stepped else found

    def span(self) -> str:
        """The range in the plug-in's own words."""
        return f"{self.texts[0]} to {self.texts[-1]}"


def pedalboard_plugin(path: str, name: str | None) -> Any:
    """Opens a VST3 plug-in, without Pedalboard's reading of every parameter.

    Pedalboard can also play an instrument until it sounds, by the time of day.
    Only the ones in `LIVE` are given that, since the others need none and run
    with the time of day standing still.
    """
    import pedalboard._pedalboard as inside
    from pedalboard_native import VST3Plugin

    mixin = inside._PythonExternalPluginMixin
    mixin._PythonExternalPluginMixin__set_initial_parameter_values__ = lambda self, values: None
    mixin.__set_initial_parameter_values__ = lambda self, values: None
    return VST3Plugin(path, {}, name, 2.0 if Path(path).stem in LIVE else 0.0)


class Hosted:
    """A plug-in that is open."""

    def __init__(self, path: str, name: str | None, rate: int) -> None:
        self.plugin, self.rate = pedalboard_plugin(path, name), rate
        self.stem, self.scales = Path(path).stem, dict[str, Scale]()

    def parameters(self) -> dict[str, Any]:
        """Each parameter by its name; one whose name is taken has its number behind it."""
        found: dict[str, Any] = {}
        for parameter in self.plugin._parameters:
            name, count = str(parameter.name).strip(), 2
            while name in found:
                name, count = f"{str(parameter.name).strip()} {count}", count + 1
            found[name] = parameter
        return found

    def scale(self, name: str) -> Scale:
        """The scale of the parameter a name means: its own, or the only one that holds it.

        Raises:
            ValueError: None does, or several.
        """
        if name in self.scales:
            return self.scales[name]
        known = self.parameters()
        same = [key for key in known if key.lower() == name.lower()] or [key for key in known if name.lower() in key.lower() and not HIDDEN.search(key)]
        if len(same) != 1:
            near = ", ".join(same[:12]) or "none near it"
            raise ValueError(f'{"several parameters have" if same else "no parameter has"} "{name}" in the name: {near}; `moody-sound plugin NAME --params WORD` lists them')
        self.scales[name] = Scale(known[same[0]])
        return self.scales[name]

    def load(self, state: bytes, probe: int | None, shown: bool = False) -> None:
        """Gives the plug-in a preset, and waits until it plays it.

        `probe` is a key an SFZ instrument answers on; `shown` is whether its
        parameters are to be read or set, and not only heard.
        """
        before = self.plugin.preset_data
        object.__setattr__(self.plugin, "preset_data", state)
        self.scales.clear()
        end = time.monotonic() + WAIT
        if b"sub3" in state[48:80]:
            while self.plugin.preset_data == before and time.monotonic() < end:
                self.plugin([], duration=0.02, sample_rate=self.rate, reset=False)
                time.sleep(0.005)
            if shown:
                object.__setattr__(self.plugin, "preset_data", state)
                self.plugin([], duration=SETTLE, sample_rate=self.rate, reset=False)
        elif probe is not None:
            end = time.monotonic() + ANSWER
            hit = [(bytes([0x90, probe, 110]), 0.0), (bytes([0x80, probe, 0]), 0.3)]
            while time.monotonic() < end:
                if np.abs(self.plugin(hit, duration=0.4, sample_rate=self.rate)).max() > 1e-4:
                    break
                time.sleep(0.02)

    def settle(self) -> None:
        """Lets a plug-in take in what was set: some hand it to the part that sounds, and that keeps the state, only as they run."""
        if not self.plugin.is_instrument:
            self.plugin(np.zeros((2, LONG_BLOCK), np.float32), self.rate, buffer_size=LONG_BLOCK, reset=False)
            return
        if self.stem in ECHOED:
            object.__setattr__(self.plugin, "preset_data", self.plugin.preset_data)
        self.plugin([], duration=SETTLE, sample_rate=self.rate, reset=False)

    def _ready(self) -> bool:
        """Starts sfizz over ahead of a render, and gives whether the render is to start the plug-in over itself.

        sfizz hands itself its controllers again after it is started over, from
        a thread of its own, and one that is sent at once can come before them.
        """
        if self.stem != "sfizz":
            return True
        for first in (True, False):
            self.plugin([], duration=READY, sample_rate=self.rate, reset=first)
            time.sleep(READY)
        return False

    def moved(self, lanes: list[dict[str, Any]], samples: int) -> list[tuple[Any, np.ndarray]]:
        """Each automated parameter with its place at the start of every block."""
        starts = np.arange(0, samples, BLOCK) / self.rate
        found = []
        for lane in lanes:
            scale = self.scale(lane["parameter"])
            values = np.interp(starts, lane["times"], lane["values"])
            found.append((scale.parameter, np.clip(values, 0, 1) if lane["raw"] else scale.at(values)))
        return found

    def _over(self) -> None:
        """Starts the plug-in over, ahead of looking up what moves in it.

        Pedalboard starts one whose sound outlasts a reset over by opening it
        anew, and the parameters of the one before are gone with it.
        """
        self.plugin.reset()
        self.scales.clear()

    def play(self, midi: list[tuple[bytes, float]], samples: int, lanes: list[dict[str, Any]]) -> np.ndarray:
        """What the instrument plays, with its parameters moving."""
        fresh = self._ready()
        if not lanes:
            return self.plugin(midi, duration=samples / self.rate, sample_rate=self.rate, num_channels=2, buffer_size=LONG_BLOCK, reset=fresh)[:, :samples]
        if fresh:
            self._over()
        moved, out, sent, settled = self.moved(lanes, samples), [], 0, {}
        midi = sorted(midi, key=lambda event: event[1])
        for index, start in enumerate(range(0, samples, BLOCK)):
            _move(moved, index, settled)
            end, due = (start + BLOCK) / self.rate, []
            while sent < len(midi) and midi[sent][1] < end:
                due.append((midi[sent][0], max(0.0, midi[sent][1] - start / self.rate)))
                sent += 1
            out.append(self.plugin(due, duration=BLOCK / self.rate, sample_rate=self.rate, num_channels=2, buffer_size=BLOCK, reset=False))
        return np.concatenate(out, axis=1)[:, :samples]

    def process(self, sound: np.ndarray, lanes: list[dict[str, Any]]) -> np.ndarray:
        """What the effect makes of a sound, as long as it is and in step with it."""
        samples = sound.shape[1]
        padded = np.pad(sound, ((0, 0), (0, self.rate)))
        if not lanes:
            return self.plugin(padded, self.rate, buffer_size=LONG_BLOCK, reset=True)[:, :samples]
        self._over()
        moved, out, settled = self.moved(lanes, padded.shape[1]), [], {}
        for index, start in enumerate(range(0, padded.shape[1], BLOCK)):
            _move(moved, index, settled)
            out.append(self.plugin(padded[:, start : start + BLOCK], self.rate, buffer_size=BLOCK, reset=False))
        made = np.concatenate(out, axis=1)[:, :samples]
        return np.pad(made, ((0, 0), (0, samples - made.shape[1])))


def _move(moved: list[tuple[Any, np.ndarray]], index: int, settled: dict[int, float]) -> None:
    """Sets the parameters that are elsewhere in this block than in the last."""
    for lane, (parameter, places) in enumerate(moved):
        place = float(places[min(index, len(places) - 1)])
        if not math.isclose(settled.get(lane, -1.0), place, abs_tol=1e-6):
            parameter.raw_value = settled[lane] = place


def run(folder: Path) -> dict[str, Any]:
    """Does the job in a folder, and gives its result.

    `job.json` has `plugin`, `name`, `rate`, and then what is wanted:
    `survey`, a list of patches to measure; `list`, the parameters; else a
    sound, from `midi` and `seconds` or from `input.npy`. `set` and `lanes`
    move parameters, and `keep` writes the state they leave as `state.bin`.
    """
    job = json.loads((folder / "job.json").read_text(encoding="utf-8"))
    hosted = Hosted(job["plugin"], job.get("name"), job["rate"])
    if "survey" in job:
        from moody_sound.libraries import survey

        return {"rows": survey.measured(hosted, job["survey"])}
    if (folder / "preset.bin").is_file():
        first = next((event[1] for event, _ in job.get("midi", ()) if event[0] & 0xF0 == 0x90), job.get("probe"))
        hosted.load((folder / "preset.bin").read_bytes(), first if job.get("sfz") else None, shown=bool(job.get("set") or job.get("lanes") or "list" in job))
    result: dict[str, Any] = {"set": {}}
    for name, value in job.get("set", {}).items():
        scale = hosted.scale(name)
        scale.parameter.raw_value = scale.place(value)
        result["set"][str(scale.parameter.name)] = scale.text(scale.parameter.raw_value)
    if job.get("set"):
        hosted.settle()
    if job.get("list") is not None:
        word = job["list"].lower()
        rows, numbers = [], {}
        if job.get("ids"):
            from moody_sound.libraries import ids

            numbers = ids.read(job["plugin"], job.get("name"))
        for name, parameter in hosted.parameters().items():
            if HIDDEN.search(name) or word not in name.lower():
                continue
            scale = Scale(parameter)
            choices = list(dict.fromkeys(scale.texts)) if scale.numbers is None else []
            extra = {"id": numbers.get(parameter.index)} if job.get("ids") else {}
            rows.append({**extra, "name": name, "low": scale.texts[0], "high": scale.texts[-1], "now": scale.text(parameter.raw_value), "choices": choices[:40]})
        return {**result, "parameters": rows, "instrument": bool(hosted.plugin.is_instrument)}
    if job.get("keep"):
        (folder / "state.bin").write_bytes(hosted.plugin.preset_data)
    lanes = job.get("lanes", [])
    if (folder / "input.npy").is_file():
        out = hosted.process(np.load(folder / "input.npy"), lanes)
    else:
        out = hosted.play([(bytes(event), at) for event, at in job["midi"]], round(job["seconds"] * job["rate"]), lanes)
    np.save(folder / "output.npy", np.asarray(out, dtype=np.float32))
    return result


def main() -> int:
    """Runs the job named on the command line; what is the caller's mistake is said in the result."""
    folder = Path(sys.argv[1])
    try:
        result = run(folder)
    except ValueError as problem:
        result = {"wrong": str(problem)}
    (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
