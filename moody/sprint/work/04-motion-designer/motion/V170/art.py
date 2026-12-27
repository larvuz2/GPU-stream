# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V170's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
lines = (HERE / "script.txt").read_text().splitlines()
SHOWN = [
    "He fishes\nfor supper,", "and catches\na sock.", "Then seven more.", "Then eight\nsleeves!", "“Warm!”", "Far below,\nsomeone shivers",
    "by an empty\nwashing line.", "Up it comes.", "He counts\nits arms.", "Then his\nsleeves.", "Off it comes,\nslowly.",
    "Night falls,\nand he is cold.", "Then eight warm\nsleeves close in.", "Fished out\nsomething odd?", "Describe the catch\nin a chat;",
    "its cartoon owner\nwants a word.", "Open moody.tools",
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
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "socks", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "Socks"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "pier", "kind": "socks", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
