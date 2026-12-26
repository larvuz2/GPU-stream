#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V99 again, about 3 minutes: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, Xvfb, xdotool, mesa-vulkan-drivers, libvulkan1,
# libxkbcommon-x11-0, the Archivo Black font, and in /opt/moody-tools the packages mido, scipy, soundfile, and
# pillow. It fetches PhotoCraft 0.23.1, the release the studio installs (addons/modal/sandbox.py), and checks it.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix read_aloud; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
export NODE_PATH="$(npm root -g)" FONT="$(fc-match -f '%{file}' 'Archivo Black')"
curl -sSfL -o "$work/photocraft.deb" https://github.com/storytold/photocraft/releases/download/v0.23.1/photocraft-0.23.1-linux-x86_64.deb
echo "baabdcdbe46df2f72ccf6ecc2e98be00fbc33dbd4c1cd9426362a89a4b95f673  $work/photocraft.deb" | sha256sum -c -
dpkg-deb -x "$work/photocraft.deb" "$work/root"
node "$here/render.ts" "$work" flat
mkdir -p "$work/home" "$work/run"
chmod 700 "$work/run"
openssl rand -hex 32 >"$work/token"
Xvfb :99 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:99 WGPU_BACKEND=vulkan WINIT_X11_SCALE_FACTOR=2 \
  PHOTOCRAFT_CONTROL_PORT=7878 PHOTOCRAFT_CONTROL_TOKEN="$(cat "$work/token")" \
  "$work/root/usr/bin/photocraft" --safe-gpu --new-instance \
  --automation-read-root "$work" --automation-write-root "$work" >"$work/app.log" 2>&1 &
app=$!
sleep 15
DISPLAY=:99 python3 "$here/cut.py" "$work"
/opt/moody-tools/bin/python "$here/film.py" "$work"
node "$here/render.ts" "$work" video
/opt/moody-tools/bin/python "$work/assemble.py" "$work/film.json" --out "$here/../../media/V99.mp4"
