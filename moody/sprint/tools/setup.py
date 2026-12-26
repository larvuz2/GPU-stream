# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Put Moody's own renderers on a sprint machine: the Cut Room's motion styles and its C++ film library.

    python3 moody/sprint/tools/setup.py

The sprint environment's setup script leaves Blender (`bpy`), the voice
(`kokoro-onnx`), and their Python in `/opt/moody-tools`. This adds what the Cut
Room's image has and that machine lacks, by the image's own installers
(`addons/modal/cutroom/install.sh`, `motion-assets.sh`) with the pins and
checksums `addons/modal/sandbox.py` names, read from its source so a pin still
moves in one place. The scripts run from this checkout, through a `cutroom`
command that works in the folder it is called from.

The speech recognizer is left out: its model is on a host the sprint
environment does not reach, and `say.py` knows where each line it speaks
begins. Everything already installed is skipped, so a shift may always run it.
"""

from __future__ import annotations

import ast
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CUTROOM = ROOT / "addons" / "modal" / "cutroom"
VENV = Path("/opt/moody-tools")
HOME = Path("/opt/cutroom")
PACKAGES = ("numpy", "pillow", "pedalboard", "requests", "opencv-python-headless", "soundfile", "bpy==5.3.1", "kokoro-onnx==0.6.1")
COMMAND = """#!/bin/sh
name="$1"; shift
export CUTROOM_HOME="${CUTROOM_HOME:-$PWD}"
exec /opt/cutroom/venv/bin/python3 "/opt/cutroom/scripts/$name.py" "$@"
"""


def pins() -> dict[str, object]:
    """The launcher's literal `CUTROOM_*` constants, read without importing it (it needs Modal)."""
    found: dict[str, object] = {}
    for node in ast.parse((ROOT / "addons" / "modal" / "sandbox.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id.startswith("CUTROOM_"):
            try:
                found[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return found


def link(path: Path, target: Path) -> None:
    """Point `path` at `target`, replacing a link an earlier checkout left."""
    if path.is_symlink():
        path.unlink()
    path.symlink_to(target)


def main() -> int:
    """Install what is missing, the independent parts side by side; the names of those that failed go to stderr."""
    pin = pins()
    HOME.mkdir(parents=True, exist_ok=True)
    if not (VENV / "bin" / "python").exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run([str(VENV / "bin" / "pip"), "install", "-q", "--disable-pip-version-check", *PACKAGES], check=True)
    link(HOME / "venv", VENV)
    link(HOME / "scripts", CUTROOM / "scripts")
    command = Path("/usr/local/bin/cutroom")
    command.write_text(COMMAND, encoding="utf-8")
    command.chmod(0o755)

    install, assets = ["sh", str(CUTROOM / "install.sh")], ["sh", str(CUTROOM / "motion-assets.sh")]
    archivo = str(pin["CUTROOM_ARCHIVO_BLACK_COMMIT"])
    fonts, layers = pin["CUTROOM_MOTION_FONTS"], pin["CUTROOM_NATURAL_EARTH"]
    assert isinstance(fonts, dict) and isinstance(layers, dict)
    steps: dict[str, tuple[Path, list[str]]] = {
        "the interface font": (
            Path("/usr/share/fonts/truetype/archivo-black/OFL.txt"),
            [*install, "fonts", *(str(pin[f"CUTROOM_{name}"]) for name in ("INTER_VERSION", "INTER_SHA256")), archivo,
             *(str(pin[f"CUTROOM_ARCHIVO_BLACK_{name}"]) for name in ("SHA256", "LICENSE_SHA256"))],
        ),
        "the C++ film library": (
            HOME / "code-film" / "LICENSE",
            [*install, "codefilm", *(str(pin[f"CUTROOM_CODE_FILM_{name}"]) for name in ("VERSION", "SHA256", "COMMIT", "LICENSE_SHA256"))],
        ),
        "the motion fonts": (
            Path("/usr/share/fonts/truetype/ibmplexmono/OFL.txt"),
            [*assets, "fonts", archivo, *(f"{path}={sha256}" for path, sha256 in fonts.items())],
        ),
        "the icons": (
            HOME / "motion" / "icons" / "icons",
            [*assets, "icons", str(pin["CUTROOM_LUCIDE_VERSION"]), str(pin["CUTROOM_LUCIDE_SHA256"])],
        ),
        "the map": (
            HOME / "motion" / "naturalearth" / "LICENSE.md",
            [*assets, "map", str(pin["CUTROOM_NATURAL_EARTH_VERSION"]), str(pin["CUTROOM_NATURAL_EARTH_LICENSE_SHA256"]),
             str(CUTROOM / "scripts" / "motionkit" / "naturalearth.py"), *(f"{layer}={sha256}" for layer, sha256 in layers.items())],
        ),
    }
    failed: list[str] = []

    def run(name: str, arguments: list[str]) -> None:
        done = subprocess.run(arguments, capture_output=True, text=True, check=False)
        if done.returncode:
            failed.append(f"{name}: {done.stderr.strip()[-300:]}")

    threads = [threading.Thread(target=run, args=(name, arguments)) for name, (made, arguments) in steps.items() if not made.exists()]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    missing = [name for name in ("ffmpeg", "g++") if not shutil.which(name)]
    for line in [*failed, *(f"{name} is not on this machine" for name in missing)]:
        print(line, file=sys.stderr)
    print("ready" if not failed and not missing else "ready, but for what is named above")
    return 1 if failed or missing else 0


if __name__ == "__main__":
    sys.exit(main())
