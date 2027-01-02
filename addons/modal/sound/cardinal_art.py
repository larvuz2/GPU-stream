# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Takes the pictures out of Cardinal that a paid service may not hand on.

    python3 -I cardinal_art.py clear RESOURCES LICENSES.md
    python3 -I cardinal_art.py check RESOURCES LICENSES.md

Cardinal's modules are GPL, and the pictures on their panels are not: its own
list (`docs/LICENSES.md`, "Artwork / panel licenses") has many under CC BY-NC
or BY-ND, the knobs and jacks of Rack itself among them, and some given to
Cardinal by a letter. `clear` reads that list and leaves only what is under a
license everybody has (`FREE`). Whatever else the list names goes, and so does
a picture it does not name.

A module measures itself on its picture and crashes without one, so a drawing
is replaced by an empty one of ours (`BLANK`), and everything else is deleted.
Cardinal then plays as before and has nothing to show in a window, which is
why it is on the workspace alone, where no window opens it. The patches that
come with it and use a module with such a picture are deleted too.

`check` prints every file that should not be there, and fails if there is one.
"""

from __future__ import annotations

import json
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

BLANK = b'<svg xmlns="http://www.w3.org/2000/svg" width="15" height="380"><path d="M0 0h1v1z" fill="#000" fill-opacity="0"/></svg>\n'
"""A drawing of nothing. Some panels are opened at their first shape, so it has one that is not seen."""
FREE = re.compile(r"(MIT|BSD-3-Clause|(L?GPL|AGPL)-[\d.]+-or-later|CC0-1\.0|CC-BY(-SA)?-[\d.]+(-DE)?|OFL(-1\.1(-RFN|-no-RFN)?)?|UFL-1\.0|Apache-2\.0|WTFPL|EUPL-1\.2|Bitstream-Vera)")
"""The licenses that let anyone hand a file on, for money too."""
CLOSED = re.compile(r"CC-BY-\w*-?N[CD]")
"""The licenses that forbid a use for money, or a change."""
PICTURES = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".afdesign"}
FOLDERS = {"mindmeld": "mindmeldmodular", "e-series": "eseries", "rcm": "rcm-modules", "myth": "myth-modules", "drumkit": "wstd-drums"}
"""The folders that the list calls by another name."""
PLUGINS = {"surgextrack": "surgext", "mindmeld-shapemasterpro": "mindmeldmodular"}
"""The plug-ins that a patch calls by another name than their folder's."""

Rows = list[tuple[str, str, bool]]
"""A pattern of paths, its license, and whether Cardinal uses what it names."""


def rows(listed: str) -> Rows:
    """The list's rows, those of a folder first and the exceptions to them after, as it has them.

    Raises:
        ValueError: The text has no such list.
    """
    _, found, text = listed.partition("## ARTWORK / PANEL LICENSES")
    said = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) < 2 or cells[0] == "Name" or set(cells[0]) <= {"-", ":"}:
            continue
        folder, slash, rest = cells[0].lower().partition("/")
        said.append((f"{FOLDERS.get(folder, folder)}/{(rest if slash else '*').removeprefix('res/')}", cells[1], "Unused in Cardinal" not in "".join(cells[2:])))
    if not found or len(said) < 50:
        raise ValueError("this is not Cardinal's list of licenses")
    return said


def license_of(path: str, said: Rows) -> str:
    """The license of a file by its path in the resources, empty where the list names none."""
    folder, _, rest = path.lower().partition("/")
    plain = f"{folder}/{rest.removeprefix('res/')}"
    return next((name for pattern, name, _ in reversed(said) if fnmatchcase(plain, pattern)), "")


def unwanted(resources: Path, said: Rows) -> list[Path]:
    """Every file that may not be handed on and is still itself, and every patch that plays a module with such a picture."""
    closed = {pattern.partition("/")[0] for pattern, name, used in said if CLOSED.match(name) and pattern.endswith("/*") and used}
    found = []
    for path in sorted(path for path in resources.rglob("*") if path.is_file()):
        inside = path.relative_to(resources).as_posix()
        if path.suffix == ".vcv":
            plugins = {module["plugin"].lower() for module in json.loads(path.read_bytes())["modules"]}
            wanted = not closed & {PLUGINS.get(name, name) for name in plugins}
        elif name := license_of(inside, said):
            wanted = bool(FREE.fullmatch(name))
        else:
            wanted = path.suffix.lower() not in PICTURES
        if not wanted and not (path.suffix.lower() == ".svg" and path.read_bytes() == BLANK):
            found.append(path)
    return found


def main(argv: list[str]) -> int:
    """Clears the resources, or says what of them should not be there."""
    step, resources, listed = argv[0], Path(argv[1]), Path(argv[2])
    found = unwanted(resources, rows(listed.read_text(encoding="utf-8")))
    if step == "clear":
        for path in found:
            if path.suffix.lower() == ".svg":
                path.write_bytes(BLANK)
            else:
                path.unlink()
        print(f"{len(found)} files of Cardinal blanked or deleted")
        return 0
    for path in found:
        print(f"{path}: may not be handed on")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
