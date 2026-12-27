# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sings V153's song, makes the groan from it, and has the real SoundCraft speed it back: `python3 cut.py <folder>`.

The snail's song is six notes on a soundfont choir, the fourth a little flat. The groan is that recording played
eight times as slowly, made here by resampling. SoundCraft 0.20.1 (its method found by seat 12's Scout) then runs
`audiosuite.process` varispeed at speed 2 three times, and the girl's answer, the same notes on another voice, at
speed 0.5 three times. Every step is bounced and its length printed, since SoundCraft accepts a wrong parameter
name and changes nothing. Writes `groan0.wav` to `groan3.wav`, `answer0.wav` to `answer3.wav`, and one picture of
the window per step.

SoundCraft must be listening on 127.0.0.1:7979.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import mido
import numpy as np
import soundfile
from scipy.signal import resample_poly

RATE = 48000
FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
NOTES = [(79, 0.24), (83, 0.24), (86, 0.36), (83, 0.24), (88, 0.48), (86, 0.54)]
"""The song's keys and seconds; `GAP` of silence follows each, so the notes can be counted."""
GAP = 0.08


def call(method: str, params: dict) -> dict:
    """One request on the control channel, and its result."""
    with socket.create_connection(("127.0.0.1", 7979), timeout=90) as link:
        stream = link.makefile("rw")
        stream.write(json.dumps({"id": 1, "method": method, "params": params}) + "\n")
        stream.flush()
        reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def run(command: str, **params: object) -> dict:
    """Run one engine command."""
    return call("engine.execute", {"command": command, "params": params})


def sing(folder: Path, name: str, program: int) -> np.ndarray:
    """The six notes on the soundfont's `program`, mono, the fourth note flat by a third of a semitone."""
    midi = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack([mido.Message("program_change", program=program), mido.Message("control_change", control=1, value=40)])
    wait = 0
    for index, (key, seconds) in enumerate(NOTES):
        flat = -1400 if index == 3 else 0
        track.append(mido.Message("pitchwheel", pitch=flat, time=wait))
        track.append(mido.Message("note_on", note=key, velocity=104))
        track.append(mido.Message("note_off", note=key, time=round(seconds * 960)))
        wait = round(GAP * 960)
    midi.tracks.append(track)
    midi.save(folder / f"{name}.mid")
    subprocess.run(["fluidsynth", "-ni", "-R", "0", "-C", "0", "-g", "0.7", "-F", str(folder / f"{name}-raw.wav"), "-r", str(RATE), FONT,
                    str(folder / f"{name}.mid")], check=True, capture_output=True)
    length = round(sum(s + GAP for _, s in NOTES) * RATE)
    sound = soundfile.read(folder / f"{name}-raw.wav")[0].mean(axis=1)
    sound = np.pad(sound, (0, max(0, length - len(sound))))[:length]
    return 0.6 * sound / np.abs(sound).max()


def steps(folder: Path, name: str, sound: np.ndarray, speed: float) -> None:
    """Import `sound`, change its speed three times, and bounce and picture each step."""
    soundfile.write(folder / f"{name}.wav", sound, RATE, subtype="FLOAT")
    run("session.new", name=name, sample_rate=RATE)
    run("file.import_audio", path=str(folder / f"{name}.wav"), at=0)
    call("ui.set", {"window": "Edit"})
    for step in range(4):
        clip = run("session.inspect", detail="full")["tracks"][0]["clips"][-1]
        if step == 0:
            run("edit.select", start=0, end=max(clip["length"], round(clip["length"] / speed**3)))
            run("view.zoom_to_selection")
        else:
            run("audiosuite.process", process="varispeed", params={"speed": speed}, clips=[clip["id"]])
            clip = run("session.inspect", detail="full")["tracks"][0]["clips"][-1]
        out = folder / f"{name}{step}.wav"
        run("file.bounce_mix", path=str(out), bit_depth="32f", dither=False, start=0)
        print(name, step, f"{clip['length'] / RATE:.3f} s")
        run("edit.select_none")
        time.sleep(2.5)
        call("ui.screenshot", {"path": str(folder / f"{name}{step}.png")})


def main(folder: Path) -> None:
    """Sing, slow, and hand both to SoundCraft."""
    song = sing(folder, "song", 52)
    soundfile.write(folder / "song.wav", song, RATE, subtype="FLOAT")
    groan = resample_poly(song, 8, 1)
    steps(folder, "groan", groan, 2)
    steps(folder, "answer", sing(folder, "girl", 53), 0.5)
    back = soundfile.read(folder / "groan3.wav", always_2d=True)[0].mean(axis=1)[: len(song)]
    print("three doublings against the song:", round(float(np.corrcoef(back[2000:], song[2000 : len(back)])[0, 1]), 5))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
