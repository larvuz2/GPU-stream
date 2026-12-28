#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Puts Blood on the agent's workspace, one step per layer, each run once as the image is built
# (sandbox.py, `with_blood`):
#
#     install.sh packages
#     install.sh toolchain LOCK
#     install.sh kit KIT
#     install.sh prove KIT
#
# - `packages`, through `selkies-privileged-files run` as every package layer on the base image is:
#   Clang and LLD from the distribution, whose `clang` and `wasm-ld` Blood builds WebAssembly with.
# - `toolchain`: the Linux x86-64 release LOCK names (blood.lock), checked against its SHA-256 before
#   a byte of it is unpacked, into /opt/blood, read-only, with `blood` on PATH. The archive's `blood`
#   and `std-store`, the standard library it was compiled with, stay side by side, where the compiler
#   looks for it, and the licenses it carries (MIT, Copyright (c) 2026 Anomaly, and its third-party
#   notices) stay with them. Blood is compiled for x86-64-v3 (Haswell or newer).
# - `kit`: KIT, this folder as the image was given it, made read-only, with `moody-blood` on PATH.
# - `prove`: fails the build unless the session's user, whose home holds no cache and with no
#   package registry to reach, can make a scene from each template `SCENES` names, one of each kind
#   of scene, and build its page. What a kind builds with beside Blood, such as the Node.js
#   packages on `NODE_PATH`, is the image's own, so the step that proves it adds none.
#
# What was installed is listed in /opt/cutroom/provenance.txt, which `cutroom versions` prints.
set -eu

TOOLCHAIN="/opt/blood"
PROVENANCE="/opt/cutroom/provenance.txt"
# The oldest Clang Blood builds with
CLANG=16
# The templates `prove` builds, one of each kind of scene
SCENES="pulse three"

fail() {
  echo "blood: $*" >&2
  exit 1
}

record() {
  mkdir -p "$(dirname "${PROVENANCE}")"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

read_only() {
  chown -R 0:0 "$1"
  chmod -R a+rX,a-w "$1"
}

case "${1-}" in
  packages)
    apt-get update
    apt-get install --no-install-recommends -y clang lld
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  toolchain)
    lock="$2"
    pin="$(grep -v '^#' "${lock}")"
    version="${pin% *}"
    sha256="${pin#* }"
    url="https://github.com/anomalyco/blood/releases/download/v${version}/blood-${version}-linux-x86_64.tar.gz"
    download="$(mktemp -d)"
    curl -fsSL --retry 3 -o "${download}/blood.tar.gz" "${url}"
    echo "${sha256}  ${download}/blood.tar.gz" | sha256sum -c - > /dev/null || fail "${url} does not have the checksum ${sha256}"
    mkdir -p "${TOOLCHAIN}"
    tar -xzf "${download}/blood.tar.gz" -C "${TOOLCHAIN}" --no-same-owner
    rm -rf "${download}"
    [ -x "${TOOLCHAIN}/blood" ] && [ -s "${TOOLCHAIN}/std-store/sysroot.k2" ] || fail "${url} holds no toolchain"
    read_only "${TOOLCHAIN}"
    ln -sf "${TOOLCHAIN}/blood" /usr/local/bin/blood
    major="$(clang -dumpversion | cut -d . -f 1)"
    [ "${major}" -ge "${CLANG}" ] || fail "needs Clang ${CLANG} or newer, and the image has ${major}"
    command -v wasm-ld > /dev/null || fail "no wasm-ld on PATH"
    [ "$(BLOOD_OFFLINE=1 HOME=/tmp/blood-version blood --version | cut -d ' ' -f 2)" = "${version}" ] || fail "${TOOLCHAIN}/blood is not ${version}"
    rm -rf /tmp/blood-version
    record "Blood ${version} (MIT, Copyright (c) 2026 Anomaly): ${url} sha256 ${sha256}, in ${TOOLCHAIN}; clang ${major} and $(wasm-ld --version | head -n 1 | cut -d ' ' -f 1-3)"
    ;;
  kit)
    kit="$2"
    read_only "${kit}"
    chmod 0555 "${kit}/moody-blood"
    ln -sf "${kit}/moody-blood" /usr/local/bin/moody-blood
    ;;
  prove)
    kit="$2"
    work="$(mktemp -d)"
    mkdir -p /tmp/blood-verify
    chmod 0777 "${work}" /tmp/blood-verify
    as_user="setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/tmp/blood-verify BLOOD_OFFLINE=1"
    for template in ${SCENES}; do
      (cd "${work}" && ${as_user} moody-blood new "${template}" --from "${template}") || fail "moody-blood new made no ${template} scene"
      (cd "${work}" && ${as_user} moody-blood build "${template}") || fail "the ${template} template's scene does not build"
      [ -s "${work}/scenes/${template}/dist/index.html" ] || fail "moody-blood build wrote no page of ${template}"
      record "Blood kit in ${kit}: the ${template} template builds into a page of $(wc -c < "${work}/scenes/${template}/dist/index.html") bytes"
    done
    rm -rf "${work}" /tmp/blood-verify
    ;;
  *)
    echo "usage: install.sh packages | toolchain LOCK | kit KIT | prove KIT" >&2
    exit 2
    ;;
esac
