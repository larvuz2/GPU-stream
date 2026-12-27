# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V167's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
lines = (HERE / "script.txt").read_text().splitlines()
SHOWN = [
    "He is frozen.\nShe is baking.", "Both try\none tub.", "Too hot!\nToo cold!", "He shovels\nin snow.", "She pours in\nthe kettle.",
    "Nothing changes.", "Their girl\nwaits:", "one hand\nin snow,", "one round\na cup.", "Then both\ngo in.", "\"Hot!\"\nsays one hand.",
    "\"Cold!\"\nsays the other.", "The same water can\nfeel warm or cool.", "So in\nthey climb.", "Just right.", "Still\njust right.",
    "Just right.", "One finger:\nbrrr!", "Bickered at\nhome lately?", "Describe that\nsquabble in a chat;", "a cartoon\nreferee arrives.",
    "Open moody.tools",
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
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "bath", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "Bath"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "tub", "kind": "bath", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
