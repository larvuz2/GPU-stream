# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real SoundCraft speed a groan up three times, and slow a tune down three times: `python3 groan.py <folder>`.

SoundCraft 0.20.1 must be listening on 127.0.0.1:7979 (`src/knock/render.sh` of seat 06 starts it). The groan is a
stand-in tune, made here eight times too slow. Writes one bounce and one picture of the window per step.
"""

import json
import socket
import sys
import time
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
NOTES = [(784, 0.35), (988, 0.35), (1175, 0.5), (988, 0.3), (1319, 0.7), (1175, 0.8)]


def call(method: str, params: dict) -> dict:
    with socket.create_connection(("127.0.0.1", 7979), timeout=90) as link:
        stream = link.makefile("rw")
        stream.write(json.dumps({"id": 1, "method": method, "params": params}) + "\n")
        stream.flush()
        reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def run(command: str, **params: object) -> dict:
    return call("engine.execute", {"command": command, "params": params})


def tune(slow: int) -> np.ndarray:
    """The little song, `slow` times as slow and as deep, with the same overtones."""
    parts = []
    for hertz, seconds in NOTES:
        t = np.arange(int(RATE * seconds * slow)) / RATE / slow
        turn = 2 * np.pi * np.cumsum(hertz * (1 + 0.012 * np.sin(35 * t))) / RATE / slow
        swell = np.minimum(1, t / 0.05) * np.minimum(1, (seconds - t) / 0.08)
        parts.append(swell * sum(np.sin(k * turn) / k**1.3 for k in range(1, 9)))
    sound = np.concatenate(parts)
    return 0.5 * sound / np.abs(sound).max()


def steps(folder: Path, name: str, sound: np.ndarray, speed: float) -> np.ndarray:
    """Import `sound`, change its speed three times, and return the last bounce."""
    soundfile.write(folder / f"{name}.wav", sound, RATE, subtype="FLOAT")
    run("session.new", name=name, sample_rate=RATE)
    run("file.import_audio", path=str(folder / f"{name}.wav"), at=0)
    call("ui.set", {"window": "Edit"})
    for step in range(4):
        clip = run("session.inspect", detail="full")["tracks"][0]["clips"][-1]
        if step == 0:
            run(
                "edit.select",
                start=0,
                end=max(clip["length"], round(clip["length"] / speed**3)),
            )
            run("view.zoom_to_selection")
        else:
            run(
                "audiosuite.process",
                process="varispeed",
                params={"speed": speed},
                clips=[clip["id"]],
            )
            clip = run("session.inspect", detail="full")["tracks"][0]["clips"][-1]
        out = folder / f"{name}{step}.wav"
        run("file.bounce_mix", path=str(out), bit_depth="32f", dither=False, start=0)
        heard = soundfile.read(out, always_2d=True)[0].mean(axis=1)[: clip["length"]]
        part = heard[int(len(heard) * 0.03) : int(len(heard) * 0.1)]
        peak = (
            np.argmax(np.abs(np.fft.rfft(part * np.hanning(len(part)), 1 << 20)))
            * RATE
            / (1 << 20)
        )
        print(name, step, f"{clip['length'] / RATE:.3f} s, first note {peak:.1f} Hz")
        run("edit.select_none")
        time.sleep(1.5)
        call("ui.screenshot", {"path": str(folder / f"{name}{step}.png")})
    return heard


def alike(a: np.ndarray, b: np.ndarray) -> float:
    """How alike two sounds are at the best shift within 20 ms, 1 being the same."""
    n = min(len(a), len(b)) - 2000
    return max(
        np.corrcoef(a[1000 + s : n + s], b[1000:n])[0, 1] for s in range(-960, 961, 1)
    )


if __name__ == "__main__":
    here = Path(sys.argv[1])
    song = tune(1)
    up = steps(here, "groan", tune(8), 2)
    print("groan, three doublings, against the song:", round(alike(up, song), 5))
    down = steps(here, "answer", song, 0.5)
    print(
        "song, three halvings, against the groan:",
        round(alike(down[:200000], tune(8)[:200000]), 5),
    )
