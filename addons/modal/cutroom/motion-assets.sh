#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Installs what the Cut Room's motion styles draw with (`cutroom motion`, the
# motionkit package of its scripts), one step per layer, each run once as the
# image is built (sandbox.py, `with_motion_assets`):
#
#     motion-assets.sh fonts COMMIT FAMILY/FILE=SHA256...
#     motion-assets.sh icons VERSION SHA256
#     motion-assets.sh map VERSION LICENSE_SHA256 CONVERTER LAYER=SHA256...
#     motion-assets.sh verify ICONS CONVERTER
#
# Every version and checksum is the launcher's (the `CUTROOM_MOTION_FONTS`,
# `CUTROOM_LUCIDE_`, and `CUTROOM_NATURAL_EARTH` constants of sandbox.py), so a
# pin moves in one place, and every file is checked against its SHA-256 before
# it is kept. What each step puts where:
#
# - `fonts`: each FAMILY/FILE of github.com/google/fonts at COMMIT, under
#   `ofl/`, into /usr/share/fonts/truetype/FAMILY, where motionkit finds a font
#   by its role. A bracket in a name (`caveat/Caveat[wght].ttf`) is escaped in
#   the address and kept in the file's name. Every family is under the SIL Open
#   Font License 1.1, and its OFL.txt is one of the files, since the license
#   goes with the font.
# - `icons`: Lucide's line icons, the npm package lucide-static at VERSION:
#   its `package/icons/*.svg` into /opt/cutroom/motion/icons/icons and its ISC
#   license beside them, nothing else of the package.
# - `map`: each LAYER of Natural Earth (public domain) at the release tag
#   vVERSION of github.com/nvkelso/natural-earth-vector, `geojson/LAYER.geojson`,
#   into /opt/cutroom/motion/naturalearth/raw, and the release's LICENSE.md
#   beside it. CONVERTER, motionkit's `naturalearth.py`, which imports only the
#   standard library and NumPy, then turns them into the compact files the map
#   style reads, in /opt/cutroom/motion/naturalearth, run with the Cut Room's
#   Python. The raw GeoJSON is removed in the same step: about 88 MB the styles
#   never read, which a later layer could hide but not take out of the image.
# - `verify`: fails the build unless fontconfig finds every family in its own
#   folder, the icons are ICONS in number, and every layer CONVERTER makes
#   loads through its own reader, the one the map style reads with, with
#   features in it, as does its index of names.
#
# What was installed is listed in /opt/cutroom/provenance.txt, one line per
# file with its source and checksum (`cutroom versions` prints it). DESTDIR,
# where set, is put before every path these steps read or write, as `make
# install` takes it, so they can be tried outside an image without root.
set -eu

ROOT="${DESTDIR-}"
HOME_DIR="${ROOT}/opt/cutroom"
PYTHON="${HOME_DIR}/venv/bin/python3"
PROVENANCE="${HOME_DIR}/provenance.txt"
FONTS="${ROOT}/usr/share/fonts/truetype"
MOTION="${HOME_DIR}/motion"
ICONS="${MOTION}/icons"
MAP="${MOTION}/naturalearth"

# Downloads $1 to $2 and fails unless its SHA-256 is $3.
fetch() {
  curl -fsSL --retry 3 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c - > /dev/null || {
    echo "cutroom: $1 does not have the checksum $3" >&2
    exit 1
  }
}

record() {
  mkdir -p "${HOME_DIR}"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

case "${1-}" in
  fonts)
    commit="$2"
    shift 2
    base="https://raw.githubusercontent.com/google/fonts/${commit}/ofl"
    for pin in "$@"; do
      path="${pin%=*}"
      sha256="${pin##*=}"
      url="${base}/$(printf '%s' "${path}" | sed 's/\[/%5B/g; s/\]/%5D/g')"
      mkdir -p "${FONTS}/${path%/*}"
      fetch "${url}" "${FONTS}/${path}" "${sha256}"
      chmod 644 "${FONTS}/${path}"
      record "font file ${path} (SIL OFL 1.1): ${url} sha256 ${sha256}, in ${FONTS}/${path%/*}"
    done
    fc-cache -f
    ;;
  icons)
    version="$2"
    sha256="$3"
    download="$(mktemp -d)"
    url="https://registry.npmjs.org/lucide-static/-/lucide-static-${version}.tgz"
    fetch "${url}" "${download}/lucide.tgz" "${sha256}"
    tar -xzf "${download}/lucide.tgz" -C "${download}" --no-same-owner --wildcards 'package/LICENSE' 'package/icons/*.svg'
    mkdir -p "${ICONS}/icons"
    find "${download}/package/icons" -maxdepth 1 -type f -name '*.svg' -exec cp {} "${ICONS}/icons/" \;
    cp "${download}/package/LICENSE" "${ICONS}/LICENSE"
    chmod 644 "${ICONS}/LICENSE" "${ICONS}"/icons/*.svg
    rm -rf "${download}"
    record "icons Lucide ${version} (ISC): ${url} sha256 ${sha256}, package/icons/*.svg in ${ICONS}/icons"
    ;;
  map)
    version="$2"
    license_sha256="$3"
    converter="$4"
    shift 4
    base="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v${version}"
    mkdir -p "${MAP}/raw"
    fetch "${base}/LICENSE.md" "${MAP}/LICENSE.md" "${license_sha256}"
    for pin in "$@"; do
      layer="${pin%=*}"
      sha256="${pin##*=}"
      fetch "${base}/geojson/${layer}.geojson" "${MAP}/raw/${layer}.geojson" "${sha256}"
      record "map layer ${layer} of Natural Earth ${version} (public domain): ${base}/geojson/${layer}.geojson sha256 ${sha256}"
    done
    "${PYTHON}" "${converter}" build "${MAP}/raw" "${MAP}"
    rm -rf "${MAP}/raw"
    record "map data Natural Earth ${version}: converted by $(basename "${converter}") (sha256 $(sha256sum "${converter}" | cut -d ' ' -f 1)) into ${MAP}, the GeoJSON removed"
    ;;
  verify)
    icons="$2"
    converter="$3"
    for match in "IM FELL English:style=Regular|imfellenglish" "IM FELL English:style=Italic|imfellenglish" \
      "Caveat|caveat" "Caveat Brush|caveatbrush" "Courier Prime:style=Regular|courierprime" \
      "Courier Prime:style=Bold|courierprime" "Bebas Neue|bebasneue" "Nunito|nunito" "Fraunces|fraunces" \
      "Poppins:style=Medium|poppins" "Poppins:style=Bold|poppins" "Arvo:style=Bold|arvo" \
      "Barlow Condensed:style=Bold|barlowcondensed" "DM Serif Display|dmserifdisplay" "Press Start 2P|pressstart2p" \
      "IBM Plex Mono:style=SemiBold|ibmplexmono"; do
      family="${match%|*}"
      folder="${FONTS}/${match#*|}/"
      fc-match "${family}" file | grep -qF "${folder}" || {
        echo "cutroom: fontconfig does not find ${family} in ${folder}" >&2
        exit 1
      }
    done
    found="$(find "${ICONS}/icons" -maxdepth 1 -type f -name '*.svg' | wc -l)"
    [ "${found}" -eq "${icons}" ] && [ -s "${ICONS}/LICENSE" ] || {
      echo "cutroom: ${found} icons in ${ICONS}/icons, not ${icons}, or no license beside them" >&2
      exit 1
    }
    "${PYTHON}" -I - "${MOTION}" "${converter}" << 'PY'
import importlib
import sys
from pathlib import Path

motion, converter = sys.argv[1], Path(sys.argv[2])
sys.path.insert(0, str(converter.parent))
naturalearth = importlib.import_module(converter.stem)

layers = [*naturalearth.POLYGON_LAYERS, *naturalearth.LINE_LAYERS]
empty = [name for name in layers if not len(naturalearth.layer(name, motion).feature)]
countries = len(naturalearth.index(motion).get("countries", []))
if empty or not countries:
    sys.exit(f"cutroom: the converted map has no features in {', '.join(empty) or 'its index'}")
print(f"cutroom: map layers load: {', '.join(layers)}; {countries} countries named")
PY
    ;;
  *)
    sed -n '/^#     motion-assets.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
