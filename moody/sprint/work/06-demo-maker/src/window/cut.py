# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cuts V91 in the real FilmCraft through its control channel: `python3 cut.py <folder>`.

The folder holds the clips `draw.ts` made and `token`, the control channel's token. FilmCraft must be listening on
127.0.0.1:47821 with that token. The film's three pairs and the closing face are one sequence, exported by FilmCraft
itself as `cut.mp4`. A second sequence, face, picture, face, has its middle taken out and another put in, and its
Timeline and Program panels are photographed after each step (`ui<n>-<panel>.png`).

Every face in the film is the same stretch of the same clip, from `FACE_IN` for `FACE` seconds, which is what makes
the three faces equal frame for frame.
"""

from __future__ import annotations

import base64
import json
import socket
import sys
import time
from pathlib import Path

OBJECT, FACE, FACE_IN, LAST = 1.6, 2.4, 0.4, 3.0
"""Seconds of an object's shot, of the face that answers it, where that face starts in its clip, and of the last shot."""


def call(folder: Path, method: str, params: dict | None = None) -> dict:
    """Send one request and return its result; raise when FilmCraft refuses it."""
    token = (folder / "token").read_text().strip()
    with socket.create_connection(("127.0.0.1", 47821), timeout=90) as link:
        link.sendall((json.dumps({"id": 1, "method": method, "params": params or {}, "token": token}) + "\n").encode())
        reply = json.loads(link.makefile().readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def main(folder: Path) -> None:
    """Import the clips, cut both sequences, export the film's cut, and photograph the panels."""
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    names = ("face", "soup", "chair", "dog")
    imported = run("file.import", paths=[str(folder / f"{name}.mp4") for name in names])
    items = dict(zip(names, imported["items"], strict=True))
    items = {name: item["id"] if isinstance(item, dict) else item for name, item in items.items()}

    def place(name: str, at: float, seconds: float, source: float) -> dict:
        return run("timeline.place", item=items[name], track="V1", seconds=at, insert=False, audio=False,
                   sourceIn={"seconds": source}, duration={"seconds": seconds})

    run("file.newSequence", name="one face", width=1080, height=1920, fps=30, video=1, audio=1)
    at = 0.0
    for name in ("soup", "chair", "dog"):
        place(name, at, OBJECT, 0.2)
        place("face", at + OBJECT, FACE, FACE_IN)
        at += OBJECT + FACE
    place("face", at, LAST, FACE_IN + FACE)
    run("file.exportMedia", path=str(folder / "cut.mp4"), format="h264", crf=14, audio=False, wait=False)
    while not all(job["finished"] for job in run("jobs.list")):
        time.sleep(2)

    run("file.newSequence", name="the middle picture", width=1080, height=1920, fps=30, video=1, audio=1)
    place("face", 0, FACE, FACE_IN)
    middle = place("soup", FACE, OBJECT, 0.2)
    place("face", FACE + OBJECT, FACE, FACE_IN)

    def shoot(step: int) -> None:
        run("view.zoomToSequence")
        run("playhead.set", seconds=FACE + 0.9)
        time.sleep(2.5)
        for panel in ("Timeline", "Program"):
            shot = call(folder, "ui.screenshot", {"panel": panel})
            picture = Path(shot["path"]).read_bytes() if "path" in shot else base64.b64decode(shot["pngBase64"])
            (folder / f"ui{step}-{panel}.png").write_bytes(picture)

    shoot(0)
    for step, name in ((1, None), (2, "chair"), (3, None), (4, "dog")):
        if name is None:
            run("timeline.delete", clips=[clip(middle)], ripple=False)
        else:
            middle = place(name, FACE, OBJECT, 0.2)
        shoot(step)


def clip(placed: dict) -> int:
    """The id of the picture clip a placement made."""
    return placed["clips"][0]


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
