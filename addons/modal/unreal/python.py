#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Runs a Python file in the Unreal Editor that has the project open, and prints what it printed.

    selkies-modal-unreal-python FILE.py

The file runs in the editor's own Python, with Unreal's Python API (`import
unreal`) on the editor's main thread, through its Remote Control API or, where
the project is open in the daemon, Unreal MCP's Python tool (`editor.py`), so what it changes is changed in the open project as if done by
hand: an asset made, a Level Sequence assembled, an actor placed. That is how
the agent builds a sequence from the project's characters, animations, and
cameras before it renders a glimpse of it (`selkies-modal-unreal-render`).
Nothing is saved unless the file saves it.

Exit status: 0 it ran, 1 the editor did not take it (not open, its Remote
Control off, or busy, silent, or crashed, as its log says), 2 it raised, with
its traceback.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path[:0] = ["/usr/local/share/selkies-modal/unreal", str(Path(__file__).resolve().parent)]

from editor import EditorError, run  # noqa: E402


def main() -> int:
    """Run the file and report."""
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".py"):
        print("usage: selkies-modal-unreal-python FILE.py", file=sys.stderr)
        return 1
    path = Path(sys.argv[1]).resolve()
    if not path.is_file():
        print(f"{path} is not a file", file=sys.stderr)
        return 1
    try:
        ran = run(f"import runpy\nrunpy.run_path({str(path)!r}, run_name='__main__')\n")
    except EditorError as error:
        print(error, file=sys.stderr)
        return 1
    for line in ran.lines:
        print(line)
    if not ran.ok:
        print(ran.traceback or "It raised, and the editor gave no traceback.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
