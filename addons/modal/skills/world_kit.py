# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Write the walkable-worlds kit's files out of the Markdown that holds them.

    python3 world_kit.py KIT DEST

KIT is `moody/skills/walkable-worlds/references/kit.md`, the one source of the
kit's text: each file is the one fenced block under a heading that is its name
in backticks (`` ### `walk.mjs` ``), the same rule the agent follows when it
writes a file from the page by hand. A line opening with `#` is a heading only
outside a fence, so a comment inside a file is not taken for one, and a fenced
block under any other heading is not a file.

The workspace image runs this as it is built (`skills/install.sh kit`), and
the control plane's tests read the kit through `kit_files`, so what they prove
is the text the image holds. DEST must not exist yet; it is made with the ten
files in it, and nothing is written unless KIT holds exactly `FILES`, each
once and none empty.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Every file of the kit: three the agent rewrites for a world, seven it keeps as written
FILES = frozenset(
    {
        "plan.mjs", "scene.mjs", "sound.mjs",
        "walk.mjs", "route.test.mjs", "main.mjs", "shell.html", "style.css", "build.cjs", "check.py",
    }
)
HEADING = re.compile(r"^#{2,4} `([^`]+)`\s*$")


def kit_files(markdown: str) -> dict[str, str]:
    """Every file of the kit by name, from the text of `kit.md`.

    Raises:
        ValueError: The page ends inside a fence, a heading has other than one
            block under it, or the files are not exactly `FILES` with text in each.
    """
    blocks: dict[str | None, list[str]] = {None: []}
    heading: str | None = None
    fence: list[str] | None = None
    for line in markdown.splitlines(keepends=True):
        if fence is not None:
            if line.rstrip() == "```":
                blocks[heading].append("".join(fence))
                fence = None
            else:
                fence.append(line)
        elif line.startswith("```"):
            fence = []
        elif line.startswith("#"):
            named = HEADING.match(line)
            heading = named.group(1) if named else None
            blocks.setdefault(heading, [])
    if fence is not None:
        raise ValueError("the kit ends inside a fence")
    files: dict[str, str] = {}
    for name, found in blocks.items():
        if name is None:
            continue
        if len(found) != 1:
            raise ValueError(f"{name} has {len(found)} fenced blocks under its heading, not one")
        files[name] = found[0]
    if set(files) != FILES:
        raise ValueError(f"the kit holds {sorted(files)}, not {sorted(FILES)}")
    empty = sorted(name for name, text in files.items() if not text.strip())
    if empty:
        raise ValueError(f"empty in the kit: {', '.join(empty)}")
    return files


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python3 world_kit.py KIT DEST", file=sys.stderr)
        return 2
    kit, dest = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        files = kit_files(kit.read_text())
    except ValueError as e:
        print(f"world kit: {kit}: {e}", file=sys.stderr)
        return 1
    dest.mkdir(parents=True)
    for name, text in sorted(files.items()):
        (dest / name).write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
