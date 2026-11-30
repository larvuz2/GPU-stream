#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Builds the Unreal view's player into the Unreal image, one step per layer,
# each run once as the image is built (sandbox.py, `unreal_player`):
#
#     install.sh node VERSION SHA256
#     install.sh infrastructure RELEASE SHA256
#
# - `node`: Node.js VERSION's Linux build from nodejs.org (the gzip archive, as
#   the base image has no xz), checked against the
#   hash nodejs.org's SHASUMS256.txt lists for it, into /opt/node. Nothing else
#   in the image runs on Node, so it is not put on PATH.
# - `infrastructure`: Epic's Pixel Streaming infrastructure (MIT) at RELEASE,
#   the source archive of that release of github.com/EpicGamesExt/
#   PixelStreamingInfrastructure, checked against SHA256, into
#   /opt/pixelstreaming. Only what the view runs is installed and built: the
#   shared libraries (Common, Signalling), the signalling server (Wilbur,
#   SignallingWebServer), and the TypeScript player page, built into Wilbur's
#   `www`. Packages come from the release's own lockfile (`npm ci`), with
#   install scripts left out, since none of these needs one. The player page
#   is changed in one place first: its settings start with the stream forced
#   through the TURN relay (Modal carries no UDP), connecting and playing at
#   once, the mouse hovering rather than locked (an editor's interface is used
#   with a pointer), and the signalling address taken from the page's own
#   address, path included, since the view answers under the session's secret
#   path (view/gateway.py) and the player's default drops the path.
#
# What was installed is listed in /opt/pixelstreaming/provenance.txt.
set -eu

ROOT=/opt/pixelstreaming
NODE=/opt/node

# Downloads $1 to $2 and fails unless its SHA-256 is $3.
fetch() {
  curl -fsSL --retry 3 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c - > /dev/null || {
    echo "player: $1 does not have the checksum $3" >&2
    exit 1
  }
}

case "${1-}" in
  node)
    version="$2"
    download="$(mktemp -d)"
    fetch "https://nodejs.org/dist/${version}/node-${version}-linux-x64.tar.gz" "${download}/node.tar.gz" "$3"
    mkdir -p "${NODE}"
    tar -xzf "${download}/node.tar.gz" -C "${NODE}" --strip-components=1
    rm -rf "${download}"
    "${NODE}/bin/node" --version
    ;;
  infrastructure)
    release="$2"
    download="$(mktemp -d)"
    fetch "https://github.com/EpicGamesExt/PixelStreamingInfrastructure/releases/download/${release}/${release}.tar.gz" \
      "${download}/infrastructure.tar.gz" "$3"
    mkdir -p "${ROOT}"
    tar -xzf "${download}/infrastructure.tar.gz" -C "${ROOT}" --strip-components=1
    rm -rf "${download}"
    player="${ROOT}/Frontend/implementations/typescript/src/player.ts"
    grep -q "new Config({ useUrlParams: true })" "${player}" || {
      echo "player: ${player} no longer makes its Config as this script changes it" >&2
      exit 1
    }
    sed -i "s|new Config({ useUrlParams: true })|new Config({ useUrlParams: true, initialSettings: { ForceTURN: true, AutoConnect: true, AutoPlayVideo: true, StartVideoMuted: true, HoveringMouse: true, WaitForStreamer: true, ss: location.href.split('#')[0].split('?')[0].replace(/^http/, 'ws') } })|" "${player}"
    export PATH="${NODE}/bin:${PATH}"
    cd "${ROOT}"
    npm ci --ignore-scripts --no-audit --no-fund --loglevel=error \
      --workspace=Common --workspace=Signalling --workspace=SignallingWebServer \
      --workspace=Frontend/library --workspace=Frontend/ui-library --workspace=Frontend/implementations/typescript
    (cd Common && npm run build:cjs && npm run build:esm)
    (cd Signalling && npm run build:cjs)
    (cd SignallingWebServer && npm run build)
    (cd Frontend/library && npm run build:esm)
    (cd Frontend/ui-library && npm run build:esm)
    (cd Frontend/implementations/typescript && WEBPACK_OUTPUT_PATH="${ROOT}/SignallingWebServer/www" npm run build:prod)
    test -f "${ROOT}/SignallingWebServer/dist/index.js"
    test -f "${ROOT}/SignallingWebServer/www/player.html"
    grep -q "ForceTURN" "${ROOT}/SignallingWebServer/www/player.js"
    printf '%s\n' "Pixel Streaming infrastructure ${release} (sha256 $3), with ${NODE} $("${NODE}/bin/node" --version)" \
      > "${ROOT}/provenance.txt"
    ;;
  *)
    sed -n '/^#     install.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
