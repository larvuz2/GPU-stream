#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V35: sh render.sh <scratch folder> [render.ts arguments]. The split-chat renderer is copied
# beside itself with this folder's ad and shaders, since it loads an ad from its own folder; the copy
# is removed afterwards. Needs `npm ci` in moody/web and moody/sprint/tools/setup.py.
set -eu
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
/opt/moody-tools/bin/python -I "$here/sound.py" "$work/audio"
cd "$copy"
for look in paper ink neon; do
  node shade.ts "shaders/$look.glsl" --still 1.5 --out "$media/keys/look_$look.jpg" --scale 0.4
done
[ -f "$media/clips/paper.mp4" ] || node shade.ts shaders/paper.glsl --seconds 18.5 --out "$media/clips/paper.mp4" --scale 1
[ -f "$media/clips/ink.mp4" ] || node shade.ts shaders/ink.glsl --seconds 6 --out "$media/clips/ink.mp4" --scale 1
[ -f "$media/clips/neon.mp4" ] || node shade.ts shaders/neon.glsl --seconds 7.5 --out "$media/clips/neon.mp4" --scale 1
node render.ts --ad v35 --media "$media" "$@"
