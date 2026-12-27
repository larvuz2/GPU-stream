# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V101's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "ask": ("ask", 0), "two": ("two", 0), "start": ("start", 0), "side": ("side", 0), "hill": ("hill", 0), "valley": ("valley", 0), "jan": ("january", 0), "feb": ("february", 0), "sinks": ("sinks", 0),
    "march": ("march", 0), "april2": ("april", 1), "may": ("may", 0), "june": ("june", 0), "july": ("july", 0),
    "from": ("from", 0), "august": ("august", 0), "then": ("then", 0), "down": ("down", 0), "up": ("up", 0),
    "down2": ("down", 1), "up2": ("up", 1), "so": ("so", 0), "birthday": ("birthday", 0), "tell": ("tell", 0), "open": ("open", 0),
}
LINES = [
    (None, "How long is April? Ask your own hands."),
    (("two", 0), "Two fists, side by side. Start at a little finger."),
    (("a", 1), "A hill has thirty-one days. A valley has fewer."),
    (("january", 0), "January, a hill. February sinks you to your hat."),
    (("march", 0), "March, April, May, June, July."),
    (("from", 0), "From hand to hand there is no valley: August is a hill too."),
    (("then", 0), "Then down, up, down, up, to December."),
    (("so", 0), "So April is a valley: thirty days."),
    (("is", 4), "Is your birthday on a hill? Tell a chat, and get a cartoon."),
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
        "tail": 1.5,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "fists",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The year on two fists"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "show", "kind": "fists", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
