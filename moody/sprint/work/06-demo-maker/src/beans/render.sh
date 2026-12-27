#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V158 again, about 6 minutes: sh render.sh <empty work folder>
# Needs what `../thing/render.sh` needs: tools/setup.py, the fluidsynth, fluid-soundfont-gm, xvfb, libxkbcommon-x11-0,
# and mesa-vulkan-drivers packages, and mido, scipy, soundfile, and pillow for /opt/moody-tools.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
py=/opt/moody-tools/bin/python
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix read_aloud; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
# The sprint asks 7 dB under every spoken half second; `mix.hold` stops at 6.5.
sed -i 's/margin: float = 6.5/margin: float = 7.5/' "$work/mix.py"
NODE_PATH="$(npm root -g)"
FONT="$(fc-match -f '%{file}' 'Archivo Black')"
export NODE_PATH FONT
curl -sSfL -o "$work/filmcraft.deb" https://github.com/storytold/filmcraft/releases/download/v0.20.1/filmcraft-0.20.1-linux-x86_64.deb
echo "5667c7505c91d2ad9de3c4acb15cb02fc9f138fae74dce9c7c5f08bc29edb3a8  $work/filmcraft.deb" | sha256sum -c -
dpkg-deb -x "$work/filmcraft.deb" "$work/root"
mkdir -p "$work/home" "$work/run"
chmod 700 "$work/run"
$py "$here/film.py" "$work"
node "$here/render.ts" "$work" source
$py -c 'import secrets; print(secrets.token_hex(32))' >"$work/token"
Xvfb :99 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
FILMCRAFT_CONTROL_TOKEN="$(cat "$work/token")" HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:99 WGPU_BACKEND=vulkan \
  WINIT_X11_SCALE_FACTOR=2 "$work/root/usr/bin/filmcraft" --empty --no-recover --data-dir "$work/data" --control 47821 >"$work/app.log" 2>&1 &
app=$!
sleep 25
$py "$here/cut.py" "$work"
node "$here/render.ts" "$work" video
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V158.mp4"
