# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V164's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
lines = (HERE / "script.txt").read_text().splitlines()
SHOWN = [
    "Who is her\nnearest neighbor?", "500 km:\nnobody.", "1,000 km:\nstill nobody.", "First land:\n2,700 km.",
    "Yet she has set\ntwo plates.", "Then a light\ngoes over.", "The space station.\n400 km, straight up.",
    "Overhead,\nno land is as near.", "Up there,\nsupper is a can.", "She waves.\nHe is gone.", "Soon he\nwill be back.",
    "So she serves\nsoup,", "then fish,", "then cake.", "And up there,\na can goes up.", "Cooked for a\nguest lately?",
    "Describe that\ndinner in a chat;", "a supper cartoon\nsets sail.", "Open moody.tools",
]
words = json.loads((HERE / "timing.json").read_text())["words"]
bare = [w["w"].strip(".,;:!?").lower() for w in words]
starts, cue, at = [], [], 0
for line in lines:
    starts.append(words[at]["s"])
    cue.append({"word": bare[at], "nth": bare[:at].count(bare[at])})
    at += len(line.split())
(HERE / "cues.json").write_text(json.dumps({"lines": starts, "words": words}))
captions = [
    {"id": f"c{i}", "kind": "caption", "at": {**c, "off": -2}, "until": {**cue[i + 1], "off": -4} if i + 1 < len(cue) else "end", "text": text}
    for i, (c, text) in enumerate(zip(cue, SHOWN, strict=True))
]
scene = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 0.8,
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "nemo", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "Dinner"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "sea", "kind": "nemo", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
