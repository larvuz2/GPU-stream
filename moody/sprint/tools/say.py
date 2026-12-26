# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Speak a script on this machine, and write when each of its words is said.

    /opt/moody-tools/bin/python moody/sprint/tools/say.py script.txt --out voice [--voice af_heart] [--speed 1.0]
    /opt/moody-tools/bin/python moody/sprint/tools/say.py --voices

The voice is Kokoro (Apache-2.0 weights), run on the processor. Each line of
the script is spoken by itself and joined to the last with `--gap` seconds of
silence, so a line's start is exact; within a line the words share its time by
their length, which drifts by a fraction of a word and starts again at the next
line. Short lines, one caption each, therefore land best.

Writes `voice.wav`, `voice.words.json` for the split-chat ads
(`{"words": [{"text", "start", "end", "type"}]}`), and `voice.motion.json` for
`cutroom motion time --words` (`[{"w", "s", "e"}]`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile
from kokoro_onnx import Kokoro

MODEL = Path("/opt/moody-voice")


def spread(line: str, start: float, seconds: float) -> list[tuple[str, float, float]]:
    """Each word of a line with its start and end, its share of the line's time by its length."""
    words = line.split()
    weights = [len(word) + 2 + (3 if word[-1] in ",.;:!?" else 0) for word in words]
    ends = np.cumsum(weights) / sum(weights) * seconds + start
    return [(word, float(begin), float(end)) for word, begin, end in zip(words, [start, *ends[:-1]], ends)]


def main() -> None:
    """Speak the script and write the voice and its two timing files."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", nargs="?")
    parser.add_argument("--out", default="voice")
    parser.add_argument("--voice", default="af_heart")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--gap", type=float, default=0.12)
    parser.add_argument("--lang", default="en-us")
    parser.add_argument("--voices", action="store_true")
    arguments = parser.parse_args()
    kokoro = Kokoro(str(MODEL / "kokoro-v1.0.onnx"), str(MODEL / "voices-v1.0.bin"))
    if arguments.voices:
        print(" ".join(kokoro.get_voices()))
        return
    if not arguments.script:
        parser.error("a script is needed")
    parts: list[np.ndarray] = []
    said: list[tuple[str, float, float]] = []
    at, rate = 0.0, 24000
    for line in filter(None, (row.strip() for row in Path(arguments.script).read_text(encoding="utf-8").splitlines())):
        audio, rate = kokoro.create(line, voice=arguments.voice, speed=arguments.speed, lang=arguments.lang)
        seconds = len(audio) / rate
        said += spread(line, at, seconds)
        parts += [audio, np.zeros(round(arguments.gap * rate), dtype=audio.dtype)]
        at += seconds + round(arguments.gap * rate) / rate
    out = Path(arguments.out)
    soundfile.write(f"{out}.wav", np.concatenate(parts), rate)
    ads = {"words": [{"text": word, "start": round(start, 3), "end": round(end, 3), "type": "word"} for word, start, end in said]}
    Path(f"{out}.words.json").write_text(json.dumps(ads), encoding="utf-8")
    Path(f"{out}.motion.json").write_text(json.dumps([{"w": w, "s": round(s, 3), "e": round(e, 3)} for w, s, e in said]), encoding="utf-8")
    print(f"{out}.wav {at:.1f} s, {len(said)} words")


if __name__ == "__main__":
    main()
