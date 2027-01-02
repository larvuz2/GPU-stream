# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""OSC messages with their seconds, a JSON line each, and a sender that needs nothing installed.

A lane is sent to its place (`--bind scale=/cube/scale`), and else to
`/sound/NAME`, one float, only when it changes. Each kind of hit goes to
`/hit/kick` and so on with its strength, and a cue to `/cue` with its name.
The sender plays the lines over UDP on the machine's monotonic clock, each at
its own second from the start, so a late message never delays the next.
"""

from __future__ import annotations

import json
from pathlib import Path
from shlex import quote

from moody_sound.bake import Baked, Written, said, short, word

ABOUT = "timed OSC messages as JSON lines, and a sender"
ENDING = ".jsonl"
CODE = '''"""Sends %(file)s over OSC, each message at its second.

    python3 %(script)s [HOST:PORT] [--from SECOND]        127.0.0.1:9000 from the start, unless given

Start the sound at the same moment, or run `ffplay -nodisp -autoexit SOUND` beside it.
"""

import json
import pathlib
import socket
import struct
import sys
import time


def packed(text):
    data = text.encode() + b"\\0"
    return data + b"\\0" * (-len(data) %% 4)


def message(address, args):
    tags, body = ",", b""
    for value in args:
        if isinstance(value, str):
            tags, body = tags + "s", body + packed(value)
        else:
            tags, body = tags + "f", body + struct.pack(">f", value)
    return packed(address) + packed(tags) + body


words = sys.argv[1:]
start = float(words.pop(words.index("--from") + 1)) if "--from" in words else 0.0
places = [one for one in words if one != "--from"]
host, _, port = (places[0] if places else "127.0.0.1:9000").rpartition(":")
lines = pathlib.Path(__file__).with_name(%(name)r).read_text(encoding="utf-8").splitlines()
events = [row for row in map(json.loads, lines) if row["at"] >= start]
out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
began = time.monotonic() - start
for row in events:
    wait = began + row["at"] - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    out.sendto(message(row["address"], row["args"]), (host or "127.0.0.1", int(port)))
print(f"sent {len(events)} messages to {host}:{port}")
'''


def write(baked: Baked, out: Path) -> Written:
    """Writes the messages and the sender."""
    rows = []
    for name, row in baked.values.items():
        place = baked.place(name)
        address = place if place.startswith("/") else f"/sound/{word(place)}"
        values = short(row)
        rows += [(frame / baked.fps, address, [value]) for frame, value in enumerate(values) if not frame or value != values[frame - 1]]
    for kind, hits in baked.control.mix.events.items():
        rows += [(at, f"/hit/{kind}", [round(strength, 3)]) for at, strength in baked.inside(hits)]
    rows += [(at, "/cue", [name]) for at, name in baked.cues]
    rows.sort(key=lambda row: row[0])
    out.write_text("".join(json.dumps({"at": round(at, 4), "address": address, "args": args}, ensure_ascii=False) + "\n" for at, address, args in rows), encoding="utf-8")
    sender = out.with_name(f"{out.stem}_send.py")
    sender.write_text(CODE % {"name": out.name, "file": said(out.name), "script": said(sender.name)}, encoding="utf-8")
    return [(out, f"{len(rows)} messages"), (sender, f"python3 {quote(str(sender))} HOST:PORT")]
