# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V150's scene beside this file: one drawn kind for the picture, and a paper caption for every spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent

CUES = {
    "wind1": ("wind", 0), "was1": ("was", 0), "again": ("again", 0), "was2": ("was", 1), "storm": ("storm", 0),
    "jammed": ("jammed", 0), "held": ("held", 0), "gone": ("gone", 0), "waited": ("waited", 0), "rain": ("rain", 0),
    "cluck": ("cluck", 0), "spat": ("spat", 0), "path": ("saw", 0), "keep": ("ever", 0), "open": ("open", 0),
}
LINES = [
    (None, "A tin rooster\nloved a hen."),
    (("he", 0), "He had to face the wind.\nThere she was!"),
    (("again", 0), "Again! There she was!"),
    (("then", 0), "Then came a storm.\nHe could lose her!"),
    (("so", 0), "So he jammed his axle\nwith a twig."),
    (("he", 3), "He held still.\nAnd she was gone."),
    (("he", 4), "He waited,\neven in the rain."),
    (("then", 1), "Then, behind him: cluck!"),
    (("he", 5), "He spat out the twig,\nand saw her path."),
    (("ever", 0), "Ever kept missing\nsomebody?"),
    (("in", 1), "In a chat,\ntype how;"),
    (("a", 5), "a paper rooster\nwill act it out."),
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
        "tail": 0.35,
        "music": {"file": "bed.wav", "gain": 1.0},
        "sounds": "none",
        "style": "weathercock",
        "world": {"setting": "space"},
        "cast": {},
        "beats": [{"at": "start", "title": "The weathercock and the hen"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "yard", "kind": "yard", "at": "start", "until": "end", "cues": {k: cue(v) for k, v in CUES.items()}},
            *captions,
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
