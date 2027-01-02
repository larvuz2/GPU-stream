# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Where the source of every plug-in on Moody's machines is: its license, its commit, and what was done to it here.

The plug-ins are programs of other people under the GPL, the AGPL, and other
free licenses, and a person plays them over the network. So each has to say
where the source of the very binary that runs can be had. `text` writes that
as `SOURCES.md` beside the libraries while an image is built
(`/opt/sound/SOURCES.md`, next to `/opt/sound/licenses`), for the binaries
that are on that image, and `moody-sound libraries NAME` prints it for one
library.

What is installed is pinned in `sound.lock` and `build.lock`; a test holds
this table to them.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from moody_sound.libraries import places

REPOSITORY = "https://github.com/larvuz2/GPU-stream/blob/main/addons/modal/sound"
"""This folder in the public repository, where the recipes and the patch are."""
CLAP = Path("/usr/lib/clap")


@dataclass(frozen=True)
class Source:
    """One program, as it came or as it was built."""

    title: str
    library: str
    """The entry of `catalog.LIBRARIES` it is part of."""
    files: tuple[str, ...]
    """Its files in the folders of plug-ins."""
    license: str
    licenses: str
    """Its folder of `/opt/sound/licenses`."""
    repository: str = ""
    commit: str = ""
    release: str = ""
    """The download the binary is from, where it was not built here."""
    package: str = ""
    """The distribution's package it is in, where it is from there."""
    change: str = ""
    """What differs from the source at that commit."""

    def made(self) -> str:
        """Where the binary is from, and where its source is."""
        if self.package:
            version = _version(self.package)
            at = f"{self.repository}/{version}" if version else self.repository
            return f"binary: Ubuntu's package {self.package} {version}".rstrip() + f", unchanged; source: {at}"
        source = f"source: {self.repository}/tree/{self.commit}, with the submodules it names"
        built = f"binary: {self.release}" if self.release else f"binary: built by {REPOSITORY}/build.sh from that commit, which {REPOSITORY}/build.lock pins"
        return f"{built}; {source}; {self.change or 'the program is unchanged'}"


def _version(package: str) -> str:
    """The version of a package that is installed, empty where it is not."""
    try:
        return subprocess.run(["dpkg-query", "-W", "-f", "${source:Version}", package], capture_output=True, text=True, check=False).stdout
    except OSError:
        return ""


SOURCES = (
    Source(
        "Surge XT and Surge XT Effects 1.4.2", "surge", ("Surge XT.vst3", "Surge XT Effects.vst3"), "GPL-3.0-or-later", "surge",
        "https://github.com/surge-synthesizer/surge", "3e06b219456d36783dfb8d9a384735d9a1a2d806",
        "https://github.com/surge-synthesizer/surge/releases/download/v1.4.2/surge-xt-linux-x64-1.4.2.deb",
    ),
    Source(
        "Cardinal 26.02", "cardinal", ("CardinalSynth.vst3",), "GPL-3.0-or-later", "cardinal",
        "https://github.com/DISTRHO/Cardinal", "8aa0fc7552c80c464b8f1f87c3199ab3dfe4e40b",
        "https://github.com/DISTRHO/Cardinal/releases/download/26.02/Cardinal-linux-x86_64-26.02.tar.gz",
        change=f"the program is unchanged, and its pictures that may not be handed on are blanked or deleted by {REPOSITORY}/cardinal_art.py",
    ),
    Source(
        "sfizz 2.0.0-rc1", "sfizz", ("sfizz.vst3", "sfizz.clap"), "BSD-2-Clause", "sfizz",
        "https://github.com/sfztools/sfizz-plugins", "6fc41a0e26d0f0d47e05bb99fb2d4879c7db3457",
        "https://github.com/sfztools/sfizz-plugins/releases/download/2.0.0-rc1/sfizz-2.0.0-rc1-linux.tar.gz",
    ),
    Source(
        "OB-Xf 1.1.2", "obxf", ("OB-Xf.vst3",), "GPL-3.0-or-later", "obxf",
        "https://github.com/surge-synthesizer/OB-Xf", "cce070fdbe5767f73bf7bb646704f4f0a671d020",
        "https://github.com/surge-synthesizer/OB-Xf/releases/download/v1.1.2/ob-xf-Linux-v1.1.2.deb",
    ),
    Source(
        "Dexed 1.1.1", "dexed", ("Dexed.vst3",), "GPL-3.0", "dexed",
        "https://github.com/asb2m10/dexed", "c314161a25409519dcb9eb15011273f6f554dde1",
        "https://github.com/asb2m10/dexed/releases/download/v1.1.1/dexed-1.1.1-lnx.zip",
    ),
    Source(
        "CHOW Tape Model 2.11.4", "tape", ("CHOWTapeModel.vst3",), "GPL-3.0", "chowtape",
        "https://github.com/jatinchowdhury18/AnalogTapeModel", "604372e4ffd9690c3e283362e4598cb43edbb475",
        "https://github.com/jatinchowdhury18/AnalogTapeModel/releases/download/v2.11.4/ChowTapeModel-Linux-x64-2.11.4.deb",
    ),
    Source(
        "Dragonfly Reverb", "dragonfly", ("DragonflyHallReverb.vst3",), "GPL-3.0-or-later", "dragonfly-reverb",
        "https://launchpad.net/ubuntu/+source/dragonfly-reverb", package="dragonfly-reverb-vst3",
    ),
    Source("LSP Plugins", "lsp", ("lsp-plugins.vst3",), "LGPL-3.0-or-later", "lsp-plugins", "https://launchpad.net/ubuntu/+source/lsp-plugins", package="lsp-plugins-vst3"),
    Source(
        "Shortcircuit XT", "shortcircuit", ("Shortcircuit XT.clap",), "MIT, and AGPL-3.0 as built, for the libraries in it", "shortcircuit",
        "https://github.com/surge-synthesizer/shortcircuit-xt", "923543bdbe89d64123732038bc887b3bc156661b",
    ),
    Source("PaulXStretch", "stretch", ("PaulXStretch.vst3",), "GPL-3.0", "paulxstretch", "https://github.com/essej/paulxstretch", "8ec191fdd7203354c79391cbc04c9fd83fa30ea0"),
    Source(
        "Granade 0.2.0", "grain", ("Granade.vst3",), "MIT, and AGPL-3.0 as built, for the JUCE framework in it", "granade",
        "https://github.com/Audio-Project-Workgroup/granular_synth", "d33a47bbf0736b054c2e52cebb517fbbf975b639",
        change=f"changed by {REPOSITORY}/granade.patch and the build settings in build.sh",
    ),
)  # fmt: skip


def of(library: str) -> list[Source]:
    """The programs of a library; Surge XT's effects are in the same release as its synthesizer."""
    return [made for made in SOURCES if made.library == library.removesuffix("-effects")]


def text() -> str:
    """`SOURCES.md` for the plug-ins that are on this machine."""
    there = [made for made in SOURCES if any((folder / file).exists() for folder in (places.plugins(), CLAP) for file in made.files)]
    out = [
        "# Where the source of these programs is", "",
        f"Each plug-in here is a program of its own, under its own license, which is in full in `{places.root()}/licenses`. Anyone may have its source, at the address given.",
        f"What installs them is {REPOSITORY}/install.sh, from the downloads {REPOSITORY}/sound.lock names with their checksums.", "",
    ]  # fmt: skip
    for made in there:
        out += [f"## {made.title}", "", f"- License: {made.license} (`licenses/{made.licenses}`)", *(f"- {part[0].upper()}{part[1:]}" for part in made.made().split("; ")), ""]
    return "\n".join(out)
