#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# emscripten's SDK (emsdk), which Unreal's web platform packages a project
# with, content-only projects included, run once as the image is built
# (`emscripten_layer` in sandbox.py):
#
#     emscripten.sh VERSION COMMIT ROOT [NAME URL SHA256]...
#
# The engine takes one release only (its Wasm_SDK.json allows no other), so
# emsdk is checked out at that release's tag and the tag is checked against the
# commit it named when the pin was written, and emsdk then installs that
# release, whose archives it names by the release's revision in that commit's
# `emscripten-releases-tags.json`. emsdk checks nothing it downloads, and runs
# the Node.js it unpacks as it installs, so each archive is fetched here first
# and checked against its SHA-256, under the NAME emsdk keeps it by in its
# downloads folder: with `EMSDK_KEEP_DOWNLOADS` emsdk unpacks a file it finds
# there instead of fetching it. An archive emsdk fetched all the same, one this
# list does not name, is left in that folder, and fails the build. The engine
# counts an SDK as valid only where `upstream/emscripten/emscripten-version.txt`
# reads the release, which is checked here too, so an image never carries an
# SDK the engine refuses. The archives are deleted once unpacked. The folder is
# the session user's, since emscripten writes its cache of system libraries
# beside itself.
set -eu

version="$1"
commit="$2"
root="$3"

git clone --quiet --depth 1 --branch "${version}" https://github.com/emscripten-core/emsdk.git "${root}"
if [ "$(git -C "${root}" rev-parse HEAD)" != "${commit}" ]; then
  echo "emsdk's tag ${version} is $(git -C "${root}" rev-parse HEAD), not ${commit}" >&2
  exit 1
fi
cd "${root}"
shift 3
mkdir downloads
while [ "$#" -ge 3 ]; do
  curl -fsSL --retry 3 -o "downloads/$1" "$2"
  echo "$3  downloads/$1" | sha256sum -c -
  shift 3
done
checked="$(ls downloads)"
EMSDK_KEEP_DOWNLOADS=1 ./emsdk install "${version}"
if [ "$(ls downloads)" != "${checked}" ]; then
  echo "emsdk fetched an archive that was not checked: $(ls downloads)" >&2
  exit 1
fi
./emsdk activate "${version}"
installed="$(tr -d '"[:space:]' < upstream/emscripten/emscripten-version.txt)"
if [ "${installed}" != "${version}" ]; then
  echo "emsdk installed emscripten ${installed}, not ${version}" >&2
  exit 1
fi
rm -rf downloads
chown -R 1000:1000 "${root}"
