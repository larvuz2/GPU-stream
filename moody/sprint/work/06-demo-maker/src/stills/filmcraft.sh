#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Photographs FilmCraft 0.20.1, the release the studio installs (addons/modal/sandbox.py), with its own
# demo project open, 1600x1000 at twice the density: sh filmcraft.sh <scratch folder> <png>. Needs Xvfb,
# ImageMagick, ffmpeg, and the packages mesa-vulkan-drivers, libvulkan1, and libxkbcommon-x11-0.
set -eu
mkdir -p "$1/root" "$1/home" "$1/run"
work=$(cd "$1" && pwd)
chmod 700 "$work/run"
if [ ! -x "$work/root/usr/bin/filmcraft" ]; then
  curl -sSfL -o "$work/filmcraft.deb" https://github.com/storytold/filmcraft/releases/download/v0.20.1/filmcraft-0.20.1-linux-x86_64.deb
  echo "5667c7505c91d2ad9de3c4acb15cb02fc9f138fae74dce9c7c5f08bc29edb3a8  $work/filmcraft.deb" | sha256sum -c -
  dpkg-deb -x "$work/filmcraft.deb" "$work/root"
fi
Xvfb :99 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
rm -rf "$work/data"
HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:99 WGPU_BACKEND=vulkan WINIT_X11_SCALE_FACTOR=2 \
  "$work/root/usr/bin/filmcraft" --demo --no-recover --data-dir "$work/data" >"$work/app.log" 2>&1 &
app=$!
# The window draws in software and fills its thumbnails over half a minute.
sleep 45
DISPLAY=:99 import -window root "$work/window.png"
# The bottom 40 rows are the bare screen under the window.
ffmpeg -v error -y -i "$work/window.png" -vf crop=3200:1960:0:0 "$2"
