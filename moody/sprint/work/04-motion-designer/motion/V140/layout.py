# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V140's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
LINES = [
    (("his", 0), "His trumpet knocks\nher pictures down."),
    (("so", 0), "So she writes\nto number eight."),
    (("it", 0), "It goes by van,\nby train, by ship,"),
    (("lands", 0), "and lands one door away."),
    (("answer", 0), "His answer takes\nthe same long road."),
    (("angry", 0), "Angry. Less angry."),
    (("a", 0), "A pressed flower."),
    (("red", 0), "The red line grows\nas thick as a river."),
    (("so", 1), "So she carries\nher box one step,"),
    (("worn-out", 0), "and the worn-out\npostman gets her room."),
    (("what", 0), "What comes through\nyour wall?"),
    (("type", 0), "Type that racket\ninto a chat and watch\na noisy cartoon."),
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
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "letter", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "The letter"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "post", "kind": "post", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
