#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V35 or V36: sh render.sh <v35|v36> <scratch folder> [render.ts arguments]. The split-chat renderer is copied
# beside itself with this folder's ad and shaders, since it loads an ad from its own folder; the copy
# is removed afterwards. Needs `npm ci` in moody/web and moody/sprint/tools/setup.py.
set -eu
card=$1
shift
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
work=$(cd "$1" && pwd)
shift
ads="$here/../../../../marketing/ads"
copy="$ads/.sprint06"
media="$work/media"
trap 'rm -rf "$copy"' EXIT
mkdir -p "$copy/ads" "$copy/shaders" "$media/keys" "$media/clips"
cp -r "$ads"/split-chat/*.ts "$ads"/split-chat/*.json "$ads"/split-chat/*.html "$ads"/split-chat/src "$copy/"
cp "$here"/ads/*.ts "$copy/ads/"
cp "$here"/shaders/*.glsl "$copy/shaders/"
/opt/moody-tools/bin/python -I "$here/sound.py" "$work/audio" "$card"
cd "$copy"
# clip <name> <seconds>: renders a shader's clip once.
clip() { [ -f "$media/clips/$1.mp4" ] || node shade.ts "shaders/$1.glsl" --seconds "$2" --out "$media/clips/$1.mp4" --scale 1; }
if [ "$card" = v35 ]; then
  for look in paper ink neon; do
    node shade.ts "shaders/$look.glsl" --still 1.5 --out "$media/keys/look_$look.jpg" --scale 0.4
  done
  clip paper 18.5
  clip ink 6
  clip neon 7.5
else
  clip paper 9
  clip snow 17.5
fi
node render.ts --ad "$card" --media "$media" "$@"
