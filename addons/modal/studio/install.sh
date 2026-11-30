#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Gives every engine's image the studio's Python, one step per layer, each run
# once as the image is built (sandbox.py, `with_studio_python`):
#
#     install.sh packages
#     install.sh python LOCK
#     install.sh verify
#
# - `packages`, through `selkies-privileged-files run` as every package layer
#   on the base image is: Python's venv module, and cairo, which CairoSVG
#   draws with.
# - `python`: a virtual environment at /opt/studio/venv with exactly the
#   wheels LOCK names, each checked against its hash (`--require-hashes`) and
#   none built from source. It is the session user's, so a session adds a
#   package with `pip install` for as long as it runs, as is /opt/studio/cache,
#   where a model a package downloads (faster-whisper's) and pip's downloads
#   go, whoever's home the session has.
# - `verify`: fails the build unless the environment is the one PATH finds
#   first and every package of the lock imports.
#
# What was installed is listed in /opt/studio/provenance.txt.
set -eu

HOME_DIR="/opt/studio"
PROVENANCE="${HOME_DIR}/provenance.txt"

case "${1-}" in
  packages)
    apt-get update
    apt-get install --no-install-recommends -y python3-venv libcairo2
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  python)
    lock="$2"
    python3 -m venv "${HOME_DIR}/venv"
    mkdir -p "${HOME_DIR}/cache"
    "${HOME_DIR}/venv/bin/pip" install --disable-pip-version-check --no-cache-dir --no-compile \
      --require-hashes --only-binary :all: -r "${lock}"
    printf '%s\n' "python packages: PyPI wheels, each by the hash in $(basename "${lock}") (sha256 $(sha256sum "${lock}" | cut -d ' ' -f 1))" \
      >> "${PROVENANCE}"
    # Modal runs a build's steps as root, whatever user the base image ends on
    if [ "$(id -u)" -eq 0 ]; then
      chown -R 1000:1000 "${HOME_DIR}"
    fi
    ;;
  verify)
    [ "$(command -v python3)" = "${HOME_DIR}/venv/bin/python3" ] && [ "$(command -v pip)" = "${HOME_DIR}/venv/bin/pip" ] || {
      echo "studio: python3 and pip on PATH are not ${HOME_DIR}/venv's" >&2
      exit 1
    }
    [ "$(stat -c %u "${HOME_DIR}/venv" "${HOME_DIR}/cache" | sort -u)" = "1000" ] || {
      echo "studio: ${HOME_DIR}/venv and ${HOME_DIR}/cache are not the session user's" >&2
      exit 1
    }
    python3 - << 'PY'
from importlib import import_module
from importlib.metadata import version

# Each package of python.in by the module it is imported as
modules = {
    "numpy": "numpy", "opencv-python-headless": "cv2", "pillow": "PIL", "moviepy": "moviepy", "imageio": "imageio",
    "faster-whisper": "faster_whisper", "edge-tts": "edge_tts", "deep-translator": "deep_translator",
    "requests": "requests", "yt-dlp": "yt_dlp", "beautifulsoup4": "bs4", "lxml": "lxml.etree",
    "pedalboard": "pedalboard", "pyloudnorm": "pyloudnorm", "librosa": "librosa", "soundfile": "soundfile",
    "scipy": "scipy.signal", "mido": "mido", "matplotlib": "matplotlib.pyplot", "cairosvg": "cairosvg",
    "reportlab": "reportlab.pdfgen.canvas", "pypdf": "pypdf", "python-pptx": "pptx", "python-docx": "docx",
    "openpyxl": "openpyxl", "pandas": "pandas", "ezdxf": "ezdxf", "shapely": "shapely", "trimesh": "trimesh",
    "scikit-image": "skimage", "jinja2": "jinja2", "pyyaml": "yaml", "tqdm": "tqdm",
}
for module in modules.values():
    import_module(module)
import cairosvg

assert cairosvg.svg2png(bytestring=b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"/>').startswith(b"\x89PNG")
print("studio:", ", ".join(f"{name} {version(name)}" for name in modules))
PY
    ;;
  *)
    sed -n '/^#     install.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
