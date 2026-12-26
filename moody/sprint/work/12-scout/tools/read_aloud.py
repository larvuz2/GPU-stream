# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Speak a script as `say.py` does, with each word's time read from the voice model instead of guessed.

    /opt/moody-tools/bin/python moody/sprint/work/12-scout/tools/read_aloud.py script.txt --out voice \
      [--voice af_heart] [--speed 1.0] [--gap 0.12] [--together 1]

It writes the same `voice.wav`, `voice.words.json`, and `voice.motion.json`.

Kokoro decides how long every sound lasts before it makes the audio, but the
published ONNX file does not hand those durations out. `timed_model` writes a
copy that does, by appending a few bytes: a protobuf message followed by more
of its own fields reads as one merged message, so nothing is parsed or rebuilt,
and the weights and the audio stay as they were.

`--together N` speaks up to N tokens' worth of neighboring lines in one breath.
The model's voice notes call it weak under 10 to 20 tokens, best around 100 to
200, and hurried past 400, and a caption line alone is often under 50. With the
default every line is spoken by itself. A blank line in the script always starts
a new breath, `--gap` is the silence between breaths, and within one the pause
between two lines is the model's own, so each line needs its punctuation.
"""

from __future__ import annotations

import argparse
import json
import os
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import soundfile
from kokoro_onnx import Kokoro
from kokoro_onnx.sliding import Timing

MODEL = Path("/opt/moody-voice")
RATE = 24000
DURATIONS = b"/encoder/Clip_output_0"
"""The graph's own value for the frames each token lasts, in the `kokoro-v1.0.onnx` that the sprint installs."""

LATE = 0.065
"""How much later than the ear the model reports a sound, in seconds.

Fitted on 17 pauses of the sprint's first five scripts, then checked on other lines and voices (`measure_voice.py`).
"""


def field(number: int, data: bytes) -> bytes:
    """One length-delimited protobuf field."""
    size, length = len(data), b""
    while size > 127:
        length += bytes([size & 127 | 128])
        size >>= 7
    return bytes([number << 3 | 2]) + length + bytes([size]) + data


def timed_model() -> Path:
    """The model with its durations as a second output, written beside the original the first time.

    The part file is named for this process, so that two scripts spoken at once do not take each other's away.
    """
    timed = MODEL / "kokoro-v1.0-timed.onnx"
    extra = field(7, field(1, field(1, DURATIONS) + field(2, b"duration") + field(4, b"Identity")) + field(12, field(1, b"duration")))
    original = MODEL / "kokoro-v1.0.onnx"
    if not timed.exists() or timed.stat().st_size != original.stat().st_size + len(extra):
        part = timed.with_suffix(f".{os.getpid()}.part")
        part.write_bytes(original.read_bytes() + extra)
        part.rename(timed)
    return timed


def word_times(kokoro: Kokoro, line: str, lang: str, spoken: list[Timing]) -> list[tuple[str, float, float]]:
    """Each word of a line with its start and end.

    The sounds of each word spoken alone are lined up with those of the line.
    Counting the runs between spaces would not do: a number ("105") is several
    runs and a pair such as "of the" is one, and in one line they can cancel.
    """
    words = line.split()
    sounds = [sound for sound in spoken if sound.phoneme != " "]
    alone = [kokoro.tokenizer.known(kokoro.tokenizer.phonemize(word, lang)).replace(" ", "") for word in words]
    matched = SequenceMatcher(None, "".join(alone), "".join(sound.phoneme for sound in sounds), autojunk=False).get_matching_blocks()
    known = [(a + step, b + step) for a, b, size in matched for step in range(size + 1)]
    ends = np.cumsum([len(sound) for sound in alone])
    places = np.interp([0, *ends], *zip(*known)).round().astype(int)
    found = []
    for word, first, last in zip(words, places, places[1:]):
        first = min(first, len(sounds) - 1)
        own = [sound for sound in sounds[first:last] if sound.phoneme not in ".,;:!?—…"] or [sounds[first]]
        found.append((word, own[0].start, own[-1].end))
    return found


def heard_until(audio: np.ndarray, start: float, end: float) -> float:
    """Where a word's sound stops: the model counts the pause before a period as part of the word."""
    step = RATE // 100
    level = audio[: len(audio) // step * step].reshape(-1, step)
    loud = np.sqrt((level**2).mean(1)) > np.abs(audio).max() * 0.01
    first, last = int(start * 100), min(int(end * 100), len(loud))
    sounding = np.flatnonzero(loud[first:last])
    return min(end, (first + int(sounding[-1]) + 1) / 100) if len(sounding) else end


def takes(kokoro: Kokoro, lines: list[str], lang: str, together: int) -> list[list[str]]:
    """The lines in the order given, neighbors joined while they stay within `together` tokens and no blank line parts them."""
    found: list[list[str]] = []
    size = 0
    for line in lines:
        if not line:
            size = together
            continue
        tokens = len(kokoro.tokenizer.tokenize(kokoro.tokenizer.phonemize(line, lang)))
        if found and size + tokens + 1 <= together:
            found[-1].append(line)
            size += tokens + 1
        else:
            found.append([line])
            size = tokens
    return found


def speak(
    kokoro: Kokoro, lines: list[str], voice: str, speed: float, gap: float, lang: str, together: int
) -> tuple[np.ndarray, list[tuple[str, float, float]]]:
    """The whole script's audio and its words' times."""
    parts: list[np.ndarray] = []
    said: list[tuple[str, float, float]] = []
    at = 0.0
    for take in takes(kokoro, lines, lang, together):
        sounds = " ".join(kokoro.tokenizer.phonemize(line, lang).strip() for line in take)
        audio, _, spoken = kokoro.create_timed(sounds, voice, speed, lang, is_phonemes=True, sentence_pause=0, clause_pause=0)
        for line in take:
            size = len(kokoro.tokenizer.known(kokoro.tokenizer.phonemize(line, lang).strip()))
            for word, start, end in word_times(kokoro, line, lang, spoken[:size]):
                start, end = max(start - LATE, 0), max(end - LATE, 0)
                said.append((word, start + at, heard_until(audio, start, end) + at))
            spoken = spoken[size + 1 :]
        silence = np.zeros(round(gap * RATE), dtype=audio.dtype)
        parts += [audio, silence]
        at += (len(audio) + len(silence)) / RATE
    return np.concatenate(parts), said


def main() -> None:
    """Speak the script and write the voice and its two timing files."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script")
    parser.add_argument("--out", default="voice")
    parser.add_argument("--voice", default="af_heart")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--gap", type=float, default=0.12)
    parser.add_argument("--lang", default="en-us")
    parser.add_argument("--together", type=int, default=1)
    arguments = parser.parse_args()
    kokoro = Kokoro(str(timed_model()), str(MODEL / "voices-v1.0.bin"))
    lines = [row.strip() for row in Path(arguments.script).read_text(encoding="utf-8").splitlines()]
    audio, said = speak(kokoro, lines, arguments.voice, arguments.speed, arguments.gap, arguments.lang, arguments.together)
    soundfile.write(f"{arguments.out}.wav", audio, RATE)
    ads = {"words": [{"text": word, "start": round(start, 3), "end": round(end, 3), "type": "word"} for word, start, end in said]}
    Path(f"{arguments.out}.words.json").write_text(json.dumps(ads), encoding="utf-8")
    motion = [{"w": word, "s": round(start, 3), "e": round(end, 3)} for word, start, end in said]
    Path(f"{arguments.out}.motion.json").write_text(json.dumps(motion), encoding="utf-8")
    print(f"{arguments.out}.wav {len(audio) / RATE:.1f} s, {len(said)} words")


if __name__ == "__main__":
    main()
