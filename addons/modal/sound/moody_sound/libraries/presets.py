# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A plug-in's whole state as a `.vstpreset`, the file every VST3 host loads, and as a track preset of SoundCraft.

Each synth keeps its patches in a file of its own kind. All of them come to
the same thing, the plug-in's component state, and a VST3 preset is that state
behind a header that names the plug-in:

- Surge XT's `.fxp` holds the state itself behind a 60-byte header.
- OB-Xf's `.fxp` holds its settings as XML, which its state wraps once more.
- Cardinal takes a `.vcv` patch, packed or plain, as text in its state.
- sfizz's state begins with the path of the SFZ file, and holds the controllers
  that are not where the file starts them. The ones the file does start
  (`set_cc1=64`) are written there all the same: sfizz takes the file's own
  values in at a moment of its own, and a note before it is played with them
  at 0.

SoundCraft stores a plug-in's state as base64: a CLAP plug-in's as it is, and
a VST3 plug-in's in a container of its own, `SCV3`, then the component's state
and the controller's, each behind its length. sfizz is its CLAP plug-in there:
as a VST3 one it stays silent in SoundCraft, and both keep the same state.

That text goes into a track preset (`track`). SoundCraft also has a command
that stores a state, `mix.insert_state`, but a plug-in that is already running
does not take it in: the next bounce reads the old sound back out of the
plug-in. A track preset loaded on a track without the plug-in starts it with
the state.
"""

from __future__ import annotations

import base64
import json
import re
import struct
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

SURGE = "ABCDEF019182FAEB566D624153675854"
CARDINAL = "2046504473616C63536E436400000000"
SFIZZ = "E8FAB71815ED46E38B5983101E12993F"
SFIZZ_CLAP = "tools.sfz.sfizz"
OBXF = "ABCDEF019182FAEB535354784F425846"
HEAD = 48
"""The length of a preset file's header."""


def preset(class_id: str, state: bytes) -> bytes:
    """A `.vstpreset` that holds one component state."""
    head = b"VST3" + struct.pack("<i", 1) + class_id.encode("ascii") + struct.pack("<q", HEAD + len(state))
    return head + state + b"List" + struct.pack("<i", 1) + b"Comp" + struct.pack("<qq", HEAD, len(state))


def parts(data: bytes) -> tuple[str, bytes, bytes]:
    """A preset's plug-in, its component state, and its controller state, which is empty where the file has none.

    Raises:
        ValueError: It is not a VST3 preset.
    """
    if data[:4] != b"VST3":
        raise ValueError("it is not a VST3 preset")
    (at,) = struct.unpack("<q", data[40:48])
    if data[at : at + 4] != b"List":
        raise ValueError("it is cut short")
    (count,) = struct.unpack("<i", data[at + 4 : at + 8])
    found = {}
    for entry in range(count):
        row = data[at + 8 + 20 * entry : at + 28 + 20 * entry]
        start, size = struct.unpack("<qq", row[4:])
        found[row[:4]] = data[start : start + size]
    return data[8:40].decode("ascii"), found.get(b"Comp", b""), found.get(b"Cont", b"")


def soundcraft(data: bytes) -> tuple[str, str]:
    """SoundCraft's name for a preset's plug-in, and its state as SoundCraft's files hold it."""
    class_id, component, controller = parts(data)
    if class_id == SFIZZ:
        return f"clap:{SFIZZ_CLAP}", base64.b64encode(component).decode("ascii")
    packed = b"SCV3" + b"".join(struct.pack("<I", len(part)) + part for part in (component, controller))
    return f"vst3:{class_id}", base64.b64encode(packed).decode("ascii")


def track(name: str, data: bytes, instrument: bool) -> str:
    """A track preset of SoundCraft that has a preset's plug-in, as the instrument or in the first insert."""
    plugin, state = soundcraft(data)
    slot = {"plugin": plugin, "params": {}, "bypass": False, "active": True, "preset": name, "state": state}
    mixer: dict[str, Any] = {"volume_db": 0.0, "trim_db": 0.0, "pan": [-1.0, 1.0], "surround": None, "input": "None", "output": "Main", "vca": None}
    mixer |= {"mute": False, "solo": False, "solo_safe": False, "phase_invert": False, "automation_mode": "Read"}
    mixer |= {"inserts": [None if instrument else slot, *[None] * 9], "sends": [None] * 10}
    whole = {"format": "soundcraft-track-preset", "version": 1, "name": name, "kind": "instrument" if instrument else "audio", "width": "Stereo"}
    whole |= {"color": [86, 132, 214], "comments": "", "elastic": None, "instrument": slot if instrument else None, "mixer": mixer}
    return json.dumps(whole)


def _chunk(path: Path) -> bytes:
    """What an `.fxp` file holds behind its header."""
    data = path.read_bytes()
    if data[:4] != b"CcnK" or data[8:12] != b"FPCh":
        raise ValueError(f"{path.name} is not a patch file")
    (size,) = struct.unpack(">i", data[56:60])
    return data[60 : 60 + size]


def surge(path: Path) -> bytes:
    """The preset of a Surge XT patch."""
    return preset(SURGE, _chunk(path))


def _xml(text: str) -> bytes:
    """XML behind the header a JUCE plug-in writes before it."""
    body = text.encode()
    return b"VC2!" + struct.pack("<I", len(body)) + body + b"\0"


def obxf(path: Path) -> bytes:
    """The preset of an OB-Xf patch: its settings, as the one program of a state."""
    chunk = _chunk(path)
    (size,) = struct.unpack("<I", chunk[4:8])
    settings = dict(ElementTree.fromstring(chunk[8 : 8 + size].decode().rstrip("\0")).attrib)
    whole = ElementTree.Element("OB-Xf", {"ob-xf_version": settings.pop("ob-xf_version", "2025-12-13"), "single-program-format": "1"})
    ElementTree.SubElement(whole, "program", settings)
    return preset(OBXF, _xml('<?xml version="1.0" encoding="UTF-8"?> ' + ElementTree.tostring(whole, encoding="unicode")))


def cardinal(path: Path) -> bytes:
    """The preset of a Cardinal patch."""
    patch = base64.b64encode(path.read_bytes())
    words = (b"__dpf_state_begin__", b"comment", b"", b"patch", patch, b"screenshot", b"", b"windowSize", b"", b"__dpf_state_end__")
    return preset(CARDINAL, b"".join(word + b"\0" for word in (*words, b"__dpf_parameters_begin__", b"__dpf_parameters_end__")) + b"\xfe")


def sfizz(path: Path) -> bytes:
    """The preset that has sfizz open an SFZ file, with sfizz's own defaults and its better resampling where it renders offline."""
    text = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf-8", errors="replace"))
    starts = {int(number): float(value) / (1 if fine else 127) for fine, number, value in re.findall(r"\bset_(hd)?cc(\d+)=([\d.]+)", text)}
    controllers = struct.pack("<I", len(starts)) + b"".join(struct.pack("<Hf", number, value) for number, value in starts.items())
    name = str(path.resolve()).encode() + b"\0"
    nothing = struct.pack("<i", 1) + b"\0"
    state = struct.pack("<Qi", 6, len(name)) + name + struct.pack("<fiii", 0.0, 64, 0, 8192) + nothing
    state += struct.pack("<iffiiiihi", 60, 440.0, 0.0, 2, 1, 10, 3, 0, -1) + controllers + nothing + struct.pack("<hhff", 0, 1, 0.0, 0.0)
    return preset(SFIZZ, state)


def of_file(path: Path) -> bytes:
    """The preset of a patch in any of these kinds, or of a `.vstpreset`.

    Raises:
        ValueError: It is of no kind that is known.
    """
    kind = path.suffix.lower()
    if kind == ".vstpreset":
        data = path.read_bytes()
        parts(data)
        return data
    if kind == ".fxp":
        return obxf(path) if path.read_bytes()[16:20] == b"OBXf" else surge(path)
    if kind == ".vcv":
        return cardinal(path)
    if kind == ".sfz":
        return sfizz(path)
    raise ValueError(f"{path.name} is no patch; these are: .vstpreset, .fxp (Surge XT, OB-Xf), .vcv (Cardinal), .sfz")
