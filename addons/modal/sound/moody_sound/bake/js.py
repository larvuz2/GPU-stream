# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A small script a page reads by its frame or its second: HyperFrames, a code film, Remotion, or a canvas.

A `.js` file is a classic script that sets `SoundLanes` on the page, so it
works from `file:` and under any module loader. A `.mjs` or `.ts` file is a
module that exports the same object, which is what Remotion imports.

`SoundLanes.at(second)` gives every lane by name at a second, straight
between two frames and held past the ends; `SoundLanes.frame(n)` the same at
a frame; `SoundLanes.value(name, second)` one of them.
"""

from __future__ import annotations

import json
from pathlib import Path

from moody_sound.bake import Baked, Written
from moody_sound.bake.json import table

ABOUT = "a small script a page reads by frame or second (.js for a page, .mjs or .ts for Remotion)"
ENDING = ".js"
CODE = """%(open)s{
  const track = %(track)s;
  const value = (name, second) => {
    const row = track.values[name];
    if (row === undefined) throw new Error(`There is no lane ${name}: ${Object.keys(track.values).join(", ")}`);
    const at = Math.min(Math.max(second * track.fps, 0), row.length - 1);
    const low = Math.floor(at);
    const next = row[Math.min(low + 1, row.length - 1)];
    return row[low] + (next - row[low]) * (at - low);
  };
  const at = (second) => Object.fromEntries(Object.keys(track.values).map((name) => [name, value(name, second)]));
  const frame = (n) => at(n / track.fps);
  return { ...track, at, frame, value };
}%(close)s
"""
TYPED = (
    "export interface Lanes { fps: number; frames: number; seconds: number; start: number; values: Record<string, number[]>; "
    "hits: Record<string, number[][]>; cues: (string | number)[][]; at(second: number): Record<string, number>; "
    "frame(n: number): Record<string, number>; value(name: string, second: number): number }\n"
)


def write(baked: Baked, out: Path) -> Written:
    """Writes the script, a module where its ending says so."""
    data = json.dumps(table(baked), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    typed, module = out.suffix == ".ts", out.suffix in (".mjs", ".ts")
    code = CODE
    if typed:
        code = code.replace("const track =", "const track: Omit<Lanes, 'at' | 'frame' | 'value'> =").replace("(name, second)", "(name: string, second: number): number", 1)
        code = code.replace("const at = (second)", "const at = (second: number): Record<string, number>").replace("(n) =>", "(n: number): Record<string, number> =>")
    opened = ("export const SoundLanes: Lanes = (() => " if typed else "export const SoundLanes = (() => ") if module else "globalThis.SoundLanes = (() => "
    text = code % {"open": opened, "track": data, "close": ")();"}
    out.write_text((TYPED if typed else "") + text, encoding="utf-8")
    use = f'import {{ SoundLanes }} from "./{out.name}"' if module else f'<script src="{out.name}"></script>'
    first = next(iter(baked.values))
    return [(out, f'{use}, then SoundLanes.at(seconds)["{first}"] in the page\'s own draw at a time')]
