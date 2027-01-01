#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Puts the sound libraries on a machine, one step per layer, each run once as
# the image is built (sandbox.py, `with_sound` for the agent's workspace and
# `with_plugins` for SoundCraft):
#
#     install.sh packages [build]
#     install.sh surge LOCK [full]
#     install.sh plugins LOCK [full]
#     install.sh built LOCK
#     install.sh unbuild
#     install.sh python PYTHON_LOCK
#     install.sh samples LOCK KIT
#     install.sh index KIT
#     install.sh web SOURCES KIT
#     install.sh kit KIT
#     install.sh verify [KIT]
#
# - `packages`, through `selkies-privileged-files run` as every package layer
#   on the base image is: Dragonfly Reverb and LSP Plugins, which the
#   distribution builds, and the libraries the other plug-ins link. Nothing
#   already on the image is upgraded or removed, and the step fails where apt
#   would. With `build` it is the compilers and headers of `built`, which
#   `unbuild` takes off again.
# - `surge`: Surge XT and its effects with its patches, out of the release's
#   Debian package. Its collection of other people's wavetables and its skins
#   are for a person to browse, and a patch carries its own, so they are left
#   out unless `full`, which takes the skins; impulses, which this version
#   cannot use, are left out always.
# - `plugins`: Cardinal, sfizz, OB-Xf, Dexed, and CHOW Tape Model, the VST3
#   plug-ins of each release. `full` adds Cardinal's effect, which shares its
#   resources with the synthesizer.
# - `built`: Shortcircuit XT, PaulXStretch, and Granade, which have no release
#   for Linux that lasts, from the commits LOCK pins. About 30 minutes of four
#   processors, and nothing of it stays but the plug-ins.
# - `python`: the Cut Room's NumPy and Pedalboard in an environment of its own
#   in `BUILD`, by the hashes of PYTHON_LOCK, for a machine without the Cut
#   Room. The steps after it use that one where it is there.
# - `samples`: the SFZ instruments. FreePats' as they are; the recordings
#   ours play, made by `moody_sound.libraries.prepare` from the files LOCK
#   names, which are removed again; and the SFZ of the recordings in
#   /opt/cutroom/instruments, which have to be there.
# - `index`: has every patch play a note and writes down what it measured,
#   over 4,000 of them, minutes of every processor there is.
# - `web`: builds the kit a page loads (moody/web/src/soundmap) into KIT/web.
#   SOURCES holds that folder as the repository has it, and a package-lock.json
#   of the bundler alone.
# - `kit`: KIT, this folder as the image was given it, made read-only, with
#   `moody-sound` on PATH. It fails where the page kit is not in it.
# - `verify`: fails the build unless each instrument and effect that is there
#   renders a note that is heard. Without KIT, on a machine that only holds the
#   plug-ins, it fails unless each finds every library it links.
#
# Everything lands at the same paths on both machines: /usr/lib/vst3,
# /usr/share/surge-xt, and /opt/sound, with each part's license in
# /opt/sound/licenses. What was installed is listed in
# /opt/cutroom/provenance.txt, which `cutroom versions` prints. DESTDIR is put
# before every path that is written, as `make install` takes it.
set -eu

ROOT="${DESTDIR-}/opt/sound"
VST3="${DESTDIR-}/usr/lib/vst3"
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
TOOLS="build-essential cmake ninja-build git pkg-config python3 python3-venv libasound2-dev libjack-jackd2-dev libcurl4-openssl-dev
  libfreetype-dev libfontconfig1-dev libx11-dev libxcomposite-dev libxcursor-dev libxext-dev libxinerama-dev libxrandr-dev
  libxrender-dev libglu1-mesa-dev libgl1-mesa-dev libglew-dev libglfw3-dev libfftw3-dev libxcb-cursor-dev libxcb-keysyms1-dev
  libxcb-util-dev libxkbcommon-dev libxkbcommon-x11-dev clang lld"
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

# Checks out `commit NAME` of the lock in ${own}/NAME, with the commits its submodules are pinned to.
checkout() {
  read -r commit url <<PIN
$(pin "commit $1")
PIN
  git init -q "${own}/$1"
  git -C "${own}/$1" fetch -q --depth 1 "${url}" "${commit}"
  git -C "${own}/$1" -c advice.detachedHead=false checkout -q FETCH_HEAD
  [ "$(git -C "${own}/$1" rev-parse HEAD)" = "${commit}" ] || fail "${url} did not give ${commit}"
  git -C "${own}/$1" submodule -q update --init --recursive --depth 1
  record "sound $1: ${url} at ${commit}, built here, license in ${LICENSES}/$1"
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

case "${1-}" in
  packages)
    wanted="${PACKAGES}"
    if [ "${2-}" = build ]; then
      mkdir -p "${BUILD}"
      dpkg-query -W -f '${binary:Package}\n' | sort > "${BUILD}/packages"
      wanted="${TOOLS}"
    fi
    apt-get update
    # shellcheck disable=SC2086
    changes="$(apt-get install -s --no-install-recommends --no-upgrade ${wanted} | grep -E '^(Inst [^ ]+ \[|Remv )' || true)"
    [ -z "${changes}" ] || fail "apt would change what the image already holds: ${changes}"
    # shellcheck disable=SC2086
    apt-get install --no-install-recommends --no-upgrade -y ${wanted}
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  unbuild)
    dpkg-query -W -f '${binary:Package}\n' | sort | comm -13 "${BUILD}/packages" - > "${own}/added"
    xargs -r apt-get purge -y < "${own}/added"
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
    archive cardinal
    wanted="CardinalSynth.vst3"
    [ "${3-}" != full ] || wanted="${wanted} CardinalFX.vst3/Contents/x86_64-linux"
    # shellcheck disable=SC2086
    tar -xzf "${own}/cardinal" -C "${own}/x" --no-same-owner ${wanted} LICENSE docs/LICENSES.md docs/LICENSE-PERMISSIONS.md
    plugin "${own}/x/CardinalSynth.vst3"
    if [ "${3-}" = full ]; then
      ln -s ../../CardinalSynth.vst3/Contents/Resources "${own}/x/CardinalFX.vst3/Contents/Resources"
      plugin "${own}/x/CardinalFX.vst3"
    fi
    license cardinal "${own}/x/LICENSE" "${own}/x/docs/LICENSES.md" "${own}/x/docs/LICENSE-PERMISSIONS.md"
    archive sfizz
    tar -xzf "${own}/sfizz" -C "${own}/x" --no-same-owner --strip-components 1
    plugin "${own}/x/sfizz.vst3"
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
  built)
    lock="$(realpath "$2")"
    jobs="$(nproc)"
    checkout shortcircuit
    cmake -S "${own}/shortcircuit" -B "${own}/sc" -GNinja -DCMAKE_BUILD_TYPE=Release -DCMAKE_UNITY_BUILD=TRUE \
      -DSCXT_BUILD_STANDALONE=OFF -DSCXT_BUILD_AUV2=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5
    ninja -j "${jobs}" -C "${own}/sc" scxt_clapfirst_vst3
    plugin "$(find "${own}/sc" -name 'Shortcircuit XT.vst3' | head -n 1)"
    license shortcircuit "${own}/shortcircuit/LICENSE.md" "${own}/shortcircuit/README.md"
    rm -rf "${own}/sc" "${own}/shortcircuit"

    checkout paulxstretch
    cmake -S "${own}/paulxstretch" -B "${own}/px" -GNinja -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
    cmake --build "${own}/px" --target PaulXStretch_VST3 -j "${jobs}"
    plugin "$(find "${own}/px" -name 'PaulXStretch.vst3' | head -n 1)"
    license paulxstretch "${own}/paulxstretch/LICENSE"
    rm -rf "${own}/px" "${own}/paulxstretch"

    checkout granade
    # For any processor and not the builder's own, without a browser and the network in it, and with its data beside it
    data="/usr/lib/vst3/Granade.vst3/Contents/data"
    sed -i 's/-march=native/-march=x86-64-v2/' "${own}/granade/src/CMakeLists.txt" "${own}/granade/src/build.sh"
    sed -i -e 's/set(CMAKE_BUILD_TYPE Debug)/set(CMAKE_BUILD_TYPE Release)/' -e 's/NEEDS_CURL TRUE.*/NEEDS_CURL FALSE/' \
      -e 's/NEEDS_WEB_BROWSER TRUE.*/NEEDS_WEB_BROWSER FALSE/' \
      -e "s|^  \"DATA_DIR=.*|  JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 \"DATA_DIR=\\\\\"${data}\\\\\"\"|" \
      "${own}/granade/src/CMakeLists.txt"
    (cd "${own}/granade/src" && bash ./build.sh target:vst config:release) || echo "sound: Granade's script goes on to package a program that is not wanted here"
    made="$(find "${own}/granade" -name 'Granade.vst3' -type d | head -n 1)"
    [ -n "${made}" ] || fail "Granade was not built"
    plugin "${made}"
    rm -rf "${VST3}/Granade.vst3/Contents/data"
    mkdir -p "${VST3}/Granade.vst3/Contents/data"
    cp "$(find "${own}/granade" -name test_atlas.png | head -n 1)" "${VST3}/Granade.vst3/Contents/data/"
    read_only "${VST3}/Granade.vst3"
    license granade "${own}/granade/LICENSE"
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
    find "${VST3}" -name '*.so' | while read -r file; do
      missing="$(ldd "${file}" | grep 'not found' || true)"
      [ -z "${missing}" ] || fail "${file} links what is not here: ${missing}"
    done
    [ -n "${2-}" ] || exit 0
    PYTHONPATH="$(realpath "$2")" PYTHONDONTWRITEBYTECODE=1 "${PYTHON}" -s -m moody_sound.libraries.prepare verify
    ;;
  *)
    sed -n 's/^#     install.sh/usage: install.sh/p' "$0" >&2
    exit 2
    ;;
esac
