# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The web kit's files as the machine has them: the mappings, the looks, and the script a page runs.

They are built from `moody/web/src/soundmap` and lie in the image in `web/`
beside this package: `soundmap.js`, `mappings.json`, and `presets.json`.
`MOODY_SOUND_WEB` names another folder. In a checkout the two JSON files are
read where they are written, and the script where
`moody/web/scripts/soundmap.ts` builds it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from moody_sound.cli import Wrong

HERE = Path(__file__).resolve().parent


def folders() -> list[Path]:
    """Where the kit's files may be, the first that has one being the one read."""
    given = os.environ.get("MOODY_SOUND_WEB")
    web = HERE.parents[3] / "moody" / "web" if len(HERE.parents) > 3 else HERE
    return [*([Path(given)] if given else []), HERE.parent / "web", web / "dist-soundmap", web / "src" / "soundmap"]


def file(name: str) -> Path:
    """One of the kit's files."""
    for folder in folders():
        if (folder / name).is_file():
            return folder / name
    raise Wrong(f"the web kit's {name} is not on this machine; MOODY_SOUND_WEB can name the folder it is in")


def _rows(name: str, key: str) -> list[dict[str, Any]]:
    return json.loads(file(name).read_text(encoding="utf-8"))[key]


def mappings() -> list[dict[str, Any]]:
    """Every mapping between sound and picture, by number."""
    return _rows("mappings.json", "mappings")


def families() -> list[dict[str, Any]]:
    """The families the mappings come in."""
    return _rows("mappings.json", "families")


def looks() -> list[dict[str, Any]]:
    """The ready-made looks, each a set of lanes."""
    return _rows("presets.json", "looks")
