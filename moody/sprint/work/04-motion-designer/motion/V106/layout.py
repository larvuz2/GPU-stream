# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V106's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
LINES = [
    (("red", 0), "Red outside, white inside:\nthat is his plan."),
    (("he", 0), "He paints,\nand never crosses an edge."),
    (("once", 0), "Once round, he finds\nwhite, right behind\nhis first stroke."),
    (("twice", 0), "Twice round, it is all red.\nThere never was an inside."),
    (("now", 0), "Now cut it along\nthe middle. Two rings?"),
    (("no", 0), "No. One ring,\ntwice as long."),
    (("make", 0), "Make one: a paper strip,\none half twist, some tape."),
    (("then", 0), "Then cut along\nthe middle."),
    (("whose", 0), "Whose jaw would\nthis drop?"),
    (("type", 0), "Type their reaction\ninto a chat, then\nwatch the cartoon."),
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
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "oneside", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "The ring"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "ring", "kind": "ring", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
