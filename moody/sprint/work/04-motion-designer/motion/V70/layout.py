# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write V70's scene beside this file: a child counting sheep, and the sheep that would not jump."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def scene() -> dict:
    """One drawn kind for the whole film; the counted numbers are part of it, so the only caption is the end line."""
    return {
        "size": "1080x1920",
        "fps": 30,
        "voice": "voice.wav",
        "timing": "timing.json",
        "voice_start": 0,
        "tail": 1.0,
        "music": {"file": "bed.wav", "gain": 1.1},
        "sounds": "none",
        "style": "sheep",
        "world": {},
        "cast": {},
        "beats": [{"at": "start", "title": "The sheep that would not jump"}],
        "camera": [{"at": "start", "view": {"at": "center", "zoom": 1.0}}],
        "elements": [
            {"id": "fold", "kind": "fold", "at": "start", "until": "end"},
            {
                "id": "end",
                "kind": "caption",
                "at": {"word": "open", "off": -3, "nth": 0},
                "until": "end",
                "text": "Open moody.tools",
                "size": 130,
                "screen": [0.46, 0.22],
                "arrive": "fade",
            },
        ],
    }


(HERE / "scene.json").write_text(json.dumps(scene(), indent=1))
