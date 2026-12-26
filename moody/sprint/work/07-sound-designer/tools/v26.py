# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V26's final sound: every object is heard where it lands, over music that follows the room being built.

    /opt/moody-tools/bin/python v26.py ROOM.py DRAFT.mp4 OUT.mp4

`ROOM.py` is the film maker's Blender script, read from their branch. Its `build` is run without rendering, so
each object's arrival and manner come from the film itself: a drop is heard when it touches down, a pop as it
reaches full size, a plank as it slides home, a plan line as it is drawn, each on the first of the film's 15
pictures a second that shows it. The music is eighteen seconds in C: bare chords over the plan, a beat from the
floor on, then it quiets for evening, with crickets and the lamp's switch, and resolves on the end card.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from synth import RATE, hz

LENGTH = 18.0

# Seconds from an object's arrival to the moment it is seen to land, by the manner of `room.pose`.
LANDING = {"drop": 0.40, "slide": 0.35, "grow": 0.45, "pop": 0.18, "draw": 0.0}
SCALE = ("C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5")


def arrivals(script: Path) -> list[tuple[float, str]]:
    """When each object of the room is seen to land, and how it came."""
    spec = importlib.util.spec_from_file_location("room", script)
    room = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(room)
    room.bpy.ops.wm.read_factory_settings(use_empty=True)
    room.build()
    return sorted((math.ceil((at + LANDING[how]) * 15) / 15, how) for _, at, how, _, _ in room.items if at >= 0)


def knock(pitch: float, decay: float = 0.07) -> np.ndarray:
    """A small wooden block: two inharmonic partials under a touch of stick noise."""
    t = synth.seconds(decay * 5)
    wave = np.sin(2 * np.pi * pitch * t) * np.exp(-t / decay) + 0.45 * np.sin(2 * np.pi * pitch * 2.76 * t) * np.exp(-t / (decay / 3))
    wave += 0.35 * np.random.default_rng(11).standard_normal(len(t)) * np.exp(-t / 0.002)
    return synth.stereo(wave * 0.4)


def blip(pitch: float) -> np.ndarray:
    """A soft bubble for something popping into place: a sine that slides up an octave."""
    t = synth.seconds(0.14)
    return synth.stereo(synth.sine(pitch * (1 + np.minimum(1.0, t / 0.045)), t) * synth.envelope(0.14, 0.003, 0.03, 0.035) * 0.45)


def scratch(seed: int) -> np.ndarray:
    """A pencil stroke as long as a plan line takes to draw."""
    t = synth.seconds(0.14)
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.sin(np.pi * t / 0.14)
    return synth.filtered(synth.stereo(noise, 0.5 * (-1) ** seed), synth.HighpassFilter(2500), synth.LowpassFilter(7000)) * 0.3


def landings(events: list[tuple[float, str]]) -> np.ndarray:
    """One sound for each landing, thinned where several share a picture."""
    bus = np.zeros((round(LENGTH * RATE), 2))
    last: dict[str, float] = {}
    count = 0
    for at, how in events:
        if at - last.get(how, -1.0) < 0.03:
            continue
        last[how] = at
        count += 1
        note = hz(SCALE[count * 3 % len(SCALE)])
        if how == "draw":
            synth.place(bus, scratch(count), at, 0.6)
        elif how == "slide":
            synth.place(bus, knock(150 + count % 5 * 22, 0.05), at, 0.75)
        elif how == "grow":
            synth.place(bus, synth.boom(70, 0.9, count), at, 0.5)
        elif how == "pop":
            synth.place(bus, blip(note), at, 0.45)
        else:
            synth.place(bus, knock(note), at, 0.7)
    return bus


def bed() -> np.ndarray:
    """The music under the whole film."""
    music = np.zeros((round(LENGTH * RATE), 2))
    sections = [(0.0, 2.2, "C2", ("G3", "C4", "E4")), (2.2, 3.6, "A1", ("A3", "C4", "E4")), (3.6, 6.0, "F1", ("A3", "C4", "F4")),
                (6.0, 9.0, "C2", ("G3", "C4", "E4")), (9.0, 12.4, "G1", ("G3", "B3", "D4")), (12.4, 14.6, "F1", ("A3", "C4", "E4"))]
    for start, end, root, chord in sections:
        for note in chord:
            synth.place(music, synth.pad(hz(note), end - start + 0.3, 0.25, 0.45, 1500), start, 0.15)
        synth.place(music, synth.sub(hz(root) * 2, end - start, 0.03, 0.3), start, 0.22)
    for step in range(48):
        at = step * 0.3
        if at >= 12.4:
            break
        chord = next(c for s, e, _, c in sections if s <= at < e)
        synth.place(music, synth.pluck(hz(chord[(0, 1, 2, 1)[step % 4]]) * 2, 0.7, 0.35 * (-1) ** step, 700 + step), at, 0.3)
        if at >= 2.2 and step % 2 == 0:
            synth.place(music, synth.kick(0.4), at, 0.22)
            synth.place(music, synth.hat(0.02, step), at + 0.3, 0.3)
    chirps = np.zeros_like(music)
    for chirp in range(17):
        t = synth.seconds(0.14)
        wave = np.sin(2 * np.pi * 4300 * t) * np.sin(2 * np.pi * 38 * t) ** 2 * np.sin(np.pi * t / 0.14)
        synth.place(chirps, synth.stereo(wave, 0.6), 13.4 + chirp * 0.27, 0.035)
    synth.place(music, synth.whoosh(1.6, 12), 2.6, 0.3)
    for note in ("C3", "G3", "C4", "E4", "D5"):
        synth.place(music, synth.pad(hz(note), LENGTH - 14.6, 0.05, 1.2, 2400), 14.6, 0.19)
    synth.place(music, synth.sub(hz("C2") * 2, LENGTH - 14.6, 0.02, 1.0), 14.6, 0.25)
    for at, note in ((14.6, "E5"), (15.1, "G5"), (15.8, "C6")):
        synth.place(music, synth.bell(hz(note), 2.2), at, 0.55)
    return synth.room(music, 0.45, 0.1) + chirps


def main() -> None:
    """Sound the landings and the music onto the draft's picture."""
    script, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    effects = synth.room(landings(arrivals(script)), 0.25, 0.08)
    synth.place(effects, synth.tick(13), 13.2, 2.2)
    finish(video, out, np.zeros_like(effects), 0.5 * bed() + 0.55 * effects)


if __name__ == "__main__":
    main()
