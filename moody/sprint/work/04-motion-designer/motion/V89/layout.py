# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V89's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "moon": ("moon", 0), "pyramid": ("pyramid", 0), "no": ("no", 0), "up": ("one", 0), "down": ("one", 1),
    "same": ("same", 0), "home": ("home", 0), "four": ("four", 0), "five": ("five", 1), "to": ("to", 6),
    "half": ("half", 0), "know": ("know", 0), "race": ("race", 0), "open": ("open", 0),
}
LINES = [
    (None, "Cleopatra lived closer in time to the Moon landing"),
    (("than", 0), "than to the building of the Great Pyramid."),
    (("no", 0), "No? She sends two beetles along the years."),
    (("one", 0), "One climbs up, to the first steps on the Moon."),
    (("one", 1), "One climbs down, to the pyramid being built."),
    (("same", 0), "Same speed. Each knot is 500 years."),
    (("the", 7), "The Moon beetle is home first!"),
    (("four", 0), "Four knots to the Moon. Five to the pyramid."),
    (("to", 6), "To her, that pyramid was already about 2,500 years old."),
    (("know", 0), "Know two dates that feel wrong? Chat, and race them in a cartoon."),
    (("open", 0), "Open moody.tools"),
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
        "tail": 1.2,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "cleo",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "Closer to the Moon than to the pyramid"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "ropeofyears", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
