"""Cuts V99's picture in the real PhotoCraft through its control channel: `python3 cut.py <folder>`.

The folder holds `flat.png` (the drawing), `ridge.json` (the peak's outline, as `render.ts flat` wrote it) and
`token`, the control channel's token. PhotoCraft must be listening on 127.0.0.1:7878 with that token and with the
folder as its automation root. The front copy's sky is taken by PhotoCraft's own sky selection, grown by two plain
selections where that stops short: the dark top, and the far ranges beside the peak. The word goes between the two
copies. It writes `mask.png` (the front copy alone), `behind.png` (all three layers), and `layers.png`, the window.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path


def call(folder: Path, method: str, params: dict | None = None) -> dict:
    """Send one request on a connection that first proves both sides hold the token."""
    token = (folder / "token").read_text().strip().encode()
    with socket.create_connection(("127.0.0.1", 7878), timeout=90) as link:
        stream = link.makefile("rw")

        def send(name: str, values: dict) -> dict:
            stream.write(json.dumps({"id": 1, "method": name, "params": values}) + "\n")
            stream.flush()
            return json.loads(stream.readline())

        nonce = os.urandom(32).hex()
        server = send("auth.challenge", {"clientNonce": nonce})["result"]["serverNonce"]
        proof = hmac.new(token, f"photocraft-control-v1 client\n{nonce}\n{server}".encode(), hashlib.sha256).hexdigest()
        send("auth", {"proof": proof})
        reply = send(method, params or {})
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def main(folder: Path) -> None:
    """Open the drawing, cut its front copy, set the word between, and save the pictures the film uses."""
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    def layers() -> list[dict]:
        return run("layer.list", flat=True)["layers"]

    ridge = json.loads((folder / "ridge.json").read_text())
    crag = next(i for i, point in enumerate(ridge) if point == [590, 1048])
    call(folder, "app.open", {"path": str(folder / "flat.png")})
    base = layers()[-1]["id"]
    run("layer.duplicate", layer=base, name="Mountain and ibex")
    front = run("layer.list", flat=True)["activeLayer"]
    run("select.sky", threshold=50, softness=10)
    run("select.rect", x=0, y=0, width=1080, height=420, mode="add")
    run("select.lasso", points=[[0, 380], *([x, y - 2] for x, y in ridge if x <= 350), [0, 1330]], mode="add", polygonal=True)
    run("select.lasso", points=[[1080, 900], [900, 1040], *([x, y - 2] for x, y in ridge[crag + 2:] if x >= 880), [1080, 1290]],
        mode="add", polygonal=True)
    run("select.inverse")
    run("layer.layerMask.revealSelection", layer=front)
    run("layer.setProps", layer=base, visible=False)
    call(folder, "app.save", {"path": str(folder / "mask.png")})
    run("layer.setProps", layer=base, visible=True)
    run("layer.select", layer=base)
    run("type.create", x=520, y=890, text="SNOW", name="SNOW", align="center", font="Archivo Black", size=262,
        color="#f0503a")
    run("edit.transform", scaleX=100, scaleY=165)
    call(folder, "app.save", {"path": str(folder / "behind.png")})
    call(folder, "ui.set", {"fit": True})
    # Where Mesa renders, a note that PhotoCraft fell back to the CPU covers the document: its "Keep Using CPU"
    # button is pressed, at its place in the window the screen of `render.sh` centers. A press elsewhere lands on
    # the empty canvas.
    subprocess.run(["xdotool", "mousemove", "1343", "1164", "sleep", "0.3", "mousedown", "1", "sleep", "0.2", "mouseup", "1"], check=True)
    time.sleep(12)  # the notes of the two saves leave the window
    shot = call(folder, "ui.screenshot", {"path": str(folder / "layers.png")})
    print(layers(), shot)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
