#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Installs the Unreal Editor from Epic's precompiled Linux download into the
# image, run once as the image is built (sandbox.py, `editor_layer`):
#
#     unpack.sh ZIP TARGET
#
# ZIP is the archive Epic's Linux download page gives a signed-in account
# (`Linux_Unreal_Engine_<version>.zip`), read from the Volume it was kept on;
# TARGET is where the engine goes (`UNREAL_ROOT`), so that the editor is
# TARGET/Engine/Binaries/Linux/UnrealEditor whatever folder the archive wraps
# it in. Debug symbols are left out: the editor runs without them and they are
# a large part of the archive. The engine is the session user's, since the
# editor writes beside itself (its derived data, a plugin's build), and the
# archive's name is kept in TARGET/.moody-editor, which the session reads to say
# which editor it has. The build fails unless the editor is there afterwards.
set -eu

zip="$1"
target="$2"
staging="${target}.unpacking"

rm -rf "${staging}"
mkdir -p "${staging}"
unzip -q "${zip}" -d "${staging}" -x '*.debug' '*.sym'
editor="$(find "${staging}" -maxdepth 6 -path '*/Engine/Binaries/Linux/UnrealEditor' -type f -print -quit)"
if [ -z "${editor}" ]; then
  echo "unreal: ${zip} has no Engine/Binaries/Linux/UnrealEditor" >&2
  exit 1
fi
root="${editor%/Engine/Binaries/Linux/UnrealEditor}"
rm -rf "${target}"
mv "${root}" "${target}"
rm -rf "${staging}"
basename "${zip}" > "${target}/.moody-editor"
chmod 755 "${target}/Engine/Binaries/Linux/UnrealEditor"
# Modal runs a build's steps as root, whatever user the base image ends on
if [ "$(id -u)" -eq 0 ]; then
  chown -R 1000:1000 "${target}"
fi
