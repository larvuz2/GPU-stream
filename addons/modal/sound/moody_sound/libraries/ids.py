# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The numbers a VST3 plug-in's parameters have, which SoundCraft knows them by.

SoundCraft sets and automates a hosted plug-in's parameter by its number and in
the plug-in's plain values, names neither, and takes an automation point for a
number that does not exist. Pedalboard shows a parameter's name alone, so the
numbers are asked of the plug-in's own controller, through the C interface of
VST3: every object is a pointer to a table of functions, of which the ones used
here are named by their places.
"""

from __future__ import annotations

import ctypes
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

COMPONENT = uuid.UUID("E831FF31-F2D5-4301-928E-BBEE25697802").bytes
CONTROLLER = uuid.UUID("DCD7BBE3-7742-448D-A874-AACC979C759E").bytes
CONNECTED = uuid.UUID("70A4156F-6E6E-4026-9891-48BFAA60D8D1").bytes
APPLICATION = uuid.UUID("58E595CC-DB2D-4969-8B6A-AF8C36A664E5").bytes
ASK, CONNECT, DISCONNECT = 0, 3, 4
"""Another interface of an object, and a connection point's joining and parting of two."""
COUNT_CLASSES, CLASS, CREATE = 4, 5, 6
"""The factory's."""
INITIALIZE, TERMINATE, CONTROLLER_CLASS = 3, 4, 5
"""The component's, of which the controller has the first two."""
COUNT, INFO, PLAIN = 8, 9, 12
"""The controller's."""


class _Class(ctypes.Structure):
    _fields_ = [("id", ctypes.c_ubyte * 16), ("cardinality", ctypes.c_int32), ("category", ctypes.c_char * 32), ("name", ctypes.c_char * 64)]


class _Info(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_uint32), ("title", ctypes.c_uint16 * 128), ("short", ctypes.c_uint16 * 128), ("units", ctypes.c_uint16 * 128),
        ("steps", ctypes.c_int32), ("default", ctypes.c_double), ("unit", ctypes.c_int32), ("flags", ctypes.c_int32),
    ]  # fmt: skip


def _call(thing: ctypes.c_void_p, place: int, *given: Any, gives: Any = ctypes.c_int32) -> Any:
    """Calls one function of an object's table."""
    table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    return ctypes.CFUNCTYPE(gives, ctypes.c_void_p, *(type(one) for one in given))(table[place])(thing, *given)


def _host() -> tuple[ctypes.c_void_p, list[Any]]:
    """A host that says what it is, and no to all else, and what has to stay alive for it."""

    def asked(this: int, interface: int, out: int) -> int:
        if ctypes.string_at(interface, 16) != APPLICATION:
            return -1
        ctypes.c_void_p.from_address(out).value = this
        return 0

    answer = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(asked)
    no = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(lambda *_: -1)
    one = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)(lambda _: 1)
    table = (ctypes.c_void_p * 5)(*(ctypes.cast(each, ctypes.c_void_p).value for each in (answer, one, one, no, no)))
    thing = ctypes.c_void_p(ctypes.addressof(table))
    return ctypes.c_void_p(ctypes.addressof(thing)), [answer, no, one, table, thing]


def _made(ask: Callable[[ctypes.c_void_p], int]) -> ctypes.c_void_p | None:
    """The object a function writes the address of, where it gives one."""
    found = ctypes.c_void_p()
    return found if ask(ctypes.c_void_p(ctypes.addressof(found))) == 0 and found.value else None


def read(path: str, name: str | None) -> dict[int, tuple[int, float, float]]:
    """Each parameter of a plug-in by its place in the list: its number, and its plain values at both ends.

    `name` chooses among several plug-ins in one file. It is empty where the
    plug-in has no controller to ask.
    """
    library = ctypes.CDLL(str(next(Path(path).glob("Contents/*-linux/*.so"))))
    library.ModuleEntry(ctypes.c_void_p(library._handle))
    library.GetPluginFactory.restype = ctypes.c_void_p
    factory, (host, _alive) = ctypes.c_void_p(library.GetPluginFactory()), _host()

    def create(made: bytes, interface: bytes) -> ctypes.c_void_p | None:
        return _made(lambda out: _call(factory, CREATE, ctypes.c_char_p(made), ctypes.c_char_p(interface), out))

    for number in range(_call(factory, COUNT_CLASSES)):
        known = _Class()
        _call(factory, CLASS, ctypes.c_int32(number), ctypes.c_void_p(ctypes.addressof(known)))
        if known.category != b"Audio Module Class" or name and known.name.decode() != name:
            continue
        component = create(bytes(known.id), COMPONENT)
        if component is None or _call(component, INITIALIZE, host) != 0:
            return {}
        ends, parts = [], [component]
        controller = _made(lambda out, of=component: _call(of, ASK, ctypes.c_char_p(CONTROLLER), out))
        if controller is None:
            other = (ctypes.c_ubyte * 16)()
            _call(component, CONTROLLER_CLASS, ctypes.c_void_p(ctypes.addressof(other)))
            controller = create(bytes(other), CONTROLLER)
            if controller is None or _call(controller, INITIALIZE, host) != 0:
                return {}
            parts.append(controller)
            ends = [_made(lambda out, of=side: _call(of, ASK, ctypes.c_char_p(CONNECTED), out)) for side in (component, controller)]
            if all(ends):
                _call(ends[0], CONNECT, ends[1])
                _call(ends[1], CONNECT, ends[0])
        found = {}
        for place in range(_call(controller, COUNT)):
            info = _Info()
            _call(controller, INFO, ctypes.c_int32(place), ctypes.c_void_p(ctypes.addressof(info)))
            low, high = (_call(controller, PLAIN, ctypes.c_uint32(info.id), ctypes.c_double(end), gives=ctypes.c_double) for end in (0, 1))
            found[place] = (info.id, low, high)
        if ends and all(ends):
            _call(ends[0], DISCONNECT, ends[1])
            _call(ends[1], DISCONNECT, ends[0])
        for part in reversed(parts):
            _call(part, TERMINATE)
        return found
    return {}
