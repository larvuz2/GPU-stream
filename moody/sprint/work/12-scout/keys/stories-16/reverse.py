# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real SoundCraft turn "say" round, and asks a recognizer what it hears: `python3 reverse.py <folder>`.

SoundCraft 0.20.1 must be listening on 127.0.0.1:7979 (`src/knock/render.sh` of seat 06 starts it). Needs
`kokoro-onnx`, `scipy`, `soundfile`, and `pocketsphinx`, whose small English model comes with it. The recognizer has
to choose one of `WORDS`, so its answer says which of these is nearest, and not that a person would hear the word.
"""

import json
import socket
import sys
import time
from pathlib import Path

import numpy as np
import soundfile
from kokoro_onnx import Kokoro
from pocketsphinx import Decoder
from scipy.signal import resample_poly

MODEL = Path("/opt/moody-voice")
WORDS = ("yes", "no", "say", "less", "ass", "yeah", "us", "ice", "hey", "sigh", "guess")
VOICES = ("am_michael", "am_fenrir", "bm_george", "af_heart", "bf_emma")


def call(method: str, params: dict) -> dict:
    with socket.create_connection(("127.0.0.1", 7979), timeout=30) as link:
        stream = link.makefile("rw")
        stream.write(json.dumps({"id": 1, "method": method, "params": params}) + "\n")
        stream.flush()
        reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def run(command: str, **params: object) -> dict:
    return call("engine.execute", {"command": command, "params": params})


def clip() -> dict:
    return run("session.inspect", detail="full")["tracks"][0]["clips"][-1]


def turned(path: Path, picture: bool) -> Path:
    """Import `path`, process it with Reverse, and return the bounce."""
    rate = soundfile.info(path).samplerate
    run("session.new", name=path.stem, sample_rate=48000)
    run("file.import_audio", path=str(path), at=0)
    length = clip()["length"]
    run("edit.select", start=0, end=length)
    if picture:
        call("ui.set", {"window": "Edit"})
        run("view.zoom_to_selection")
        time.sleep(1.5)
        call("ui.screenshot", {"path": str(path.with_name("before.png"))})
    run("audiosuite.process", process="reverse", params={}, clips=[clip()["id"]])
    if picture:
        time.sleep(1.5)
        call("ui.screenshot", {"path": str(path.with_name("after.png"))})
    out = path.with_name(f"{path.stem}-turned.wav")
    run("file.bounce_mix", path=str(out), bit_depth="32f", dither=False, start=0)
    heard = soundfile.read(out, always_2d=True)[0].mean(axis=1)[:length]
    plain = resample_poly(soundfile.read(path)[0], 48000 // rate, 1)[::-1]
    n = min(len(plain), len(heard))
    print(
        "  alike with the samples read backward:",
        round(float(np.corrcoef(plain[:n], heard[:n])[0, 1]), 4),
    )
    return out


def nearest(path: Path) -> str:
    """The word of `WORDS` the recognizer picks for the sound."""
    sound, rate = soundfile.read(path, always_2d=True)
    loud = resample_poly(sound.mean(axis=1), 16000, rate)
    loud = np.concatenate(
        [np.zeros(4800), loud / np.abs(loud).max() * 0.6, np.zeros(4800)]
    )
    decoder = Decoder(lm=None, loglevel="FATAL")
    decoder.add_jsgf_string(
        "words", f"#JSGF V1.0; grammar w; public <w> = {' | '.join(WORDS)};".encode()
    )
    decoder.activate_search("words")
    decoder.start_utt()
    decoder.process_raw((loud * 32767).astype("<i2").tobytes(), full_utt=True)
    decoder.end_utt()
    return decoder.hyp().hypstr if decoder.hyp() else "nothing"


def main(folder: Path) -> None:
    kokoro = Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
    for voice in VOICES:
        for word in ("say", "yes"):
            sound, rate = kokoro.create(
                f"{word.title()}.", voice=voice, speed=0.9, lang="en-us"
            )
            path = folder / f"{voice}-{word}.wav"
            soundfile.write(path, sound, rate)
            print(voice, word, "->", nearest(path))
            print(
                voice,
                word,
                "turned ->",
                nearest(turned(path, voice == VOICES[0] and word == "say")),
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
