# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V73's frames: V37's table and scene (`scenes/table.py`) full frame, one change for each spoken wish.

    /opt/moody-tools/bin/python film.py <words.json> <frames folder> <worker> <workers>

The changes start on the words of `words.json` (`sound.py`). Only frames in which something moves are
rendered; each of the others is a link to the frame before it, and `post.py` moves the camera over them.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
import bpy  # noqa: E402
import table  # noqa: E402

FPS = table.FPS


def moments(words: dict) -> dict:
    """When each change starts, from the lines' word times."""
    lines = words["lines"]
    return {
        "round": lines[1]["words"][-1][1],
        "evening": lines[2]["words"][1][1],
        "vase": lines[3]["words"][-1][1],
        "spin": lines[4]["words"][0][1],
        "end": words["seconds"],
    }


class Film(table.Table):
    """The table, framed for the whole screen, with the vase on a wish of its own."""

    def __init__(self, at: dict) -> None:
        super().__init__()
        self.at = at
        table.ROUND, table.EVENING = at["round"], at["evening"]
        table.SPIN, table.END = at["spin"], at["spin"] + 3.2
        render = self.scene.render
        render.use_border = False
        render.resolution_x, render.resolution_y = 540, 960
        render.threads_mode, render.threads = "FIXED", 1
        self.scene.cycles.samples = 12
        camera = self.scene.camera
        camera.data.lens, camera.data.shift_y = 54, 0.075

    def pose(self, t: float) -> tuple:
        """Sets the scene to video time `t`; the parts are already in the air at the first frame."""
        flight = t * 1.05 + 0.55 if t < 1.6 else t + 0.63
        state = super().pose(flight if flight < self.at["round"] else max(t, 2.23))
        grow = table.settle((t - self.at["vase"]) / 0.8)
        self.vase.scale = (grow,) * 3
        for obj in [self.vase, *self.vase.children]:
            obj.hide_render = grow <= 0.01
        return (*state[:-2], state[-1], round(grow, 4))


def main() -> None:
    """Renders this worker's share of the moving frames and links the rest."""
    words = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    folder, worker, workers = Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    folder.mkdir(parents=True, exist_ok=True)
    film = Film(moments(words))
    total = round(words["seconds"] * FPS)
    moving, before = [], None
    for n in range(total):
        state = film.pose(n / FPS)
        if state != before:
            moving.append(n)
        before = state
    print("moving frames", len(moving), "of", total, flush=True)
    for n in moving[worker::workers]:
        out = folder / f"f{n:04d}.png"
        if not out.exists():
            film.pose(n / FPS)
            film.scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
