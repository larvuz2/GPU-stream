"""Lays V143's photos over one another in the real PhotoCraft through its control channel: `python3 cut.py <folder>`.

The folder holds `p0.png` to `p36.png` (as `render.ts photo` wrote them) and `token`, the control channel's token.
PhotoCraft must be listening on 127.0.0.1:7878 with that token and with the folder as its automation root. The first
36 photos become layers of one document, saved as `normal.png`; all but the lowest are then set to the blend mode
Lighten in one command and saved as `all.png`; before that the window is saved as `ui.png`. The photo of the teeth is laid on top in
Lighten and saved as `teeth.png`.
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
    """Stack the photos, set Lighten, and save the pictures the film uses."""
    def run(command: str, **params: object) -> dict:
        return call(folder, "engine.execute", {"command": command, "params": params})

    def lay(index: int) -> None:
        call(folder, "app.open", {"path": str(folder / f"p{index}.png")})
        run("layer.copyToDocument", document=0)
        run("document.activate", document=0)

    def save(name: str) -> None:
        call(folder, "app.save", {"path": str(folder / f"{name}.png")})

    def ids() -> list[int]:
        return [layer["id"] for layer in run("layer.list", flat=True)["layers"]]

    call(folder, "app.open", {"path": str(folder / "p0.png")})
    for index in range(1, 36):
        lay(index)
    save("normal")
    call(folder, "ui.set", {"fit": True})
    # the note that PhotoCraft fell back to the CPU covers the document: its "Keep Using CPU" button is pressed
    subprocess.run(["xdotool", "mousemove", "1343", "1164", "sleep", "0.3", "mousedown", "1", "sleep", "0.2", "mouseup", "1"], check=True)
    time.sleep(12)  # the notes of the saves leave the window
    call(folder, "ui.screenshot", {"path": str(folder / "ui.png")})
    run("layer.setProps", layers=ids()[:-1], blend="Lighten")
    save("all")
    lay(36)
    run("layer.setProps", layers=ids()[:1], blend="Lighten")
    save("teeth")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
