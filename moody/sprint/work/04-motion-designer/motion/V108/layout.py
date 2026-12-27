# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V108's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "but": ("but", 0), "in": ("in", 0), "woke": ("woke", 0), "it": ("it", 0), "changed": ("changed", 0), "to": ("to", 1),
    "australia": ("australia", 0), "new": ("new", 0), "in2": ("in", 1), "lived": ("lived", 0), "twice": ("twice", 0),
    "so": ("so", 0), "her": ("her", 1), "which": ("which", 0), "open": ("open", 0),
}
LINES = [
    (None, "Her birthday is Friday. But Friday is gone."),
    (("in", 0), "In Samoa, people went to bed on Thursday,"),
    (("woke", 0), "and woke up on Saturday."),
    (("it", 0), "It was 2011. Samoa changed sides of the date line,"),
    (("to", 1), "to share its week with Australia and New Zealand."),
    (("in", 1), "In 1892, it had crossed the other way,"),
    (("and", 2), "and lived Monday, the fourth of July, twice."),
    (("so", 0), "So one great-great-grandmother got two birthdays."),
    (("her", 1), "Her Friday was only the one that was lent."),
    (("which", 0), "Which day would you skip? Tell a chat, and get it as a cartoon."),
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
        "style": "samoa",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The country that skipped a Friday"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "skipped", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
