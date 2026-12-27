# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Has the real PhotoCraft invert the black sheep's meadow, and then once more: `python3 invert.py <folder>`.

The folder holds `token` and `meadow.png`, a picture of black, white, and grays; PhotoCraft 0.23.1 must be listening
on 127.0.0.1:7878 with both (`src/firefly/photocraft.sh` of seat 06 starts it). Writes the picture after each click,
the window before and after, and how far each result is from 255 minus the picture.
"""

import hashlib
import hmac
import json
import os
import socket
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image


def call(folder: Path, method: str, params: dict) -> dict:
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
        words = f"photocraft-control-v1 client\n{nonce}\n{server}".encode()
        send("auth", {"proof": hmac.new(token, words, hashlib.sha256).hexdigest()})
        reply = send(method, params)
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def pixels(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def main(folder: Path) -> None:
    call(folder, "app.open", {"path": str(folder / "meadow.png")})
    call(folder, "ui.set", {"fit": True})
    time.sleep(6)
    call(folder, "ui.screenshot", {"path": str(folder / "window0.png")})
    start = pixels(folder / "meadow.png")
    for click, wanted in ((1, 255 - start), (2, start)):
        call(
            folder,
            "engine.execute",
            {"command": "image.adjustments.invert", "params": {}},
        )
        call(folder, "app.save", {"path": str(folder / f"after{click}.png")})
        off = np.abs(pixels(folder / f"after{click}.png") - wanted)
        print(f"click {click}: largest difference {off.max()} of 255")
        time.sleep(4)
        call(folder, "ui.screenshot", {"path": str(folder / f"window{click}.png")})


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
