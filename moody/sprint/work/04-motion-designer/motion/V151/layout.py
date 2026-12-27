# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V151's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
LINES = [
    (("he", 0), "He copied her map,\nstain and all."),
    (("so", 0), "So she drew a town\nthat wasn't there,"),
    (("and", 1), "and named it after\nher dog: Biscuit."),
    (("he", 1), "He copied that too."),
    (("got", 0), "Got you!"),
    (("but", 0), "But it is there,\nhe said."),
    (("her", 2), "Her readers went\nlooking, and stayed."),
    (("she", 1), "She bowed."),
    (("the", 0), "The hats were\nfor the dog."),
    (("some", 0), "Some mapmakers really\ndid hide invented places,"),
    (("to", 0), "to catch whoever\ncopied them."),
    (("could", 0), "Could your pet\nbe mayor?"),
    (("describe", 0), "Describe its big day\nin a chat,"),
    (("where", 0), "where cartoon\nneighbors cheer."),
    (("open", 0), "Open moody.tools"),
]


def cue(word: tuple[str, int], off: int = 0) -> dict:
    """A word cue of the scene."""
    return {"word": word[0], "nth": word[1], "off": off}


captions = [
    {"id": f"c{i}", "kind": "caption", "at": cue(word, -2),
     "until": cue(LINES[i + 1][0], -4) if i + 1 < len(LINES) else "end", "text": text}
    for i, (word, text) in enumerate(LINES)
]
scene = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 1.4,
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "town", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "The trap"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "town", "kind": "town", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
