#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Installs the recorded instruments `cutroom score` plays, run once as the
# image is built (sandbox.py, `with_score_instruments`):
#
#     score-assets.sh instruments LOCK PACKAGES
#     score-assets.sh verify PACKAGES
#
# PACKAGES is the folder scorekit is in, the part of it that converts
# recordings (`scorekit/convert.py`), run with the Cut Room's Python.
#
# - `instruments`: downloads every file LOCK (instruments.lock) names, each
#   source at its pinned commit, and checks each against its SHA-256 before
#   anything opens it. The converter then trims, tunes, levels, and loops them
#   into /opt/cutroom/instruments, with each source's license in `licenses/`
#   there. The downloads, 1.8 GB of WAV and FLAC nothing plays from, are
#   removed in the same step, so the image never carries them.
# - `verify`: fails the build unless every instrument's files are there, open,
#   and hold sound, and every source's license is beside them.
#
# The sources are listed in /opt/cutroom/provenance.txt with their commit, and
# LOCK's own checksum, which stands for its files' (`cutroom versions` prints
# it). DESTDIR, where set, is put before every path these steps read or write,
# as `make install` takes it, so they can be tried outside an image without
# root.
set -eu

HOME_DIR="${DESTDIR-}/opt/cutroom"
PYTHON="${HOME_DIR}/venv/bin/python3"
PROVENANCE="${HOME_DIR}/provenance.txt"
INSTRUMENTS="${HOME_DIR}/instruments"

convert() {
  packages="$1"
  shift
  # -m finds the package in the working directory, which holds nothing downloaded
  (cd "${packages}" && PYTHONDONTWRITEBYTECODE=1 "${PYTHON}" -s -m scorekit.convert "$@")
}

case "${1-}" in
  instruments)
    lock="$(realpath "$2")"
    raw="$(mktemp -d)"
    # One curl for all of them, its list written by Python, since paths hold spaces and number signs an address escapes
    "${PYTHON}" -I - "${lock}" "${raw}" << 'PY' > "${raw}.curl"
import sys
from pathlib import Path
from urllib.parse import quote

lock, raw = sys.argv[1:]
sources = {}
for line in Path(lock).read_text(encoding="utf-8").splitlines():
    if line.startswith("source "):
        _, name, base = line.split(" ")
        sources[name] = base
    elif line and not line.startswith("#"):
        name, path = line.partition("  ")[2].split("/", 1)
        print(f'url = "{sources[name]}/{quote(path)}"\noutput = "{raw}/{name}/{path}"')
PY
    curl -fsSL --retry 5 --retry-all-errors --create-dirs --parallel --parallel-max 16 --config "${raw}.curl"
    grep -E '^[0-9a-f]{64}  ' "${lock}" > "${raw}.sums"
    (cd "${raw}" && sha256sum --quiet --strict -c "${raw}.sums") || {
      echo "cutroom: a recording is missing or does not have the checksum ${lock} gives it" >&2
      exit 1
    }
    convert "$3" build "${raw}" "${INSTRUMENTS}"
    chmod -R u+rwX,go+rX "${INSTRUMENTS}"
    rm -rf "${raw}" "${raw}.curl" "${raw}.sums"
    mkdir -p "${HOME_DIR}"
    grep '^source ' "${lock}" | while read -r _ name base; do
      echo "instruments ${name} (license in ${INSTRUMENTS}/licenses/${name}): $(grep -c "  ${name}/" "${lock}") files of ${base}, each at its sha256 in instruments.lock" >> "${PROVENANCE}"
    done
    echo "instruments instruments.lock: sha256 $(sha256sum "${lock}" | cut -d ' ' -f 1), converted into ${INSTRUMENTS}, the downloads removed" >> "${PROVENANCE}"
    ;;
  verify)
    convert "$2" verify "${INSTRUMENTS}"
    ;;
  *)
    echo "usage: score-assets.sh instruments LOCK PACKAGES | verify PACKAGES" >&2
    exit 2
    ;;
esac
