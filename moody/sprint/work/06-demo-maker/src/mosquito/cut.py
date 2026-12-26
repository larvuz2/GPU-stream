# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cuts V103's whistle in the real SoundCraft through its control channel: `python3 cut.py <folder>`.

SoundCraft must be listening on 127.0.0.1:7979. The take is imported on one track, its one-band EQ is set to a
notch at the whistle's pitch, and the mix is bounced to `cut.wav`; `eq.png` is SoundCraft's own window after.
The clip's pitch comes from `sing.py`, which made the whistle: SoundCraft was not asked to find it.
"""

from __future__ import annotations

import json
import socket
import sys
import time
from pathlib import Path

from sing import WHINE


def call(method: str, params: dict) -> dict:
    """One request on the control channel, and its result."""
    with socket.create_connection(("127.0.0.1", 7979), timeout=90) as link:
        stream = link.makefile("rw")
        stream.write(json.dumps({"id": 1, "method": method, "params": params}) + "\n")
        stream.flush()
        reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def run(command: str, **params: object) -> dict:
    """Run one engine command."""
    return call("engine.execute", {"command": command, "params": params})


def main(folder: Path) -> None:
    """Import the take, notch it, bounce it, and picture the window."""
    run("session.new", name="Take one")
    run("file.import_audio", path=str(folder / "take.wav"))
    track = run("session.inspect")["tracks"][0]["name"]
    print("track", track)
    run("mix.insert", track=track, plugin="eq_1band", params={"type": 5, "freq": WHINE, "q": 10})
    print(run("file.bounce_mix", path=str(folder / "cut.wav"), bit_depth="32f", dither=False, start=0))
    call("ui.set", {"window": "Mix"})
    time.sleep(3)
    call("ui.click", {"x": 226, "y": 50})  # the first insert's button, which opens the EQ's window
    time.sleep(3)
    call("ui.set", {"window": "Edit"})
    time.sleep(4)
    call("ui.screenshot", {"path": str(folder / "eq.png")})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
