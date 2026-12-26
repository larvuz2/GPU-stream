# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V97's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {name: (name, 0) for name in ("shut", "look", "now", "gone", "the", "except", "so", "what", "open")}
CUES["the"] = ("the", 1)
LINES = [
    (None, "This mouse can vanish inside your own eye."),
    (("shut", 0), "Shut your left eye. Look at the cat's nose."),
    (("now", 0), "Now slowly bring it almost to your nose."),
    (("gone", 0), "Gone? She is standing in your blind spot."),
    (("the", 1), "The back of your eye catches light,"),
    (("except", 0), "except where the nerve gets out."),
    (("so", 0), "So your brain fills the hole with paper."),
    (("what", 0), "What would you hide? Ask a chat for a film where it vanishes."),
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
        "tail": 0.6,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "mouse",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The mouse your eye cannot see"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "blindspot", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
