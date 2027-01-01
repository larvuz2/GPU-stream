# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Plain arrays, one a lane, with the hits and the cues of the stretch beside them."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from moody_sound.bake import Baked, Written, short

ABOUT = "plain arrays, one value a frame"
ENDING = ".json"


def table(baked: Baked) -> dict[str, Any]:
    """The lanes, the hits, and the cues as plain data, seconds counted from the stretch's start."""
    return {
        "fps": baked.fps,
        "frames": baked.frames,
        "seconds": round(baked.frames / baked.fps, 6),
        "start": baked.start,
        "values": {name: short(row) for name, row in baked.values.items()},
        "hits": {kind: [[round(at, 4), round(strength, 3)] for at, strength in baked.inside(hits)] for kind, hits in baked.control.mix.events.items()},
        "cues": [[round(at, 4), name] for at, name in baked.cues],
    }


def write(baked: Baked, out: Path) -> Written:
    """Writes the arrays."""
    out.write_text(json.dumps(table(baked), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return [(out, "values.NAME[frame]")]
