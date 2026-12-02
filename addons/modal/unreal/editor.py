# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Runs Python in the Unreal Editor that is open on this machine, for the session's commands.

The editor's Remote Control API (`PUT /remote/object/call`, port 30010, loopback
only) calls `ExecutePythonCommandEx` on the class default object of Unreal's
Python script library, as the Blender bridge does (`send_to_unreal.py`, whose
docblock says what the editor needs for it and why the address stays on this
machine). The reply carries what the command printed (`LogOutput`) and, where it
raised, its traceback (`CommandResult`). `selkies-modal-unreal-python` and
`selkies-modal-unreal-render` (`python.py`, `render.py`) both call the editor
through `run`; the bridge keeps its own copy, since it runs inside Blender's
Python as an add-on, where this module is not on its path.

A call the editor does not answer is said by what the editor is doing, read
from its job and its log without asking it (`readiness.activity`): busy
building textures, meshes, or shaders and moving; silent, a long call, a
dialog, or a hang; crashed, with the fatal line; or not open. The call gives up
waiting after `CALL_SECONDS`, so the agent gets an answer it can act on before
its own 300 s limit on one command cuts the command off. Giving up cancels
nothing: closing the socket does not reach the editor, so a call it took keeps
running in it, and one queued behind a busy game thread runs once that thread
is free. A call that timed out says so, and that it must not be sent again,
since a second would run the script twice.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

import readiness

ENDPOINT = os.environ.get("MOODY_UNREAL_REMOTE_CONTROL", "http://127.0.0.1:30010").rstrip("/")
PYTHON_LIBRARY = "/Script/PythonScriptPlugin.Default__PythonScriptLibrary"
# How long a call waits for the editor's answer: an answer the agent can act on before its 300 s limit on one command
CALL_SECONDS = 240


class EditorError(Exception):
    """A command the editor did not run, or that raised there, with what to do about it."""


@dataclass
class Ran:
    """What a command did in the editor: what it printed, line by line, and its traceback where it raised."""

    lines: list[str]
    traceback: str
    ok: bool


def run(command: str) -> Ran:
    """Run Python source in the open editor and return what it printed.

    Raises:
        EditorError: the editor refused the call, did not take it, or has not finished it within `CALL_SECONDS`, with what it
            is doing (busy, silent, crashed, not open).
    """
    body = {
        "objectPath": PYTHON_LIBRARY,
        "functionName": "ExecutePythonCommandEx",
        "parameters": {"PythonCommand": command},
        "generateTransaction": False,
    }
    request = urllib.request.Request(
        f"{ENDPOINT}/remote/object/call", data=json.dumps(body).encode(), method="PUT", headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=CALL_SECONDS) as response:
            reply = json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        raise EditorError(f"The Unreal Editor refused the call ({error.code}): {error.read().decode(errors='replace')[:300]}") from None
    except (urllib.error.URLError, ConnectionError, TimeoutError) as error:
        doing = readiness.activity()
        if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
            raise EditorError(
                f"The Unreal Editor has not finished this call within {CALL_SECONDS:g} s. A call it took keeps running in it, and "
                "one it has not taken yet stays queued until it is free, so do not send it again; "
                f"selkies-modal-unreal-mcp status says what the editor is doing. {doing['sentence']}"
            ) from None
        if doing["activity"] != "not_open":
            raise EditorError(f"The Unreal Editor did not take the call ({getattr(error, 'reason', error)}). {doing['sentence']}") from None
        raise EditorError(
            f"The Unreal Editor is not open, or its Remote Control does not answer ({getattr(error, 'reason', error)}). "
            "Open the project first (selkies-modal-unreal-open)."
        ) from None
    lines = [str(entry.get("Output", "")) for entry in reply.get("LogOutput") or [] if isinstance(entry, dict)]
    return Ran(lines, str(reply.get("CommandResult") or "").strip(), reply.get("ReturnValue") is True)


def answers(seconds: float = 10.0) -> bool:
    """Whether the editor runs a trivial command within `seconds`: `False` while a modal dialog holds it, or when it is not open.

    A dialog (Play In Editor's about Blueprint errors among them) runs a loop of its own in which the
    editor takes no Remote Control call, so a render waiting behind one is told apart from a slow one.
    """
    body = {
        "objectPath": PYTHON_LIBRARY,
        "functionName": "ExecutePythonCommandEx",
        "parameters": {"PythonCommand": "pass"},
        "generateTransaction": False,
    }
    request = urllib.request.Request(
        f"{ENDPOINT}/remote/object/call", data=json.dumps(body).encode(), method="PUT", headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=seconds) as response:
            response.read()
        return True
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return False
