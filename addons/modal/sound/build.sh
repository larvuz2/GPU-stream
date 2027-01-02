#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Compiles the plug-ins that have no release for Linux that lasts, for
# SoundCraft alone: Shortcircuit XT, PaulXStretch, and Granade, from the commits
# build.lock pins, each with what its submodules pin. Run once as the image is
# built, in one layer of its own under everything else (sandbox.py,
# `with_plugins`), since it takes a quarter of an hour:
#
#     build.sh tools
#     build.sh plugins LOCK
#     build.sh clean
#
# - `tools`, through `selkies-privileged-files run`: the compilers and headers,
#   from Ubuntu's snapshot of the minute the base image was made, whose
#   versions are the ones that fit the libraries it holds. Today's would have
#   apt upgrade the C library, Mesa, and more under the application. The step
#   fails where apt would change anything that is there. It makes the plug-ins'
#   folders too: the packages that follow are unpacked by the user this step
#   runs as, into folders that have to be that user's.
# - `plugins`: the three, with their licenses in /opt/sound/licenses. They are
#   built for any x86-64 processor since 2009, without a browser or the network
#   in them. Shortcircuit XT is its CLAP plug-in, which its VST3 one only
#   wraps. granade.patch has Granade bounce in SoundCraft without ending it. It
#   is built without JUCE's parameter for every MIDI controller: SoundCraft
#   hands those over at 0, and Granade turns its own knobs by them.
# - `clean`, privileged again: takes off every package `tools` added.
#
# What the base lacks for running them, install.sh's `packages` adds.
set -eu
# What one step sorts, a later one compares.
export LC_ALL=C

VST3=/usr/lib/vst3
CLAP=/usr/lib/clap
LICENSES=/opt/sound/licenses
PROVENANCE=/opt/cutroom/provenance.txt
BUILD=/var/tmp/moody-sound-build
TOOLS="build-essential cmake ninja-build git pkg-config python3 python3-venv libasound2-dev libjack-jackd2-dev libcurl4-openssl-dev
  libfreetype-dev libfontconfig1-dev libx11-dev libxcomposite-dev libxcursor-dev libxext-dev libxinerama-dev libxrandr-dev
  libxrender-dev libglu1-mesa-dev libgl1-mesa-dev libglew-dev libglfw3-dev libfftw3-dev libxcb-cursor-dev libxcb-keysyms1-dev
  libxcb-util-dev libxkbcommon-dev libxkbcommon-x11-dev clang lld"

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

# A pinned line's two words: its commit, and its address.
pin() {
  sed -n "s/^$1 //p" "${lock}"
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
  tools)
    made="$(date -u -d "@$(stat -c %Y /var/lib/dpkg/status)" +%Y%m%dT%H%M%SZ)"
    mkdir -p "${BUILD}" "${VST3}" "${CLAP}"
    dpkg-query -W -f '${binary:Package}\n' | sort > "${BUILD}/packages"
    apt-get update -S "${made}"
    # shellcheck disable=SC2086
    changes="$(apt-get install -s -S "${made}" --no-install-recommends --no-upgrade ${TOOLS} | grep -E '^(Inst [^ ]+ \[|Remv )' || true)"
    [ -z "${changes}" ] || fail "apt would change what the image already holds: ${changes}"
    # shellcheck disable=SC2086
    apt-get install -S "${made}" --no-install-recommends --no-upgrade -y ${TOOLS}
    ;;
  plugins)
    lock="$(realpath "$2")"
    jobs="$(grep -c ^processor /proc/cpuinfo)"
    [ "${jobs}" -le 10 ] || jobs=10
    checkout shortcircuit
    # From its own folder, where it asks Git for the commit its version names
    (cd "${own}/shortcircuit" && cmake -S . -B "${own}/sc" -GNinja -DCMAKE_BUILD_TYPE=Release -DCMAKE_UNITY_BUILD=TRUE \
      -DSCXT_BUILD_STANDALONE=OFF -DSCXT_BUILD_AUV2=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5)
    ninja -j "${jobs}" -C "${own}/sc" scxt_clapfirst_clap
    install -D -m 0755 "$(find "${own}/sc" -name 'Shortcircuit XT.clap' -type f | head -n 1)" "${CLAP}/Shortcircuit XT.clap"
    strip "${CLAP}/Shortcircuit XT.clap"
    license shortcircuit "${own}/shortcircuit/LICENSE" "${own}/shortcircuit/README.md"
    rm -rf "${own}/sc" "${own}/shortcircuit"

    checkout paulxstretch
    # Ninja finds JUCE's own first build out of date for ever on the image builder's file system, and Make does not
    cmake -S "${own}/paulxstretch" -B "${own}/px" -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
    cmake --build "${own}/px" --target PaulXStretch_VST3 -j "${jobs}"
    plugin "$(find "${own}/px" -name 'PaulXStretch.vst3' | head -n 1)"
    license paulxstretch "${own}/paulxstretch/LICENSE"
    rm -rf "${own}/px" "${own}/paulxstretch"

    checkout granade
    git -C "${own}/granade" apply "$(dirname "${lock}")/granade.patch"
    # For any processor and not the builder's own, without a browser and the network in it, and with its data beside it
    data="/usr/lib/vst3/Granade.vst3/Contents/data"
    sed -i 's/-march=native/-march=x86-64-v2/' "${own}/granade/src/CMakeLists.txt" "${own}/granade/src/build.sh"
    sed -i -e 's/set(CMAKE_BUILD_TYPE Debug)/set(CMAKE_BUILD_TYPE Release)/' -e 's/NEEDS_CURL TRUE.*/NEEDS_CURL FALSE/' \
      -e 's/NEEDS_WEB_BROWSER TRUE.*/NEEDS_WEB_BROWSER FALSE/' \
      -e "s|^  \"DATA_DIR=.*|  JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 JUCE_VST3_EMULATE_MIDI_CC_WITH_PARAMETERS=0 \"DATA_DIR=\\\\\"${data}\\\\\"\"|" \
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
  clean)
    dpkg-query -W -f '${binary:Package}\n' | sort | comm -13 "${BUILD}/packages" - > "${own}/added"
    xargs -r apt-get purge -y < "${own}/added"
    apt-get clean
    rm -rf /var/lib/apt/lists/* "${BUILD}"
    ;;
  *)
    echo "usage: build.sh tools | plugins LOCK | clean" >&2
    exit 2
    ;;
esac
