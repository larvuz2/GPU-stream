#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Puts the sound libraries on a machine, one step per layer, each run once as
# the image is built (sandbox.py, `with_sound` for the agent's workspace and
# `with_plugins` for SoundCraft, whose other plug-ins build.sh compiles):
#
#     install.sh packages
#     install.sh surge LOCK [full]
#     install.sh plugins LOCK [full]
#     install.sh python PYTHON_LOCK
#     install.sh samples LOCK KIT
#     install.sh index KIT
#     install.sh web SOURCES KIT
#     install.sh kit KIT
#     install.sh verify [KIT]
#     install.sh test KIT TESTS LOCK
#
# - `packages`, through `selkies-privileged-files run` as every package layer
#   on the base image is: Dragonfly Reverb and LSP Plugins, which the
#   distribution builds, and the libraries the other plug-ins link. Nothing
#   already on the image is upgraded or removed, and the step fails where apt
#   would.
# - `surge`: Surge XT and its effects with its patches, out of the release's
#   Debian package. Its collection of other people's wavetables and its skins
#   are for a person to browse, and a patch carries its own, so they are left
#   out unless `full`, which takes the skins; impulses, which this version
#   cannot use, are left out always.
# - `plugins`: Cardinal, sfizz, OB-Xf, Dexed, and CHOW Tape Model, the VST3
#   plug-ins of each release. Of Cardinal's pictures, cardinal_art.py beside
#   LOCK leaves only those that anyone may hand on. `full` leaves Cardinal out,
#   since a person would open its window, and has sfizz as its CLAP plug-in
#   instead: SoundCraft hosts both kinds, and its VST3 one stays silent there.
# - `python`: the Cut Room's NumPy and Pedalboard in an environment of its own
#   in `BUILD`, by the hashes of PYTHON_LOCK, for a machine without the Cut
#   Room. The steps after it use that one where it is there.
# - `samples`: the SFZ instruments. FreePats' as they are; the recordings
#   ours play, made by `moody_sound.libraries.prepare` from the files LOCK
#   names, which are removed again; and the SFZ of the recordings in
#   /opt/cutroom/instruments, which have to be there. Our Cardinal patches,
#   where Cardinal is, and SOURCES.md, which says where the source of each
#   plug-in on the machine is, with the patch and the recipe of the one that
#   is changed beside its license.
# - `index`: has every patch play a note and writes down what it measured,
#   over 4,000 of them, minutes of every processor there is.
# - `web`: builds the kit a page loads (moody/web/src/soundmap) into KIT/web.
#   SOURCES holds that folder as the repository has it, and a package-lock.json
#   of the bundler alone.
# - `kit`: KIT, this folder as the image was given it, made read-only, with
#   `moody-sound` on PATH. It fails where the page kit is not in it.
# - `verify`: fails the build unless each instrument and effect that is there
#   renders a note that is heard. Without KIT, on a machine that only holds the
#   plug-ins, it fails unless each finds every library it links. On both it
#   fails where a picture of Cardinal is left that may not be handed on.
# - `test`: runs the tests in the folder TESTS, those that need the libraries
#   and so run nowhere else, with a pytest at the pins of LOCK that is not
#   kept. A test that fails or is skipped fails the build.
#
# Everything lands at the same paths on both machines: /usr/lib/vst3,
# /usr/lib/clap, /usr/share/surge-xt, and /opt/sound, with each part's license in
# /opt/sound/licenses, and where its source is in /opt/sound/SOURCES.md. What was
# installed is listed in /opt/cutroom/provenance.txt, which `cutroom versions`
# prints. DESTDIR is put before every path that is written, as `make install`
# takes it.
set -eu

ROOT="${DESTDIR-}/opt/sound"
VST3="${DESTDIR-}/usr/lib/vst3"
CLAP="${DESTDIR-}/usr/lib/clap"
SHARED="${DESTDIR-}/usr/share"
LICENSES="${ROOT}/licenses"
PROVENANCE="${DESTDIR-}/opt/cutroom/provenance.txt"
BUILD="${MOODY_SOUND_BUILD:-/var/tmp/moody-sound}"
PYTHON="${DESTDIR-}/opt/cutroom/venv/bin/python3"
[ ! -x "${BUILD}/opt/cutroom/venv/bin/python3" ] || PYTHON="${BUILD}/opt/cutroom/venv/bin/python3"
# The plug-ins the distribution builds, and what the others link
PACKAGES="dragonfly-reverb-vst3 lsp-plugins-vst3 libfftw3-single3 libasound2t64 libfreetype6 libfontconfig1 libx11-6 libxext6
  libxcursor1 libxinerama1 libxrandr2 libxcb-cursor0 libxcb-keysyms1 libxcb-util1 libxkbcommon-x11-0 libgl1 libglib2.0-0t64
  libcairo2 libpango-1.0-0 7zip xz-utils python3-venv ca-certificates curl"

# What the page kit is built into, and a page is written with
WEB="soundmap.js soundmap.mjs soundmap-maps.js soundmap-maps.mjs mappings.json presets.json"

fail() {
  echo "sound: $*" >&2
  exit 1
}

own="$(mktemp -d)"
trap 'rm -rf "${own}"' EXIT
export HOME="${own}"

record() {
  mkdir -p "$(dirname "${PROVENANCE}")"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

read_only() {
  [ "$(id -u)" != 0 ] || chown -R 0:0 "$1"
  chmod -R a+rX,go-w "$1"
}

# A pinned line's two words: what it is checked by, and its address.
pin() {
  sed -n "s/^$1 //p" "${lock}"
}

# Downloads `archive NAME` of the lock to ${own}/NAME, and fails unless it has its checksum.
archive() {
  read -r sha url <<PIN
$(pin "archive $1")
PIN
  curl -fsSL --retry 5 --retry-all-errors -o "${own}/$1" "${url}"
  echo "${sha}  ${own}/$1" | sha256sum -c - > /dev/null || fail "${url} does not have the checksum ${sha}"
  record "sound $1: ${url} (sha256 ${sha}), license in ${LICENSES}/$1"
}

license() {
  name="$1"
  shift
  mkdir -p "${LICENSES}/${name}"
  cp "$@" "${LICENSES}/${name}/"
}

# Puts a plug-in in place without its debugging symbols.
plugin() {
  mkdir -p "${VST3}"
  cp -R "$1" "${VST3}/"
  find "${VST3}/$(basename "$1")" -name '*.so' -exec strip {} + 2> /dev/null || true
  read_only "${VST3}/$(basename "$1")"
}

# The processors of the builder, of which a process is shown one and may use more
processors="$(grep -c ^processor /proc/cpuinfo)"
[ "${processors}" -le 8 ] || processors=8
export MOODY_SOUND_JOBS="${processors}"

case "${1-}" in
  packages)
    apt-get update
    # shellcheck disable=SC2086
    changes="$(apt-get install -s --no-install-recommends --no-upgrade ${PACKAGES} | grep -E '^(Inst [^ ]+ \[|Remv )' || true)"
    [ -z "${changes}" ] || fail "apt would change what the image already holds: ${changes}"
    # shellcheck disable=SC2086
    apt-get install --no-install-recommends --no-upgrade -y ${PACKAGES}
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  surge)
    lock="$(realpath "$2")"
    archive surge
    dpkg-deb -x "${own}/surge" "${own}/x"
    left="impulses_factory impulses_3rdparty wavetables_3rdparty"
    [ "${3-}" = full ] || left="${left} skins"
    for folder in ${left}; do
      rm -rf "${own}/x/usr/share/surge-xt/${folder}"
    done
    mkdir -p "${SHARED}"
    cp -R "${own}/x/usr/share/surge-xt" "${SHARED}/"
    read_only "${SHARED}/surge-xt"
    plugin "${own}/x/usr/lib/vst3/Surge XT.vst3"
    plugin "${own}/x/usr/lib/vst3/Surge XT Effects.vst3"
    license surge "${own}/x/usr/share/surge-xt/doc/copyright"
    ;;
  plugins)
    lock="$(realpath "$2")"
    mkdir "${own}/x"
    if [ "${3-}" != full ]; then
      archive cardinal
      tar -xzf "${own}/cardinal" -C "${own}/x" --no-same-owner CardinalSynth.vst3 LICENSE docs/LICENSES.md docs/LICENSE-PERMISSIONS.md
      python3 -I "$(dirname "${lock}")/cardinal_art.py" clear "${own}/x/CardinalSynth.vst3/Contents/Resources" "${own}/x/docs/LICENSES.md"
      plugin "${own}/x/CardinalSynth.vst3"
      license cardinal "${own}/x/LICENSE" "${own}/x/docs/LICENSES.md" "${own}/x/docs/LICENSE-PERMISSIONS.md"
    fi
    archive sfizz
    tar -xzf "${own}/sfizz" -C "${own}/x" --no-same-owner --strip-components 1
    if [ "${3-}" = full ]; then
      install -D -m 0755 "${own}/x/sfizz.clap" "${CLAP}/sfizz.clap"
    else
      plugin "${own}/x/sfizz.vst3"
    fi
    license sfizz "${own}/x/LICENSE"
    archive obxf
    dpkg-deb -x "${own}/obxf" "${own}/x"
    plugin "${own}/x/usr/lib/vst3/OB-Xf.vst3"
    mkdir -p "${SHARED}"
    cp -R "${own}/x/usr/share/Surge Synth Team" "${SHARED}/"
    read_only "${SHARED}/Surge Synth Team"
    license obxf "${own}/x/usr/share/Surge Synth Team/OB-Xf/doc/LICENSE"
    archive dexed
    7z x -y -bso0 -o"${own}/dx" "${own}/dexed"
    dexed="$(find "${own}/dx" -name Dexed.vst3 -type d | head -n 1)"
    [ -n "${dexed}" ] || fail "Dexed's archive has no VST3 plug-in"
    plugin "${dexed}"
    license dexed "$(find "${own}/dx" -name LICENSE | head -n 1)"
    archive chowtape
    dpkg-deb -x "${own}/chowtape" "${own}/x"
    plugin "${own}/x/usr/lib/vst3/CHOWTapeModel.vst3"
    license chowtape "${own}/x/usr/share/ChowTape/doc/copyright"
    for package in dragonfly-reverb-vst3 lsp-plugins-vst3; do
      license "${package%-vst3}" "/usr/share/doc/${package}/copyright"
      record "sound ${package%-vst3}: the distribution's ${package} $(dpkg-query -W -f '${Version}' "${package}"), license in ${LICENSES}/${package%-vst3}"
    done
    ;;
  python)
    lock="$(realpath "$2")"
    python3 -m venv "${BUILD}/opt/cutroom/venv"
    awk '/^[a-z]/ { kept = /^(numpy|pedalboard)==/ } kept' "${lock}" > "${own}/python.lock"
    "${BUILD}/opt/cutroom/venv/bin/pip" install --disable-pip-version-check --no-cache-dir --no-compile --no-deps \
      --require-hashes --only-binary :all: -r "${own}/python.lock"
    ;;
  samples)
    lock="$(realpath "$2")"
    kit="$(realpath "$3")"
    mkdir -p "${ROOT}/sfz/moody" "${ROOT}/sfz/freepats" "${LICENSES}"
    grep '^freepats ' "${lock}" | while read -r _ name sha url; do
      curl -fsSL --retry 5 --retry-all-errors -o "${own}/pack" "${url}"
      echo "${sha}  ${own}/pack" | sha256sum -c - > /dev/null || fail "${url} does not have the checksum ${sha}"
      mkdir "${own}/open"
      case "${url}" in
        *.tar.xz) tar -xJf "${own}/pack" -C "${own}/open" --no-same-owner ;;
        *) 7z x -y -bso0 -o"${own}/open" "${own}/pack" ;;
      esac
      mv "${own}"/open/* "${ROOT}/sfz/freepats/${name}"
      rm -rf "${own}/open" "${ROOT}/sfz/freepats/${name}"/*.jpg
      record "sound freepats ${name}: ${url} (sha256 ${sha}), CC0, its license and readme beside it"
    done
    cp "${kit}"/instruments/*.sfz "${ROOT}/sfz/moody/"
    mkdir "${own}/raw"
    "${PYTHON}" -I - "${lock}" "${own}/raw" << 'PY' > "${own}/curl"
import sys
from pathlib import Path
from urllib.parse import quote

lock, raw = sys.argv[1:]
sources = {}
for line in Path(lock).read_text(encoding="utf-8").splitlines():
    if line.startswith("source "):
        _, name, base = line.split(" ")
        sources[name] = base
    elif line.partition("  ")[2] and not line.startswith("#"):
        name, path = line.partition("  ")[2].split("/", 1)
        print(f'url = "{sources[name]}/{quote(path)}"\noutput = "{raw}/{name}/{path}"')
PY
    curl -fsSL --retry 5 --retry-all-errors --create-dirs --parallel --parallel-max 16 --config "${own}/curl"
    grep -E '^[0-9a-f]{64}  ' "${lock}" > "${own}/sums"
    (cd "${own}/raw" && sha256sum --quiet --strict -c "${own}/sums") || fail "a recording is missing or does not have the checksum ${lock} gives it"
    export PYTHONPATH="${kit}" PYTHONDONTWRITEBYTECODE=1 MOODY_SOUND_LIBRARIES="${ROOT}"
    "${PYTHON}" -s -m moody_sound.libraries.prepare samples "${kit}/instruments/samples.txt" "${own}/raw" "${ROOT}/sfz/moody/samples"
    "${PYTHON}" -s -m moody_sound.libraries.prepare recorded "${ROOT}/sfz/recorded"
    "${PYTHON}" -s -m moody_sound.libraries.prepare sources "${ROOT}/SOURCES.md"
    if [ -d "${VST3}/CardinalSynth.vst3" ]; then
      mkdir -p "${ROOT}/rack"
      cp "${kit}"/instruments/rack/*.vcv "${ROOT}/rack/"
    fi
    if [ -d "${VST3}/Granade.vst3" ]; then
      license granade "$(dirname "${lock}")/granade.patch" "$(dirname "${lock}")/build.sh" "$(dirname "${lock}")/build.lock"
    fi
    read_only "${ROOT}"
    grep '^source ' "${lock}" | while read -r _ name base; do
      record "sound ${name} (CC0): $(grep -c "  ${name}/" "${lock}") recordings of ${base}, each at its sha256 in sound.lock, made into ${ROOT}/sfz/moody/samples"
    done
    ;;
  index)
    kit="$(realpath "$2")"
    for compiler in cc gcc clang; do
      ! command -v "${compiler}" > /dev/null || break
    done
    "${compiler}" -O2 -Wall -shared -fPIC -o "${ROOT}/steady.so" "${kit}/moody_sound/libraries/steady.c"
    PYTHONPATH="${kit}" PYTHONDONTWRITEBYTECODE=1 "${PYTHON}" -s -m moody_sound.libraries.prepare index
    read_only "${ROOT}"
    ;;
  web)
    sources="$(realpath "$2")"
    (cd "${sources}" && npm ci --ignore-scripts --no-audit --no-fund && node --experimental-strip-types scripts/soundmap.ts "$3/web")
    rm -rf "${sources}/node_modules"
    ;;
  kit)
    for file in ${WEB}; do
      [ -s "$2/web/${file}" ] || fail "the web kit has no ${file}, which moody-sound inline and maps need"
    done
    read_only "$2"
    chmod 0755 "$2/moody-sound"
    ln -sf "$2/moody-sound" "${DESTDIR-}/usr/local/bin/moody-sound"
    ;;
  verify)
    mkdir -p "${CLAP}"
    find "${VST3}" "${CLAP}" -name '*.so' -o -name '*.clap' -type f | while read -r file; do
      missing="$(ldd "${file}" | grep 'not found' || true)"
      [ -z "${missing}" ] || fail "${file} links what is not here: ${missing}"
    done
    art="$(find "${VST3}" -path '*/Resources/PluginManifests' -prune)"
    if [ -n "${art}" ]; then
      python3 -I "$(dirname "$0")/cardinal_art.py" check "$(dirname "${art}")" "${LICENSES}/cardinal/LICENSES.md" || fail "a picture is here that may not be handed on"
    fi
    [ -s "${ROOT}/SOURCES.md" ] || fail "there is no ${ROOT}/SOURCES.md"
    if [ -z "${2-}" ]; then
      [ -z "$(find "${VST3}" "${CLAP}" -name 'Cardinal*')" ] || fail "Cardinal has nothing to show in the window a person would open here"
      exit 0
    fi
    PYTHONPATH="$(realpath "$2")" PYTHONDONTWRITEBYTECODE=1 "${PYTHON}" -s -m moody_sound.libraries.prepare verify
    ;;
  test)
    python3 -m venv "${own}/pip"
    "${own}/pip/bin/pip" install --disable-pip-version-check --no-cache-dir --no-compile --no-deps --require-hashes \
      --only-binary :all: --target "${own}/pytest" -r "$4"
    PYTHONPATH="$(realpath "$2"):${own}/pytest" PYTHONDONTWRITEBYTECODE=1 "${PYTHON}" -s -m pytest -q -n 4 -rs --durations=5 \
      -p no:cacheprovider --basetemp "${own}/made" "$3" > "${own}/said" 2>&1 || { cat "${own}/said"; fail "a test failed"; }
    cat "${own}/said"
    ! grep -q '^SKIPPED' "${own}/said" || fail "a test was skipped"
    ;;
  *)
    sed -n 's/^#     install.sh/usage: install.sh/p' "$0" >&2
    exit 2
    ;;
esac
