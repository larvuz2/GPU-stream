# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V123's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "soaked": ("soaked", 0), "then": ("then", 0), "message": ("message", 0), "nerves": ("nerves", 0),
    "narrow": ("narrow", 0), "like": ("like", 0), "and": ("and", 0), "poles": ("poles", 0), "out": ("out", 0), "message2": ("message", 1), "stops": ("stops", 0),
    "smooth": ("smooth", 0), "do": ("do", 0), "hiccup": ("hiccup", 0), "blush": ("blush", 0), "sneeze": ("sneeze", 0),
    "twice": ("twice", 0), "describe": ("describe", 0), "comes": ("comes", 0),
}
LINES = [
    (None, "Your fingers got old in one bath."),
    (("soaked", 0), "Soaked up water?"),
    (("then", 0), "Then why not your belly?"),
    (("a", 0), "A message runs down your arm."),
    (("your", 3), "Your nerves narrow the blood vessels in your fingertips,"),
    (("and", 0), "and the skin folds,"),
    (("like", 0), "like a tent with its poles pulled in."),
    (("out", 0), "Out of the water, the message stops."),
    (("the", 4), "The skin lies smooth again."),
    (("do", 0), "Do you hiccup, blush, or sneeze twice?"),
    (("describe", 0), "Describe yours in a chat."),
    (("out", 1), "Out comes a cartoon."),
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
        "tail": 1.3,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "wrinkle",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The bath"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "bath", "kind": "soak", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
