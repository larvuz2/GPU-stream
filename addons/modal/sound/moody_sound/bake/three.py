# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An AnimationClip of three.js as JSON, a track a lane.

A lane's place is a property as three.js binds it: `.scale`, `.position[y]`,
`Lamp.intensity`, `Ball.material.opacity`, `Ball.morphTargetInfluences[0]`.
A whole vector (`.scale`, `.position`, `.rotation`) takes the value in all
three of its parts and a color in its red, green, and blue. Keys are straight
between, and only those a straight line would miss are written.
"""

from __future__ import annotations

import json
from pathlib import Path

from moody_sound.bake import Baked, Written, short, thinned

ABOUT = "a three.js AnimationClip as JSON"
ENDING = ".json"
COMMON = {"scale": ".scale", "opacity": ".material.opacity", "x": ".position[x]", "y": ".position[y]", "z": ".position[z]", "glow": ".material.emissiveIntensity", "intensity": ".intensity"}
"""Places by the plain name of a lane."""


def write(baked: Baked, out: Path) -> Written:
    """Writes the clip."""
    tracks = []
    for name, row in baked.values.items():
        place = COMMON.get(baked.place(name), baked.place(name))
        place = place if "." in place else f".{place}"
        last = place.rpartition(".")[2]
        kind = "vector" if last in ("scale", "position", "rotation") else "color" if last in ("color", "emissive") else "number"
        keys = thinned(row)
        values = short(row[keys])
        if kind != "number":
            values = [value for value in values for _ in range(3)]
        tracks.append({"name": place, "type": kind, "times": [round(frame / baked.fps, 6) for frame in keys], "values": values})
    clip = {"name": baked.control.title or "sound", "duration": round(baked.frames / baked.fps, 6), "tracks": tracks}
    out.write_text(json.dumps(clip, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    use = "mixer.clipAction(THREE.AnimationClip.parse(json)).play(), then mixer.setTime(audio.currentTime)"
    return [(out, f"{', '.join(track['name'] for track in tracks)}: {use}")]
