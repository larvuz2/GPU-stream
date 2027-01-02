# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound libraries on Moody's machines: what each is for, when to choose it, what its license asks, where its source is, and how it meets a picture.

    moody-sound libraries              every library, two lines each
    moody-sound libraries surge        one of them in full, with a command to copy
"""

from __future__ import annotations

import argparse
import textwrap

from moody_sound.cli import Wrong

ABOUT = "the sound libraries: what each is for, its license, and how a picture drives it"


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("name", nargs="?", metavar="NAME", help="one library in full")


def run(args: argparse.Namespace) -> int:
    """Prints them, or the one that is named."""
    from moody_sound.libraries import catalog, index, places, sources

    try:
        count: dict[str, int] = {}
        for made in index.everything():
            count[made.library] = count.get(made.library, 0) + 1
    except Wrong:
        count = {}
    if not args.name:
        for made in catalog.LIBRARIES:
            size = f", {count[made.name]} entries" if count.get(made.name) else ""
            print(f"{made.name}: {made.title} ({' and '.join(made.where)}{size})")
            print(f"    {made.what}")
        print("\n`moody-sound libraries NAME` says when to choose one and how to map it to picture; `moody-sound instruments WORDS` searches them all.")
        return 0
    found = catalog.library(args.name)
    if not found:
        raise Wrong(f'there is no library "{args.name}"; there are {", ".join(made.name for made in catalog.LIBRARIES)}')
    rows = {
        "What": found.what, "When": found.when, "In place of": found.like, "License": found.license, "Runs in": " and ".join(found.where),
        "With picture": found.picture, "Command": found.command,
    }  # fmt: skip
    offered = [made.name for made in catalog.PLUGINS if made.library == found.name]
    if offered:
        rows["Plug-ins"] = ", ".join(offered)
    for made in sources.of(found.name):
        rows[f"{made.title}, the program"] = f"{made.license}; {made.made()}; license in {places.root()}/licenses/{made.licenses}"
    print(found.title)
    for name, text in rows.items():
        print(text if name == "Command" and "\n" in text else textwrap.fill(f"{name}: {text}", 118, subsequent_indent="    ", break_long_words=False, break_on_hyphens=False))
    return 0
