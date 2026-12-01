# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Nuke's side of a Selkies session on Modal, run as Nuke's interface starts (`NUKE_PATH`).

A script with a name is auto-saved beside itself, which is in the workspace when
the script is, so its auto-save outlives the Sandbox with it. One that was never
saved is auto-saved into Nuke's temporary directory, which is the Sandbox's own
disk; this points that one at the workspace too, so the work of a session that
ended before its script was ever saved is there for the next. Where a Nuke
release names the preference differently, nothing is changed.

It saves the open script as the session ends, when `selkies-modal-keep` asks
through a request file (`KEEP_REQUEST`), since nothing outside Nuke can: a
script with a name is saved to it, and one that never had a name, if it holds
any change, into the project folder under the time. The script it saved is
recorded in the project folder (`.moody/nuke.json`), which is the one the next
session opens (`nuke/autostart`). The request is answered beside it (`.done`),
`ok` and the script's path, or `failed` and why. A watcher thread waits for it,
and the saving runs on Nuke's main thread, the only one its interface may be
called from.

This is Python because Nuke's scripting interface is.
"""

import json
import os
import subprocess
import threading
import time

import nuke

KEEP_REQUEST = "/tmp/selkies-modal/nuke-keep"


def keep_untitled_autosaves() -> None:
    """Have a script that has no name yet auto-save into the workspace."""
    preferences = nuke.toNode("preferences")
    knob = preferences.knob("AutoSaveName") if preferences is not None else None
    if knob is None:
        return
    folder = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], ".nuke-autosave")
    os.makedirs(folder, exist_ok=True)
    knob.setValue("[firstof [value root.name] %s/untitled].autosave" % folder)


# A preference this cannot set must not stop Nuke's start
def project_folder() -> str:
    """The session's project folder (`selkies-modal-project`)."""
    return subprocess.run(["selkies-modal-project"], capture_output=True, text=True, check=True).stdout.strip()


def keep_script() -> str:
    """Save the open script and record it for the next session; returns its path, or nothing for an empty untitled one."""
    root = nuke.root()
    folder = project_folder()
    if root.name() in ("", "Root"):
        if not root.modified():
            return ""
        path = os.path.join(folder, time.strftime("untitled-%Y%m%d-%H%M%S.nk"))
        nuke.scriptSaveAs(path, overwrite=1)
    else:
        path = root.name()
        if root.modified():
            nuke.scriptSave()
    record = os.path.join(folder, ".moody", "nuke.json")
    os.makedirs(os.path.dirname(record), exist_ok=True)
    with open(record, "w", encoding="utf-8") as kept:
        json.dump({"script": path}, kept)
    return path


def answer_keep_requests() -> None:
    """Wait for `selkies-modal-keep` to ask, then save on the main thread and answer beside the request."""
    while True:
        if os.path.exists(KEEP_REQUEST):
            os.remove(KEEP_REQUEST)
            try:
                answer = "ok " + nuke.executeInMainThreadWithResult(keep_script)
            except Exception as error:  # the session is ending; whatever went wrong is said, not raised
                answer = f"failed {error}"
            with open(KEEP_REQUEST + ".done", "w", encoding="utf-8") as done:
                done.write(answer + "\n")
        time.sleep(0.5)


threading.Thread(target=answer_keep_requests, name="selkies-modal-keep", daemon=True).start()

try:
    keep_untitled_autosaves()
except Exception as error:
    print("selkies-modal: untitled scripts auto-save where Nuke puts them:", error)
