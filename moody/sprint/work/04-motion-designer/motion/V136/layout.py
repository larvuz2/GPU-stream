# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V136's scene beside this file: one drawn kind for the picture, and a caption for each spoken line."""

import json
from pathlib import Path

HERE = Path(__file__).parent
LINES = [
    (("their", 0), "Their map just\ntore in two."),
    (("and", 0), "And the ice pops\nare east."),
    (("but", 0), "But which way\nis east?"),
    (("she", 0), "She plants\nthe umbrella,"),
    (("and", 1), "and marks where\nits shadow ends."),
    (("what", 0), "What is she\nup to?"),
    (("they", 0), "They quarrel.\nThe goat eats lunch."),
    (("a", 0), "A quarter of\nan hour later,"),
    (("the", 3), "the shadow has moved\na hand's width."),
    (("she", 2), "She marks\nit again."),
    (("the", 4), "The first pebble\nis west."),
    (("the", 5), "The second\nis east."),
    (("best", 0), "Best near midday,\nand still only roughly."),
    (("off", 0), "Off she goes,\nand they follow."),
    (("who", 0), "Who got your\nfamily lost?"),
    (("in", 1), "In a chat,\ndescribe that trip;"),
    (("a", 3), "a cartoon goat\ntrots in."),
    (("open", 0), "Open moody.tools"),
]


def cue(word: tuple[str, int], off: int = 0) -> dict:
    """A word cue of the scene."""
    return {"word": word[0], "nth": word[1], "off": off}


captions = [
    {"id": f"c{i}", "kind": "caption", "at": cue(word, -2),
     "until": cue(LINES[i + 1][0], -4) if i + 1 < len(LINES) else "end", "text": text}
    for i, (word, text) in enumerate(LINES)
]
scene = {
    "size": "1080x1920", "fps": 30, "voice": "voice.wav", "timing": "timing.json", "tail": 1.4,
    "music": {"file": "bed.wav", "gain": 1.0}, "sounds": "none", "style": "umbrella", "world": {"setting": "space"}, "cast": {},
    "beats": [{"at": "start", "title": "East"}],
    "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
    "elements": [{"id": "park", "kind": "park", "at": "start", "until": "end"}, *captions],
}
(HERE / "scene.json").write_text(json.dumps(scene, indent=1))
