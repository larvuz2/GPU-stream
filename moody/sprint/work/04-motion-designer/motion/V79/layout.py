# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V79's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {"it": ("it", 0), "which": ("which", 0), "so": ("so", 0), "an": ("an", 0), "every": ("every", 0),
        "sailed": ("sailed", 0), "panama": ("panama", 0), "and": ("and", 0), "in": ("in", 1), "no": ("no", 0), "open": ("open", 0)}
TEXTS = [
    (None, "This stone is leaving London for the desert."),
    ("it", "It was part of London Bridge,"),
    ("which", "which was getting too weak for the traffic."),
    ("so", "So in 1968, London sold it."),
    ("an", "An American bought it to draw people to his new town."),
    ("every", "Every stone got a number,"),
    ("sailed", "sailed through the Panama Canal,"),
    ("and", "and rode a truck into Arizona."),
    ("in", "In 1971 it opened again, by a lake."),
    ("no", "No camera rode that truck. Chat with an AI, get your own journey drawn."),
    ("open", "Open moody.tools"),
]


def cue(name: str | None, off: int = 0):
    """A word cue of the scene, or its start."""
    return "start" if name is None else {"word": CUES[name][0], "nth": CUES[name][1], "off": off}


def scene() -> dict:
    """The scene: the picture, then the captions, each held until the next arrives."""
    captions = []
    for i, (name, text) in enumerate(TEXTS):
        until = cue(TEXTS[i + 1][0], -5) if i + 1 < len(TEXTS) else "end"
        captions.append({"id": f"c{i}", "kind": "caption", "at": cue(name, -2), "until": until, "text": text})
    return {
        "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "voice_start": 0, "tail": 0.8,
        "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "arizona", "world": {"setting": "space"},
        "cast": {}, "beats": [{"at": "start", "title": "The bridge that was sent to the desert"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [{"id": "show", "kind": "journey", "at": "start", "until": "end", "cues": {k: cue(k) for k in CUES}}, *captions],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
