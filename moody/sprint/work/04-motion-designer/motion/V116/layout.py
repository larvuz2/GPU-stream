# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V116's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {"bows": ("bows", 0), "hills": ("hills", 0), "oh": ("oh", 0), "what": ("what", 0), "wobbles": ("wobbles", 0), "open": ("open", 0)}
LINES = [
    (None, "This rope will not hold still."),
    (("the", 0), "The hill bows back."),
    (("hills", 0), "Hills do not do that."),
    (("oh", 0), "Oh."),
    (("what", 0), "What will not hold still may only be on its way."),
    (("what", 1), "What wobbles in your week? Message a chat, and request your film."),
]


def cue(word: tuple[str, int] | None, off: int = 0):
    """A word cue of the scene, or its start."""
    return "start" if word is None else {"word": word[0], "nth": word[1], "off": off}


def scene() -> dict:
    """The scene: the picture, then the captions, each held until the next arrives."""
    captions = []
    for i, (word, text) in enumerate(LINES):
        until = cue(LINES[i + 1][0], -5) if i + 1 < len(LINES) else "end"
        captions.append({"id": f"c{i}", "kind": "caption", "at": cue(word, -2), "until": until, "text": text})
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.6,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "rope",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The hill at the end of the rope"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "tailrope", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
