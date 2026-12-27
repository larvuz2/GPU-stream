# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has SoundCraft turn the two recorded "say"s round: `python3 sound.py <folder>`.

SoundCraft 0.20.1 must be listening on 127.0.0.1:7979 (`render.sh` starts it). For the father and the daughter it
writes `<who>-say.wav` as the voice model spoke it and `<who>-yes.wav` as the app bounced it after AudioSuite's
Reverse, and for the father the app's window before and after (`app-before.png`, `app-after.png`). `film.py` puts
these very files in the mix, so what is heard is the app's output.
"""

from __future__ import annotations

import json
import socket
import sys
import time
from pathlib import Path

import soundfile
from kokoro_onnx import Kokoro

MODEL = Path("/opt/moody-voice")
VOICES = {"father": "bm_george", "girl": "bf_emma"}


def call(method: str, params: dict) -> dict:
    """One request on the app's control port; raises when the app refuses it."""
    with socket.create_connection(("127.0.0.1", 7979), timeout=30) as link:
        stream = link.makefile("rw")
        stream.write(json.dumps({"id": 1, "method": method, "params": params}) + "\n")
        stream.flush()
        reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def run(command: str, **params: object) -> dict:
    """One command of the app's engine."""
    return call("engine.execute", {"command": command, "params": params})


def clip() -> dict:
    """The session's one clip."""
    return run("session.inspect", detail="full")["tracks"][0]["clips"][-1]


def shoot(path: Path) -> None:
    """A picture of the app's window, once it has drawn."""
    time.sleep(1.5)
    call("ui.screenshot", {"path": str(path)})


def main(folder: Path) -> None:
    """Speak each "say", turn it round in the app, and keep both."""
    kokoro = Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
    for who, voice in VOICES.items():
        sound, rate = kokoro.create("Say.", voice=voice, speed=0.9, lang="en-gb")
        # The session and the clip take the file's name, and the window shows it.
        (folder / who).mkdir(exist_ok=True)
        path = folder / who / "say.wav"
        soundfile.write(path, sound, rate)
        soundfile.write(folder / f"{who}-say.wav", sound, rate)
        run("session.new", name=who, sample_rate=48000)
        run("file.import_audio", path=str(path), at=0)
        length = clip()["length"]
        run("edit.select", start=0, end=length)
        call("ui.set", {"window": "Edit"})
        run("view.zoom_to_selection")
        if who == "father":
            shoot(folder / "app-before.png")
        run("audiosuite.process", process="reverse", params={}, clips=[clip()["id"]])
        if who == "father":
            shoot(folder / "app-after.png")
        run("file.bounce_mix", path=str(folder / f"{who}-yes.wav"), bit_depth="32f", dither=False, start=0)
        turned = soundfile.read(folder / f"{who}-yes.wav", always_2d=True)[0].mean(axis=1)[:length]
        soundfile.write(folder / f"{who}-yes.wav", turned, 48000, subtype="FLOAT")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
