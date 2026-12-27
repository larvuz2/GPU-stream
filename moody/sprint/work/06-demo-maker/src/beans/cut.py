# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real FilmCraft make the girl's recording a thousand times as fast: `python3 cut.py <folder>`.

The recording is `window.source` of `stage.html`: 5400 seconds, one round of the two shoots, at one frame a
second (`render.ts <folder> source` writes `beans.mp4`). FilmCraft 0.20.1 imports it, places it, and runs
`clip.speedDuration` at 100,000 percent. The export is compared with every frame it should have kept, and the
Timeline panel is photographed before and after into `before.png` and `after.png`, which `stage.html` cuts.

FilmCraft must be listening on 127.0.0.1:47821 with the token in `<folder>/token`.
"""

from __future__ import annotations

import base64
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

SPEED = 100_000


def call(folder: Path, method: str, params: dict | None = None) -> dict:
    """One request on the control channel, and its result."""
    token = (folder / "token").read_text().strip()
    with socket.create_connection(("127.0.0.1", 47821), timeout=600) as link:
        link.sendall((json.dumps({"id": 1, "method": method, "params": params or {}, "token": token}) + "\n").encode())
        reply = json.loads(link.makefile().readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply["result"]


def frames(path: Path) -> np.ndarray:
    """Every frame of a video, at 135 by 105."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=135:105", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 105, 135, 3).astype(int)


def main(folder: Path) -> None:
    """Import, place, photograph, speed up, photograph, export, and compare."""
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    def shoot(name: str) -> None:
        time.sleep(6)
        shot = call(folder, "ui.screenshot", {"panel": "Timeline"})
        data = Path(shot["path"]).read_bytes() if "path" in shot else base64.b64decode(shot["pngBase64"])
        (folder / f"{name}.png").write_bytes(data)

    item = run("file.import", paths=[str(folder / "beans.mp4")])["items"][0]
    item = item["id"] if isinstance(item, dict) else item
    run("file.newSequence", name="beans", width=540, height=420, fps=30, video=1, audio=1)
    placed = run("timeline.place", item=item, track="V1", seconds=0, insert=False, audio=False)
    run("view.zoomToSequence")
    shoot("before")
    print(json.dumps(run("clip.speedDuration", clips=[placed["clips"][0]], speed=SPEED))[:400])
    shoot("after")
    run("file.exportMedia", path=str(folder / "fast.mp4"), format="h264", crf=12, audio=False, wait=False)
    while not all(job["finished"] for job in run("jobs.list")):
        time.sleep(0.5)
    slow, fast = frames(folder / "beans.mp4"), frames(folder / "fast.mp4")
    # A timeline frame is 1/30 s, which at a thousand times as fast is 100/3 seconds of the recording.
    wanted = slow[[min(len(slow) - 1, round(n * 100 / 3)) for n in range(len(fast))]]
    print(f"{len(slow)} seconds became {len(fast) / 30:.2f}; mean difference of 255: {np.abs(fast - wanted).mean():.2f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
