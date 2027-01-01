# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Where the sound libraries are on the machine.

The image's build puts the plug-ins where every host looks, in
`/usr/lib/vst3`, and the rest in `/opt/sound`: the SFZ instruments, the index
of everything, the licenses, and the clock the host runs plug-ins under.
`MOODY_SOUND_LIBRARIES` names another folder in place of `/opt/sound`, with
the plug-ins in its `vst3`, which is how the tests and a checkout use them.
SoundCraft's image has the same files at the same paths, so a preset that
names a recording plays there too.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path("/opt/sound")
VST3 = Path("/usr/lib/vst3")
SURGE = Path("/usr/share/surge-xt")
OBXF = Path("/usr/share/Surge Synth Team/OB-Xf/Patches")
RECORDED = Path("/opt/cutroom/instruments")
"""The recordings `cutroom score` plays, which the SFZ instruments share."""


def root() -> Path:
    """The folder of the libraries."""
    return Path(os.environ.get("MOODY_SOUND_LIBRARIES", ROOT))


def plugins() -> Path:
    """The folder of the VST3 plug-ins."""
    beside = root() / "vst3"
    return beside if beside.is_dir() else VST3


def sfz() -> Path:
    """The folder of the SFZ instruments."""
    return root() / "sfz"


def index() -> Path:
    """The file that lists every preset."""
    return root() / "index.json"


def clock() -> Path:
    """The library that holds the clock still for a plug-in (`steady.c`)."""
    return root() / "steady.so"


def surge() -> Path:
    """Surge XT's factory folder."""
    return Path(os.environ.get("MOODY_SOUND_SURGE", SURGE))


def jobs() -> int:
    """How many programs may run at a time: `MOODY_SOUND_JOBS`, or one for each processor.

    The machine an image is built on shows a process one processor and lets
    it use more, so its builder names the number (`install.sh`).
    """
    return int(os.environ.get("MOODY_SOUND_JOBS", 0)) or os.cpu_count() or 2
