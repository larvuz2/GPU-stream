# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V132's scene beside this file: one drawn kind for the picture, and captions for the only spoken lines.

The voice starts `VOICE_AT` frames in: the story before it is told without words.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
VOICE_AT = 564
LINES = [
    (("lost", 0), "Lost a sock?"),
    (("describe", 0), "Describe its escape in a chat:"),
    (("back", 0), "back comes a cartoon."),
    (("open", 0), "Open moody.tools"),
]


def cue(word: tuple[str, int], off: int = 0) -> dict:
    """A word cue of the scene."""
    return {"word": word[0], "nth": word[1], "off": off}


captions = [
    {"id": f"c{i}", "kind": "caption", "at": cue(word, -2),
     "until": cue(LINES[i + 1][0], -5) if i + 1 < len(LINES) else "end", "text": text}
    for i, (word, text) in enumerate(LINES)
]
scene = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": VOICE_AT, "tail": 1.3,
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "sock", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "The mountain"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "mountain", "kind": "summit", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
