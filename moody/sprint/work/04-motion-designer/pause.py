# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Hold a silence before words of a spoken script, so an answer stays on screen while it is read.

    python pause.py DIR

reads `DIR/pause`, one `word seconds` line per pause (the first time the word is said, or the Nth for `word#N`), and lengthens
`DIR/voice.wav` there, moving every later time in `DIR/voice.motion.json` with it.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

here = Path(sys.argv[1])
audio, rate = soundfile.read(here / "voice.wav", dtype="float32")
words = json.loads((here / "voice.motion.json").read_text())
for row in (here / "pause").read_text().split("\n"):
    if not row.strip():
        continue
    word, seconds = row.split()
    word, _, nth = word.partition("#")
    said = [i for i, w in enumerate(words) if w["w"].strip(".,?!").lower() == word]
    first = said[int(nth or 1) - 1]
    at = (words[first - 1]["e"] + words[first]["s"]) / 2 if first else 0.0
    audio = np.insert(
        audio, int(at * rate), np.zeros(int(float(seconds) * rate), np.float32)
    )
    for w in words[first:]:
        w["s"], w["e"] = (
            round(w["s"] + float(seconds), 3),
            round(w["e"] + float(seconds), 3),
        )
soundfile.write(here / "voice.wav", audio, rate)
(here / "voice.motion.json").write_text(json.dumps(words))
