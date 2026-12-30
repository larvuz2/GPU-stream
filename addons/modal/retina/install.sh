#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Puts Retina on the agent's workspace, one step per layer, each run once as the image is built
# (sandbox.py, `with_retina`), after Bloodshot, whose Blood 0.0.23 compiler it uses:
#
#     install.sh packages
#     install.sh engine LOCK
#     install.sh kit KIT
#     install.sh prove KIT
#
# - `packages`, through `selkies-privileged-files run` as every package layer on the base image is: the
#   C compiler Blood links with and the software Vulkan driver. What the image has stays at its version.
# - `engine`: what LOCK (retina.lock) pins, each file checked against its SHA-256, into /opt/retina,
#   read-only:
#   - engine/: the upstream commit with cpu.patch (beside LOCK) applied without fuzz, its shaders
#     compiled to SPIR-V with the Vulkan SDK's glslang, spirv-opt, and spirv-val, which are then
#     dropped, and upstream's LICENSE, THIRD_PARTY.md, and LICENSES/.
#   - oidn/: Open Image Denoise's core, CPU device, and TBB libraries, and its license files.
#   - seed/: the Blood packages the engine depends on, fetched and checked against package.lock, so a
#     session compiles with no network.
# - `kit`: KIT, this folder as the image was given it, made read-only, with `moody-retina` on PATH. It
#   fails the build unless Mesa's software driver offers VK_KHR_ray_query. No compile cache is warmed:
#   Blood keys its cache by the source tree's path and file identity, which a session's tree never shares
#   with a build step's.
# - `prove`: fails the build unless the session's user, with an empty home, can make a film from each
#   template and check it, and render one into an H.264 mp4. `characters` is left out, as its check alone
#   takes over a minute on 4 cores; test_retina.py checks it where the engine is installed.
#
# What was installed is listed in /opt/cutroom/provenance.txt, which `cutroom versions` prints.
#
# The environment may move every part, for a trial outside the image: MOODY_RETINA_PREFIX (/opt/retina),
# MOODY_RETINA_PROVENANCE, MOODY_RETINA_BIN (/usr/local/bin), MOODY_RETINA_TOOLCHAIN (the Blood bin
# folder), and MOODY_RETINA_AS (the command that drops to the session's user; empty stays).
set -eu

PREFIX="${MOODY_RETINA_PREFIX:-/opt/retina}"
ENGINE="${PREFIX}/engine"
OIDN="${PREFIX}/oidn"
SEED="${PREFIX}/seed"
BIN="${MOODY_RETINA_BIN:-/usr/local/bin}"
PROVENANCE="${MOODY_RETINA_PROVENANCE:-/opt/cutroom/provenance.txt}"
AS_USER="${MOODY_RETINA_AS-setpriv --reuid=1000 --regid=1000 --init-groups}"
SHADERS=18

fail() {
  echo "retina: $*" >&2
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

# Download what the lock pins under NAME to FILE, and fail unless it has the SHA-256 beside it.
fetch() {
  read -r url sha <<PIN
$(pin "$1")
PIN
  [ -n "${url}" ] || fail "the lock pins no $1"
  curl -fsSL --retry 3 -o "$2" "${url}"
  echo "${sha}  $2" | sha256sum -c - > /dev/null || fail "${url} does not have the checksum ${sha}"
}

# The bin folder of the Blood 0.0.23 compiler Bloodshot's installer put on the image.
toolchain() {
  if [ -n "${MOODY_RETINA_TOOLCHAIN:-}" ]; then
    echo "${MOODY_RETINA_TOOLCHAIN}"
    return
  fi
  for bin in /opt/bloodshot/engine/.toolchain/blood-0.0.23-*/bin; do
    [ -x "${bin}/blood" ] && [ -s "${bin}/std-store/sysroot.k2" ] && echo "${bin}" && return
  done
  fail "no Blood 0.0.23 compiler: Retina is installed after Bloodshot (sandbox.py, with_retina)"
}

# Run a command of the kit as the session's user, with `home` as its empty home.
session() {
  ${AS_USER} env HOME="${home}" XDG_CACHE_HOME="${home}/.cache" MOODY_RETINA_ENGINE="${ENGINE}" \
    MOODY_RETINA_TOOLCHAIN="$(toolchain)" "$@"
}

# A folder the session's user can write.
scratch() {
  dir="$(mktemp -d)"
  chmod 0777 "${dir}"
  echo "${dir}"
}

case "${1-}" in
  packages)
    apt-get update
    apt-get install --no-install-recommends --no-upgrade -y \
      ca-certificates curl xz-utils git patch util-linux python3 clang-20 binutils libc6-dev \
      libvulkan1 mesa-vulkan-drivers fonts-dejavu-core
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  engine)
    lock="$2"
    blood="$(toolchain)"
    [ -s "$(dirname "${lock}")/cpu.patch" ] || fail "cpu.patch is not beside the lock"
    patch_file="$(cd "$(dirname "${lock}")" && pwd)/cpu.patch"
    download="$(mktemp -d)"
    build="$(mktemp -d)"
    mkdir -p "${ENGINE}/shaders" "${OIDN}/lib" "${SEED}"

    fetch retina "${download}/retina.tar.gz"
    mkdir "${download}/retina"
    tar -xzf "${download}/retina.tar.gz" -C "${download}/retina" --strip-components 1 --no-same-owner
    patch -d "${download}/retina" -p1 --fuzz=0 --forward < "${patch_file}" || fail "cpu.patch does not apply to the pinned source"

    fetch vulkan-sdk "${download}/sdk.tar.xz"
    mkdir "${download}/sdk"
    tar -xJf "${download}/sdk.tar.xz" -C "${download}/sdk" --strip-components 3 --no-same-owner --wildcards \
      '*/x86_64/bin/glslang' '*/x86_64/bin/spirv-opt' '*/x86_64/bin/spirv-val'
    # The archive's paths are VERSION/x86_64/bin/NAME: three components off leaves the programs
    (cd "${download}/retina" && PATH="${download}/sdk:${PATH}" sh shaders/compile.sh "${download}/spv") \
      || fail "a shader does not compile"
    compiled="$(find "${download}/spv" -name '*.spv' -size +0 | wc -l)"
    [ "${compiled}" -eq "${SHADERS}" ] || fail "${compiled} shaders compiled, not ${SHADERS}"

    cp -R "${download}/retina/package.blood" "${download}/retina/package.lock" "${download}/retina/src" \
      "${download}/retina/LICENSE" "${download}/retina/THIRD_PARTY.md" "${download}/retina/LICENSES" "${ENGINE}/"
    cp "${download}/spv/"*.spv "${ENGINE}/shaders/"
    patched="$(sha256sum "${patch_file}" | cut -d ' ' -f 1)"
    source="$(pin retina)"
    commit="${source%% *}"
    commit="${commit##*/}"
    commit="${commit%.tar.gz}"
    printf '%s\n' "${commit}+cpu.patch:${patched}" > "${ENGINE}/moody-commit"

    fetch oidn "${download}/oidn.tar.gz"
    mkdir "${download}/oidn"
    tar -xzf "${download}/oidn.tar.gz" -C "${download}/oidn" --strip-components 1 --no-same-owner
    cp -P "${download}/oidn/lib/libOpenImageDenoise.so"* "${download}/oidn/lib/libOpenImageDenoise_core.so"* \
      "${download}/oidn/lib/libOpenImageDenoise_device_cpu.so"* "${download}/oidn/lib/libtbb.so"* "${OIDN}/lib/"
    cp "${download}/oidn/doc/LICENSE.txt" "${download}/oidn/doc/third-party-programs"*.txt "${OIDN}/"
    for library in "${OIDN}/lib/"*.so*; do
      if LD_LIBRARY_PATH="${OIDN}/lib" ldd "${library}" | grep "not found"; then
        fail "${library} needs a library that is not here"
      fi
    done

    # `blood pkg fetch` needs the network and the package's folder to itself
    cp -R "${ENGINE}/package.blood" "${ENGINE}/package.lock" "${ENGINE}/src" "${build}/"
    (cd "${build}" && HOME="${build}" BLOOD_CACHE_DIR="${SEED}" BLOOD_STD_STORE="${blood}/std-store" \
      "${blood}/blood" pkg fetch) || fail "the engine's packages cannot be fetched"
    # The clones the packages were unpacked from: nothing reads them offline
    rm -rf "${SEED}/v1/pkgs/git" "${download}" "${build}"
    read_only "${SEED}"
    read_only "${ENGINE}"
    read_only "${OIDN}"
    record "Retina ${commit} (MIT, with parts under Apache-2.0 and BSD-3-Clause) and Moody's cpu.patch: $(pin retina | sed 's/ / sha256 /'), in ${ENGINE}"
    record "Retina's denoiser in ${OIDN}: Intel Open Image Denoise (Apache-2.0) $(pin oidn | sed 's/ / sha256 /')"
    record "Retina's shaders compiled with (not installed) $(pin vulkan-sdk | sed 's/ / sha256 /')"
    ;;
  kit)
    kit="$2"
    read_only "${kit}"
    chmod 0555 "${kit}/moody-retina"
    mkdir -p "${BIN}"
    ln -sf "${kit}/moody-retina" "${BIN}/moody-retina"
    drivers="$(echo /usr/share/vulkan/icd.d/lvp_icd*.json | tr ' ' ':')"
    mesa="$(dpkg-query -W -f '${Version}' mesa-vulkan-drivers 2> /dev/null || echo unknown)"
    VK_ICD_FILENAMES="${drivers}" VK_DRIVER_FILES="${drivers}" python3 "${kit}/moody_retina.py" probe-device \
      | grep -q '"llvmpipe[^]]*, true\]' || fail "Mesa ${mesa}'s software Vulkan has no VK_KHR_ray_query"

    record "Retina kit in ${kit}: Mesa ${mesa} software Vulkan with ray query"
    ;;
  prove)
    kit="$2"
    home="$(scratch)"
    work="$(scratch)"
    for folder in "${kit}/templates/"*/; do
      template="$(basename "${folder}")"
      [ "${template}" != characters ] || continue
      (cd "${work}" && session "${BIN}/moody-retina" new "proof-${template}" --from "${template}") || fail "moody-retina new made no film"
      (cd "${work}" && session "${BIN}/moody-retina" check "proof-${template}") || fail "the ${template} template's film does not pass its check"
    done
    (cd "${work}" && session "${BIN}/moody-retina" render proof-product --draft --size 96x54 --samples 1) || fail "the product template does not render"
    film="${work}/retina/proof-product/out/proof-product.mp4"
    codec="$(ffprobe -v error -select_streams v -show_entries stream=codec_name,pix_fmt -of csv=p=0 "${film}")"
    [ "${codec}" = "h264,yuv420p" ] || fail "the proof's film holds ${codec:-nothing}, not H.264"
    rm -rf "${home}" "${work}"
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
