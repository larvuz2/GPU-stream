#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Puts Bloodshot on the agent's workspace, one step per layer, each run once as the image is built
# (sandbox.py, `with_bloodshot`):
#
#     install.sh packages
#     install.sh engine LOCK
#     install.sh kit KIT
#     install.sh prove KIT
#
# - `packages`, through `selkies-privileged-files run` as every package layer on the base image is:
#   the compiler (Clang 20 for C23 `#embed`, LLD), `glslc`, what a film links, the software Vulkan
#   driver it renders through on a machine with no GPU, and the fonts it sets type in. Nothing
#   already on the image is upgraded or removed, and the step fails where apt would: the shared Mesa
#   driver must stay at its version, and `util-linux` cannot be upgraded under fakeroot. The headers
#   in `HEADERS` depend, through GLib, on a newer `util-linux` or ICU, so their packages are only
#   downloaded, without their dependencies, into `DEBS`, for `engine` to unpack; their libraries are
#   the image's own.
# - `engine`: everything LOCK (bloodshot.lock) pins, into /opt/bloodshot, read-only:
#   - engine/: the upstream commit, fetched by its hash, so git checks what arrives, without its
#     history, with the Blood 0.0.23 toolchain and packages its own scripts/install-toolchain.sh
#     downloads and checks. That compiler stays inside the engine: `blood` on PATH is left alone.
#     With it are moody-cc (cc.sh, beside LOCK), moody-commit, and moody-catalog, upstream's catalog
#     search, built here so a session does not wait for it.
#   - native/: wgpu-native and FFmpeg 8, each checked against its SHA-256 before it is unpacked, and
#     the headers of `DEBS` with the links a linker finds the image's libraries by. All are found by the paths `moody-bloodshot` gives, never through ld.so.conf or /usr/local, so the
#     image's own FFmpeg stays the one every other program loads.
# - `kit`: KIT, this folder as the image was given it, made read-only, with `moody-bloodshot` on PATH.
# - `prove`: fails the build unless the session's user, with an empty home and Blood kept offline, can
#   make a film from the `TEMPLATE` template, check it, and render its draft into an H.264 and AAC mp4.
#
# What was installed is listed in /opt/cutroom/provenance.txt, which `cutroom versions` prints.
set -eu

PREFIX="${MOODY_BLOODSHOT_PREFIX:-/opt/bloodshot}"
ENGINE="${PREFIX}/engine"
NATIVE="${PREFIX}/native"
PROVENANCE="${MOODY_BLOODSHOT_PROVENANCE:-/opt/cutroom/provenance.txt}"
REPOSITORY="https://github.com/anomalyco/bloodshot.git"
TEMPLATE="explainer"
# Where `packages` leaves the header packages for `engine`
DEBS="${MOODY_BLOODSHOT_DEBS:-/var/tmp/bloodshot-debs}"
# Headers a film compiles against whose packages apt cannot install without upgrading the image's
HEADERS="libcairo2-dev libfontconfig-dev libharfbuzz-dev libicu-dev"
# The image's runtime libraries those headers are of, each as the name a linker asks for and its file
LINKS="libcairo.so:libcairo.so.2 libfontconfig.so:libfontconfig.so.1 libharfbuzz.so:libharfbuzz.so.0"

fail() {
  echo "bloodshot: $*" >&2
  exit 1
}

# What a step runs as root keeps its caches in a home of its own: in the session user's they would
# leave `.cache` root's, and no program of the session could write there.
own_home="$(mktemp -d)"
trap 'rm -rf "${own_home}"' EXIT
export HOME="${own_home}" XDG_CACHE_HOME="${own_home}/.cache"

record() {
  mkdir -p "$(dirname "${PROVENANCE}")"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

read_only() {
  [ "$(id -u)" != 0 ] || chown -R 0:0 "$1"
  chmod -R a+rX,a-w "$1"
}

# The words after NAME on its line of the lock.
pin() {
  sed -n "s/^$1 //p" "${lock}"
}

# Download URL to FILE, and fail unless its SHA-256 is the third argument.
fetch() {
  curl -fsSL --retry 3 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c - > /dev/null || fail "$1 does not have the checksum $3"
}

case "${1-}" in
  packages)
    set -- ca-certificates curl git unzip xz-utils clang-20 lld-20 glslc mesa-vulkan-drivers libvulkan1 \
      libcairo2 libfontconfig1 libharfbuzz0b zlib1g-dev libfribidi-dev libfreetype-dev libpng-dev libexif-dev \
      libglu1-mesa-dev libwayland-dev libxcb1-dev libxcb-randr0-dev libxkbcommon-dev \
      fontconfig fonts-noto-core fonts-dejavu-core fonts-liberation2
    apt-get update
    changes="$(apt-get install -s --no-install-recommends --no-upgrade "$@" | grep -E '^(Inst [^ ]+ \[|Remv )' || true)"
    [ -z "${changes}" ] || fail "apt would change what the image already holds: ${changes}"
    apt-get install --no-install-recommends --no-upgrade -y "$@"
    mkdir -p "${DEBS}"
    for package in ${HEADERS}; do
      (cd "${DEBS}" && apt-get download "${package}")
    done
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  engine)
    lock="$2"
    commit="$(pin bloodshot)"
    read -r wgpu_tag wgpu_sha <<PIN
$(pin wgpu)
PIN
    read -r ffmpeg_tag ffmpeg_name ffmpeg_sha <<PIN
$(pin ffmpeg)
PIN
    mkdir -p "${ENGINE}" "${NATIVE}/bin" "${NATIVE}/lib" "${NATIVE}/include"
    git -C "${ENGINE}" init -q
    git -C "${ENGINE}" fetch -q --depth 1 "${REPOSITORY}" "${commit}"
    git -C "${ENGINE}" -c advice.detachedHead=false checkout -q FETCH_HEAD
    [ "$(git -C "${ENGINE}" rev-parse HEAD)" = "${commit}" ] || fail "${REPOSITORY} did not give ${commit}"
    rm -rf "${ENGINE}/.git"
    bash "${ENGINE}/scripts/install-toolchain.sh"
    toolchain="$(echo "${ENGINE}"/.toolchain/blood-*/bin)"
    [ -x "${toolchain}/blood" ] && [ -s "${toolchain}/std-store/sysroot.k2" ] || fail "install-toolchain.sh left no toolchain"
    cp "$(dirname "${lock}")/cc.sh" "${ENGINE}/moody-cc"
    chmod 0755 "${ENGINE}/moody-cc"
    printf '%s\n' "${commit}" > "${ENGINE}/moody-commit"

    download="$(mktemp -d)"
    wgpu_url="https://github.com/gfx-rs/wgpu-native/releases/download/${wgpu_tag}/wgpu-linux-x86_64-release.zip"
    fetch "${wgpu_url}" "${download}/wgpu.zip" "${wgpu_sha}"
    unzip -q "${download}/wgpu.zip" -d "${download}/wgpu"
    cp -R "${download}/wgpu/include/." "${NATIVE}/include/"
    cp "${download}/wgpu/lib/libwgpu_native.so" "${NATIVE}/lib/"
    ffmpeg_url="https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/${ffmpeg_tag}/${ffmpeg_name}"
    fetch "${ffmpeg_url}" "${download}/ffmpeg.tar.xz" "${ffmpeg_sha}"
    mkdir "${download}/ffmpeg"
    tar -xJf "${download}/ffmpeg.tar.xz" -C "${download}/ffmpeg" --strip-components 1 --no-same-owner
    cp -R "${download}/ffmpeg/include/." "${NATIVE}/include/"
    cp -P "${download}/ffmpeg/lib/"*.so* "${NATIVE}/lib/"
    cp "${download}/ffmpeg/bin/ffmpeg" "${download}/ffmpeg/bin/ffprobe" "${NATIVE}/bin/"
    cp "${download}/ffmpeg/LICENSE.txt" "${NATIVE}/FFmpeg-LICENSE.txt"

    for package in ${HEADERS}; do
      dpkg-deb -x "${DEBS}/${package}"_*.deb "${download}/headers" || fail "packages left no ${package} in ${DEBS}"
    done
    cp -R "${download}/headers/usr/include/." "${NATIVE}/include/"
    for link in ${LINKS}; do
      library="/usr/lib/$(uname -m)-linux-gnu/${link#*:}"
      [ -e "${library}" ] || fail "the image holds no ${library}"
      ln -sf "${library}" "${NATIVE}/lib/${link%:*}"
    done
    rm -rf "${DEBS}"
    rm -rf "${download}"

    build="$(mktemp -d)"
    (cd "${ENGINE}" && HOME="${build}" BLOOD_CACHE_DIR="${build}/cache" BLOOD_OFFLINE=1 \
      BLOOD_STD_STORE="${toolchain}/std-store" BLOOD_CC="${ENGINE}/moody-cc" \
      "${toolchain}/blood" build tools.catalog.main -o "${ENGINE}/moody-catalog") || fail "upstream's catalog does not build"
    rm -rf "${build}"
    read_only "${ENGINE}"
    read_only "${NATIVE}"
    record "Bloodshot ${commit} (MIT, Copyright (c) 2026 Anomaly): ${REPOSITORY}, in ${ENGINE}, with $("${toolchain}/blood" --version | cut -d ' ' -f 1-2) of its own"
    record "Bloodshot's libraries in ${NATIVE}: wgpu-native ${wgpu_tag} (MIT or Apache-2.0) ${wgpu_url} sha256 ${wgpu_sha}"
    record "Bloodshot's headers in ${NATIVE}, unpacked from the distribution's ${HEADERS}"
    record "Bloodshot's libraries in ${NATIVE}: FFmpeg (GPL) ${ffmpeg_url} sha256 ${ffmpeg_sha}"
    ;;
  kit)
    kit="$2"
    read_only "${kit}"
    chmod 0555 "${kit}/moody-bloodshot"
    ln -sf "${kit}/moody-bloodshot" /usr/local/bin/moody-bloodshot
    ;;
  prove)
    kit="$2"
    work="$(mktemp -d)"
    home="$(mktemp -d)"
    chmod 0777 "${work}" "${home}"
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=${home} XDG_CACHE_HOME=${home}/.cache BLOOD_OFFLINE=1"
    (cd "${work}" && ${as_user} moody-bloodshot new proof --from "${TEMPLATE}") || fail "moody-bloodshot new made no film"
    (cd "${work}" && ${as_user} moody-bloodshot check proof) || fail "the ${TEMPLATE} template's film does not pass its check"
    (cd "${work}" && ${as_user} moody-bloodshot render proof --draft) || fail "the ${TEMPLATE} template's film does not render"
    film="${work}/bloodshot/proof/out/proof.mp4"
    codecs="$(LD_LIBRARY_PATH="${NATIVE}/lib" "${NATIVE}/bin/ffprobe" -v error -show_entries stream=codec_name -of csv=p=0 "${film}" | sort | tr '\n' ' ')"
    [ "${codecs}" = "aac h264 " ] || fail "the proof's film holds ${codecs:-nothing}, not H.264 and AAC"
    record "Bloodshot kit in ${kit}: the ${TEMPLATE} template checks and renders a draft of $(wc -c < "${film}") bytes"
    rm -rf "${work}" "${home}"
    for made in .config .cache; do
      if [ -e "/home/ubuntu/${made}" ] && [ "$(stat -c %u "/home/ubuntu/${made}")" != "1000" ]; then
        fail "/home/ubuntu/${made} is not the session user's"
      fi
    done
    ;;
  *)
    echo "usage: install.sh packages | engine LOCK | kit KIT | prove KIT" >&2
    exit 2
    ;;
esac
