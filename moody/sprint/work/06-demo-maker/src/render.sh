#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V35, V36, V37, V39, or V41: sh render.sh <v35|v36|v37|v39|v41> <scratch folder> [render.ts arguments]. The split-chat renderer is copied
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
copy="$ads/.sprint06-$card"
media="$work/media"
trap 'rm -rf "$copy"' EXIT
mkdir -p "$copy/ads" "$copy/shaders" "$media/keys" "$media/clips"
cp -r "$ads"/split-chat/*.ts "$ads"/split-chat/*.json "$ads"/split-chat/*.html "$ads"/split-chat/src "$copy/"
cp "$here"/ads/*.ts "$copy/ads/"
cp "$here"/shaders/*.glsl "$copy/shaders/"
# Lines to read stay out of the bottom 370 and right 130 pixels; V35 and V36's hook stays clear of the lighthouse.
printf '.ad-composer .composer { margin-bottom: 62px; }\n.ad-panel .message-user { margin-right: 26px; }\n' >>"$copy/src/ad.css"
case $card in v35 | v36) printf '.ad-hook { justify-content: flex-start; left: 36px; }\n' >>"$copy/src/ad.css" ;; esac
# V39's panel is short, so its composer sits lower and the asked line stays whole.
[ "$card" != v39 ] || printf '.ad-composer .composer { margin-bottom: 0; }\n' >>"$copy/src/ad.css"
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
elif [ "$card" = v36 ]; then
  clip paper 9
  clip snow 17.5
elif [ "$card" = v39 ]; then
  NODE_PATH=$(npm root -g) node "$here/scenes/shoot.ts" "$work/frames" 18.4
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/synth.mp4"
elif [ "$card" = v41 ]; then
  # CADCraft 0.20.1, the release the studio installs (addons/modal/sandbox.py), checked against its hash.
  cad="$work/cadcraft"
  if [ ! -x "$cad/root/usr/bin/cadcraft-cli" ]; then
    mkdir -p "$cad/root"
    curl -sSfL -o "$cad/cadcraft.deb" https://github.com/storytold/cadcraft/releases/download/v0.20.1/cadcraft-0.20.1-linux-x86_64.deb
    echo "8e6ad1f487d6cd44dbcb73cd88ef1efb52252a2071094f2c23a468a641a06faa  $cad/cadcraft.deb" | sha256sum -c -
    dpkg-deb -x "$cad/cadcraft.deb" "$cad/root"
  fi
  /opt/moody-tools/bin/python -I "$here/floorplan/make.py" "$cad/root/usr/bin/cadcraft-cli" "$here/../media/V41-drawing" "$work/layers"
  NODE_PATH=$(npm root -g) node "$here/floorplan/shoot.ts" "$work/layers" "$work/frames" 15.6
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/plan.mp4"
  ffmpeg -v error -y -loop 1 -framerate 30 -i "$work/frames/still.png" -t 4 -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/hero.mp4"
else
  /opt/moody-tools/bin/python -I "$here/scenes/table.py" "$work/frames" 9000
  /opt/moody-tools/bin/python -I "$here/scenes/table.py" "$work/frames"
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -frames:v 378 \
    -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/table.mp4"
  ffmpeg -v error -y -loop 1 -framerate 30 -i "$work/frames/f9000.png" -t 4 \
    -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/hero.mp4"
fi
node render.ts --ad "$card" --media "$media" "$@"
