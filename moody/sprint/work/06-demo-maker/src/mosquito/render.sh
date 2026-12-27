#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V103 again, about 3 minutes: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, Xvfb, xdotool, mesa-vulkan-drivers, libvulkan1,
# libxkbcommon-x11-0, the Archivo Black font, and in /opt/moody-tools the packages pyworld, "setuptools<81",
# scipy, soundfile, pillow, and mido. It fetches SoundCraft 0.20.1, the release the studio installs
# (addons/modal/sandbox.py), and checks it.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
py=/opt/moody-tools/bin/python
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix read_aloud; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
# The queue asks 7 dB under every spoken half second; `mix.hold` stops at 6.5.
sed -i 's/margin: float = 6.5/margin: float = 7.5/' "$work/mix.py"
NODE_PATH="$(npm root -g)"
FONT="$(fc-match -f '%{file}' 'Archivo Black')"
export NODE_PATH FONT
curl -sSfL -o "$work/soundcraft.deb" https://github.com/storytold/soundcraft/releases/download/v0.20.1/soundcraft-0.20.1-linux-x86_64.deb
echo "a217c7f65bb55ef4d7417f1c204244d974f25d6b779477727c440800d8256081  $work/soundcraft.deb" | sha256sum -c -
dpkg-deb -x "$work/soundcraft.deb" "$work/root"
$py -W ignore "$here/sing.py" "$work"
mkdir -p "$work/home" "$work/run"
chmod 700 "$work/run"
Xvfb :98 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:98 WGPU_BACKEND=vulkan WINIT_X11_SCALE_FACTOR=2 \
  SOUNDCRAFT_CONFIG_DIR="$work/home/soundcraft" "$work/root/usr/bin/soundcraft" --no-audio --control 7979 >"$work/app.log" 2>&1 &
app=$!
sleep 12
$py -W ignore "$here/cut.py" "$work"
# the EQ's window, out of SoundCraft's own screenshot
ffmpeg -v error -y -i "$work/eq.png" -vf crop=682:610:2437:238 "$work/eqcrop.png"
$py -W ignore "$here/film.py" "$work"
node "$here/render.ts" "$work" video
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V103.mp4"
