# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The motion styles' assets: the pins in sandbox.py, and the steps that install them (`motion-assets.sh`).

The steps run here as the image runs them, offline: `DESTDIR` puts every
path they write under a temporary folder, and stand-ins on PATH answer for
curl and fontconfig, handing each address the file a test wrote for it. The
real downloads, fontconfig, and the map style's converter are the image
build's to prove, in its `verify` step.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "motion-assets.sh"
SANDBOX = HERE.parent / "sandbox.py"

# curl's stand-in: notes the address it was asked for and copies the file a test wrote for it
CURL = """#!/bin/sh
while [ "$#" -gt 1 ]; do
  [ "$1" = -o ] && out="$2"
  shift
done
printf '%s\\n' "$1" >> "${FETCHED}"
cp "${FIXTURES}/$(printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '_')" "${out}"
"""

# fontconfig's stand-ins: nothing to cache, and every family found in the folder its files went to
FC_MATCH = """#!/bin/sh
case "$1" in
  "IM FELL English"*) folder=imfellenglish ;;
  "Caveat Brush"*) folder=caveatbrush ;;
  Caveat*) folder=caveat ;;
  "Courier Prime"*) folder=courierprime ;;
  "Bebas Neue"*) folder=bebasneue ;;
  Nunito*) folder=nunito ;;
  Fraunces*) folder=fraunces ;;
  Poppins*) folder=poppins ;;
  Arvo*) folder=arvo ;;
  "Barlow Condensed"*) folder=barlowcondensed ;;
  "DM Serif Display"*) folder=dmserifdisplay ;;
  "Press Start 2P"*) folder=pressstart2p ;;
  "IBM Plex Mono"*) folder=ibmplexmono ;;
esac
printf ':file=%s/usr/share/fonts/truetype/%s/font.ttf\\n' "${DESTDIR}" "${folder}"
"""

# The map converter's stand-in, with the reader the check loads its output through: run with `build RAW OUT`, it
# notes its command line and writes one layer of the raw files' sizes and an index naming one country
CONVERTER = """import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy

POLYGON_LAYERS = {"land": "ne_110m_land"}
LINE_LAYERS = {}


def layer(name, root):
    with numpy.load(Path(root) / "naturalearth" / f"{name}.npz") as arrays:
        return SimpleNamespace(feature=arrays["feature"])


def index(root):
    return json.loads((Path(root) / "naturalearth" / "index.json").read_text())


if __name__ == "__main__":
    raw, out = Path(sys.argv[2]), Path(sys.argv[3])
    (out.parent / "converter-argv.json").write_text(json.dumps(sys.argv[1:]))
    numpy.savez(out / "land.npz", feature=numpy.array([len(path.read_bytes()) for path in sorted(raw.glob("*.geojson"))]))
    (out / "index.json").write_text(json.dumps({"countries": [{"a3": "PRT"}]}))
"""


def sandbox_constant(name: str) -> object:
    """The literal value of one of sandbox.py's constants, read without importing Modal's SDK."""
    for node in ast.parse(SANDBOX.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def fixture_name(url: str) -> str:
    """The name curl's stand-in looks an address up by."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", url)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Image:
    """A folder the steps install into as if it were the image, with the stand-ins and the files they hand out."""

    def __init__(self, folder: Path) -> None:
        self.root = folder / "root"
        self.fixtures = folder / "fixtures"
        self.fetched = folder / "fetched.txt"
        stand_ins = folder / "bin"
        for path in (self.fixtures, stand_ins, self.root / "opt" / "cutroom" / "venv" / "bin"):
            path.mkdir(parents=True)
        for name, text in (("curl", CURL), ("fc-match", FC_MATCH), ("fc-cache", "#!/bin/sh\n")):
            (stand_ins / name).write_text(text)
            (stand_ins / name).chmod(0o755)
        python = self.root / "opt" / "cutroom" / "venv" / "bin" / "python3"
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        python.chmod(0o755)
        self.converter = folder / "naturalearth.py"
        self.converter.write_text(CONVERTER)
        self.env = {**os.environ, "DESTDIR": str(self.root), "FIXTURES": str(self.fixtures), "FETCHED": str(self.fetched),
                    "PATH": f"{stand_ins}{os.pathsep}{os.environ['PATH']}"}

    def serve(self, url: str, data: bytes) -> str:
        """Hands out `data` for `url`, and answers with its SHA-256, the pin a step is given."""
        (self.fixtures / fixture_name(url)).write_bytes(data)
        return sha256(data)

    def run(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["sh", str(SCRIPT), *arguments], env=self.env, capture_output=True, text=True, timeout=60)

    @property
    def provenance(self) -> str:
        return (self.root / "opt" / "cutroom" / "provenance.txt").read_text()


@pytest.fixture
def image(tmp_path: Path) -> Image:
    return Image(tmp_path)


FONTS_AT = "https://raw.githubusercontent.com/google/fonts/abc123/ofl"
MAP_AT = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2"


def test_every_motion_pin_is_a_sha256_and_every_font_family_carries_its_license_and_is_checked() -> None:
    fonts = sandbox_constant("CUTROOM_MOTION_FONTS")
    pins = [*fonts.values(), *sandbox_constant("CUTROOM_NATURAL_EARTH").values(),
            sandbox_constant("CUTROOM_NATURAL_EARTH_LICENSE_SHA256"), sandbox_constant("CUTROOM_LUCIDE_SHA256")]
    assert all(re.fullmatch(r"[0-9a-f]{64}", pin) for pin in pins), "every pin is a SHA-256"
    families = {path.split("/")[0] for path in fonts}
    assert {f"{family}/OFL.txt" for family in families} <= set(fonts), "the license goes beside every family's fonts"
    assert all(any(path.startswith(f"{family}/") and path.endswith(".ttf") for path in fonts) for family in families)
    checked = set(re.findall(r'\|([a-z0-9]+)"', SCRIPT.read_text()))
    assert checked == families, "the build's check looks for every family it installs, and for no other"



def test_the_image_pins_exactly_the_map_layers_the_converter_reads() -> None:
    converter = ast.parse((HERE / "scripts" / "motionkit" / "naturalearth.py").read_text())
    tables = {target.id: ast.literal_eval(node.value) for node in converter.body if isinstance(node, ast.Assign)
              for target in node.targets
              if isinstance(target, ast.Name) and target.id in {"POLYGON_LAYERS", "LINE_LAYERS", "PLACES", "POINTS"}}
    read = {*tables["POLYGON_LAYERS"].values(), *tables["LINE_LAYERS"].values(), tables["PLACES"], tables["POINTS"]}
    assert set(sandbox_constant("CUTROOM_NATURAL_EARTH")) == read

def test_a_file_whose_bytes_differ_from_its_pin_fails_the_step(image: Image) -> None:
    image.serve(f"{FONTS_AT}/bebasneue/BebasNeue-Regular.ttf", b"not the pinned font")
    done = image.run("fonts", "abc123", f"bebasneue/BebasNeue-Regular.ttf={sha256(b'the pinned font')}")
    assert done.returncode != 0
    assert f"{FONTS_AT}/bebasneue/BebasNeue-Regular.ttf does not have the checksum" in done.stderr


def test_a_font_named_with_brackets_is_fetched_by_its_escaped_address_and_kept_under_its_own_name(image: Image) -> None:
    font = image.serve(f"{FONTS_AT}/caveat/Caveat%5Bwght%5D.ttf", b"a variable font")
    license_ = image.serve(f"{FONTS_AT}/caveat/OFL.txt", b"SIL Open Font License")
    done = image.run("fonts", "abc123", f"caveat/Caveat[wght].ttf={font}", f"caveat/OFL.txt={license_}")
    assert done.returncode == 0, done.stderr
    folder = image.root / "usr" / "share" / "fonts" / "truetype" / "caveat"
    assert (folder / "Caveat[wght].ttf").read_bytes() == b"a variable font"
    assert (folder / "OFL.txt").read_bytes() == b"SIL Open Font License"
    assert f"{FONTS_AT}/caveat/Caveat%5Bwght%5D.ttf sha256 {font}" in image.provenance


def test_the_icons_step_keeps_the_svgs_and_their_license_and_nothing_else_of_the_package(image: Image) -> None:
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as archive:
        for name, data in (("package/icons/anchor.svg", b"<svg/>"), ("package/icons/map.svg", b"<svg/>"),
                           ("package/LICENSE", b"ISC License"), ("package/font/lucide.ttf", b"font"),
                           ("package/README.md", b"readme")):
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    url = "https://registry.npmjs.org/lucide-static/-/lucide-static-9.9.9.tgz"
    done = image.run("icons", "9.9.9", image.serve(url, packed.getvalue()))
    assert done.returncode == 0, done.stderr
    icons = image.root / "opt" / "cutroom" / "motion" / "icons"
    assert sorted(path.relative_to(icons).as_posix() for path in icons.rglob("*") if path.is_file()) == [
        "LICENSE", "icons/anchor.svg", "icons/map.svg"]
    assert url in image.provenance


def test_the_map_step_converts_the_layers_and_ships_none_of_the_raw_geojson(image: Image) -> None:
    pytest.importorskip("numpy")
    license_ = image.serve(f"{MAP_AT}/LICENSE.md", b"public domain")
    land = image.serve(f"{MAP_AT}/geojson/ne_110m_land.geojson", json.dumps({"features": []}).encode())
    lakes = image.serve(f"{MAP_AT}/geojson/ne_50m_lakes.geojson", json.dumps({"features": [{}]}).encode())
    done = image.run("map", "5.1.2", license_, str(image.converter), f"ne_110m_land={land}", f"ne_50m_lakes={lakes}")
    assert done.returncode == 0, done.stderr
    folder = image.root / "opt" / "cutroom" / "motion" / "naturalearth"
    argv = json.loads((folder.parent / "converter-argv.json").read_text())
    assert argv == ["build", str(folder / "raw"), str(folder)], "the converter's command line is the one it was written for"
    assert not (folder / "raw").exists() and not list(folder.rglob("*.geojson")), "no raw layer is left in the image"
    assert (folder / "LICENSE.md").read_bytes() == b"public domain" and (folder / "land.npz").is_file()
    assert sum(f"{MAP_AT}/geojson/" in line for line in image.provenance.splitlines()) == 2


def test_the_check_fails_unless_every_icon_is_there_and_every_converted_layer_loads_with_features(image: Image) -> None:
    numpy = pytest.importorskip("numpy")
    motion = image.root / "opt" / "cutroom" / "motion"
    (motion / "icons" / "icons").mkdir(parents=True)
    (motion / "icons" / "LICENSE").write_text("ISC License")
    (motion / "icons" / "icons" / "anchor.svg").write_text("<svg/>")
    (motion / "naturalearth").mkdir()
    (motion / "naturalearth" / "index.json").write_text(json.dumps({"countries": [{"a3": "PRT"}]}))
    numpy.savez(motion / "naturalearth" / "land.npz", feature=numpy.array([], dtype=numpy.int64))
    assert image.run("verify", "2", str(image.converter)).returncode != 0, "an icon is missing"
    empty = image.run("verify", "1", str(image.converter))
    assert empty.returncode != 0 and "no features in land" in empty.stderr
    numpy.savez(motion / "naturalearth" / "land.npz", feature=numpy.array([0, 1]))
    done = image.run("verify", "1", str(image.converter))
    assert done.returncode == 0, done.stderr
