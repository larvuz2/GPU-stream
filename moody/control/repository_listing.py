# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What `github_save` would save from a path of a project's folder, listed on the workspace itself.

The control plane sends this file's source to the workspace and runs it there
(`python3 -c`, with the project's folder and the path inside it), since only
that machine can say where a link leads and what a file holds without the file
being carried off it. It needs the standard library alone and imports nothing
of Moody's.

It prints one line, `MARK` and a JSON object:

- `{"missing": true}` where nothing is at the path.
- `outside`: paths that lead out of the project's folder once their links are
  resolved, the path asked for among them. The caller saves nothing then.
- `refused`: files that look like credentials, by name (`held_back`), the
  name a link points at among them, or by holding a private key's body.
- `over`: past a limit, how many files and bytes there are and the largest of
  them, with nothing hashed.
- `files`: `[relative path, size, git blob SHA-1, executable]` of each file
  when nothing above applies, and `single` where the path is one file, whose
  relative path is then empty. `left` names what is in the folder and is not
  saved: a link to a folder, a socket, a name that is not UTF-8.

`.git` is never entered, nor is a link into one followed. A link to a file
inside the folder is saved as the file it points at.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys

MARK = "moody-listing:"
MAX_FILES = 1000
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024
# The walk stops here, so a folder of a million files costs no more than this many looks
WALK_FILES = 20 * MAX_FILES
# The most names each list of the answer carries
NAMES = 20
HELD_BACK_NAMES = frozenset({
    ".netrc", ".npmrc", ".pypirc", ".git-credentials", ".dev.vars", "credentials", "credentials.json",
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519",
})
HELD_BACK_ENDINGS = (".env", ".pem", ".key", ".p12", ".pfx", ".keystore", ".jks")
HELD_BACK_FOLDERS = frozenset({".ssh", ".aws", ".gnupg"})
# The head and the start of a body, so code that only names the header is not a key
PRIVATE_KEY = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\r?\n|\\n)[A-Za-z0-9+/]{40}")


def held_back(path: str) -> bool:
    """Whether a path, relative to the project's folder, is named the way a credential is.

    An `.env` file's `.example`, `.sample`, or `.template` copy is not one.
    """
    *folders, name = path.lower().split("/")
    if HELD_BACK_FOLDERS.intersection(folders):
        return True
    if name.startswith(".env."):
        return not name.endswith((".example", ".sample", ".template"))
    return name in HELD_BACK_NAMES or name.endswith(HELD_BACK_ENDINGS) or (name.startswith("service-account") and name.endswith(".json"))


def blob(path: str, size: int) -> tuple[str, bool]:
    """A file's git blob SHA-1, read a piece at a time, and whether its start holds a private key."""
    digest = hashlib.sha1(b"blob %d\0" % size, usedforsecurity=False)
    key = False
    with open(path, "rb") as file:
        first = True
        while piece := file.read(1 << 20):
            if first:
                key = PRIVATE_KEY.search(piece) is not None
                first = False
            digest.update(piece)
    return digest.hexdigest(), key


def listing(folder: str, inside: str) -> dict:
    """The answer for the path `inside` of the project's `folder` (the module docblock)."""
    root = os.path.realpath(folder)
    given = os.path.join(root, inside) if inside else root
    if not os.path.exists(given):
        return {"missing": True}
    top = os.path.realpath(given)

    def within(real: str) -> bool:
        return real == root or real.startswith(root + os.sep)

    def of_git(real: str) -> bool:
        return ".git" in os.path.relpath(real, root).split(os.sep)

    def shown(path: str) -> str:
        return os.path.relpath(path, root).encode("utf-8", "replace").decode()

    if not within(top) or of_git(top):
        return {"outside": [inside or "."]}
    found: list[tuple[str, str, int, bool]] = []
    outside: list[str] = []
    refused: list[str] = []
    left: list[str] = []
    single = os.path.isfile(top)

    def look(path: str, relative: str) -> None:
        real = os.path.realpath(path)
        if not within(real):
            outside.append(shown(path))
            return
        try:
            relative.encode()
            about = os.stat(real)
        except (OSError, UnicodeError):
            left.append(shown(path))
            return
        if not stat.S_ISREG(about.st_mode) or of_git(real):
            left.append(shown(path))
        elif held_back(shown(path)) or held_back(shown(real)):
            refused.append(shown(path))
        else:
            found.append((relative, real, about.st_size, bool(about.st_mode & 0o100)))

    if single:
        look(given, "")
    else:
        for where, folders, files in os.walk(top):
            for name in list(folders):
                path = os.path.join(where, name)
                if name == ".git":
                    folders.remove(name)
                elif os.path.islink(path):
                    (left if within(os.path.realpath(path)) else outside).append(shown(path))
            folders.sort()
            for name in sorted(files):
                if name != ".git":
                    path = os.path.join(where, name)
                    look(path, os.path.relpath(path, top))
            if len(found) > WALK_FILES:
                break
    if outside:
        return {"outside": outside[:NAMES]}
    if refused:
        return {"refused": refused[:NAMES]}
    total = sum(size for _, _, size, _ in found)
    if len(found) > MAX_FILES or total > MAX_TOTAL_BYTES or any(size > MAX_FILE_BYTES for _, _, size, _ in found):
        largest = sorted(found, key=lambda entry: -entry[2])[:5]
        return {"over": {"files": len(found), "bytes": total, "largest": [[shown(real), size] for _, real, size, _ in largest]}}
    files_listed = []
    for relative, real, size, executable in found:
        sha, key = blob(real, size)
        if key:
            refused.append(shown(real))
        files_listed.append([relative, size, sha, executable])
    if refused:
        return {"refused": refused[:NAMES]}
    return {"single": single, "files": files_listed, "left": left[:NAMES]}


if __name__ == "__main__":
    print(MARK + json.dumps(listing(sys.argv[1], sys.argv[2])))
