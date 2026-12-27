# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V127's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {"borrowed": ("borrowed", 0), "two": ("two", 0), "chairs": ("chairs", 0), "everybody": ("everybody", 0), "see": ("see", 0),
        "when": ("when", 0), "nobody": ("nobody", 0), "more": ("more", 0), "who2": ("who", 1), "open": ("open", 0)}
LINES = [
    (None, "One big hat."),
    (("one", 1), "One borrowed cushion."),
    (("then", 0), "Then two."),
    (("then", 1), "Then chairs."),
    (("then", 2), "Then everybody."),
    (("who", 0), "Who can see now?"),
    (("when", 0), "When everybody rises, nobody sees more."),
    (("who", 1), "Who always blocks your view? Describe them in a chat, then watch that cartoon."),
]


def cue(word: tuple[str, int] | None, off: int = 0):
    """A word cue of the scene, or its start."""
    return "start" if word is None else {"word": word[0], "nth": word[1], "off": off}


def scene() -> dict:
    """The scene: the picture, then the captions, each held until the next arrives."""
    captions = []
    for i, (word, text) in enumerate(LINES):
        until = cue(LINES[i + 1][0], -5) if i + 1 < len(LINES) else "end"
        captions.append({"id": f"c{i}", "kind": "caption", "at": cue(word, -2) if i else cue(("one", 0), 24), "until": until, "text": text})
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.6,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "seat",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "A better seat"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "house", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
