"""Compares V130's two pictures in the real PhotoCraft through its control channel: `python3 cut.py <folder>`.

The folder holds `evening.png` and `morning.png` (as `render.ts flat` wrote them), `times.json` (the slide's
start offset and number of steps) and `token`, the control channel's token. PhotoCraft must be listening on
127.0.0.1:7878 with that token and with the folder as its automation root. The morning's picture becomes a layer
over the evening's, in the blend mode Difference, and is moved into register step by step: each step's composite
is saved as `d0.png` onward, so every frame of the slide is PhotoCraft's own. The window is saved as `layers.png`.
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
    """Set the morning over the evening as a difference, slide it into register, and save every step."""
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    times = json.loads((folder / "times.json").read_text())
    dx, dy, steps = times["dx"], times["dy"], times["steps"]
    call(folder, "app.open", {"path": str(folder / "evening.png")})
    call(folder, "app.open", {"path": str(folder / "morning.png")})
    run("layer.copyToDocument", document=0)
    run("document.activate", document=0)
    top = run("layer.list", flat=True)["activeLayer"]
    run("layer.setProps", layer=top, name="morning", blend="Difference")
    at = (0, 0)
    for i in range(steps):
        left = 1 - i / (steps - 1)
        to = (round(dx * left), round(dy * left))
        run("layer.translate", layer=top, dx=to[0] - at[0], dy=to[1] - at[1])
        at = to
        call(folder, "app.save", {"path": str(folder / f"d{i}.png")})
    call(folder, "ui.set", {"fit": True})
    # Where Mesa renders, a note that PhotoCraft fell back to the CPU covers the document: its "Keep Using CPU"
    # button is pressed, at its place in the window the screen of `render.sh` centers.
    subprocess.run(["xdotool", "mousemove", "1343", "1164", "sleep", "0.3", "mousedown", "1", "sleep", "0.2", "mouseup", "1"], check=True)
    time.sleep(12)  # the notes of the saves leave the window
    shot = call(folder, "ui.screenshot", {"path": str(folder / "layers.png")})
    print(run("layer.list", flat=True), shot)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
