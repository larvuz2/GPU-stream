# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Makes V122's one knock and has the real SoundCraft copy it: `python3 cut.py <folder>`.

The knock is the first 105 samples of a wood block of the system's soundfont, short enough that at 440 a second no
copy touches the next (a period is 109.09 samples). For each rate SoundCraft imports one clip as long as the period,
the knock and then silence, and `edit.repeat` copies it. At 440 the clip is 1200 samples holding 11 knocks, so the
mean rate is exactly 440. No tone is added anywhere. Writes `knocks.wav`, SoundCraft's bounce, `marks.json`,
where each knock lands in seconds, and SoundCraft's own window close up (`near.png`) and whole (`far.png`).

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

RATE = 48000
SIZE = 105
FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
STEPS = [(0.20, 2, 1.5), (1.90, 3, 1.0), (2.90, 4, 1.0), (3.90, 6, 1.0), (4.90, 8, 1.0), (5.90, 11, 1.0),
         (6.90, 15, 1.2), (8.10, 20, 1.3), (9.40, 27, 1.1), (10.50, 36, 1.1), (11.60, 50, 1.1), (12.70, 70, 0.9),
         (13.60, 100, 0.9), (14.50, 140, 0.8), (15.30, 200, 0.7), (16.00, 290, 0.7), (16.70, 440, 6.2)]
"""Each run of copies: the second it starts, knocks a second, and how long it lasts."""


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


def knock(folder: Path) -> np.ndarray:
    """The wood block's first 105 samples, faded at the end, at full level."""
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.tracks.append(mido.MidiTrack([mido.Message("note_on", channel=9, note=77, velocity=120, time=0),
                                       mido.Message("note_off", channel=9, note=77, time=960)]))
    midi.save(folder / "block.mid")
    subprocess.run(["fluidsynth", "-ni", "-F", str(folder / "block.wav"), "-r", str(RATE), FONT,
                    str(folder / "block.mid")], check=True, capture_output=True)
    sound = soundfile.read(folder / "block.wav")[0].mean(axis=1)
    start = int(np.argmax(np.abs(sound) > 0.1 * np.abs(sound).max()))
    part = sound[start: start + SIZE] * np.concatenate([np.ones(SIZE - 40), np.linspace(1, 0, 40)])
    return 0.8 * part / np.abs(part).max()


def main(folder: Path) -> None:
    """Make the clips, have SoundCraft place and copy them, bounce, and picture the window."""
    one = knock(folder)
    run("session.new", name="One knock", sample_rate=RATE)
    marks = []
    track = None
    for number, (at, rate, seconds) in enumerate(STEPS):
        count, length = (11, 1200) if rate == 440 else (1, round(RATE / rate))
        clip = np.zeros(length)
        for k in range(count):
            start = round(k * RATE / rate)
            clip[start: start + SIZE] = one
        name = folder / f"knock{rate}.wav"
        soundfile.write(name, clip, RATE, subtype="FLOAT")
        copies = round(seconds * RATE / length)
        where = {"track": track, "new_tracks": False} if track else {}
        run("file.import_audio", path=str(name), at=round(at * RATE), **where)
        tracks = run("session.inspect", detail="full")["tracks"]
        track = tracks[0]["name"]
        newest = max(tracks[0]["clips"], key=lambda c: c["start"])
        run("edit.select", clips=[newest["id"]], exact=True)
        run("edit.repeat", count=copies - 1)
        marks += [at + (n * length + round(k * RATE / rate)) / RATE for n in range(copies) for k in range(count)]
    (folder / "marks.json").write_text(json.dumps(marks))
    print(run("file.bounce_mix", path=str(folder / "knocks.wav"), bit_depth=24, dither=False, start=0))
    call("ui.set", {"window": "Edit"})
    for name, start, end in (("near", 18.0, 18.025), ("far", 0.0, 22.9)):
        run("edit.select", tracks=[track], start=round(start * RATE), end=round(end * RATE))
        run("view.zoom_to_selection")
        run("edit.select_none")
        time.sleep(4)
        call("ui.screenshot", {"path": str(folder / f"{name}.png")})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
