#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V91 again, about 18 minutes, most of it drawing: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, FilmCraft 0.20.1's Linux package unpacked at
# <work folder>/root (stills/filmcraft.sh fetches and checks it), Xvfb, mesa-vulkan-drivers, libvulkan1,
# libxkbcommon-x11-0, and in /opt/moody-tools the packages mido, scipy, soundfile, and pillow.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix read_aloud; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
node --experimental-strip-types "$here/draw.ts" "$work"
mkdir -p "$work/home" "$work/run"
chmod 700 "$work/run"
openssl rand -hex 32 >"$work/token"
Xvfb :99 -screen 0 3200x2000x24 -nolisten tcp >"$work/xvfb.log" 2>&1 &
x=$!
app=
trap 'kill $app $x 2>/dev/null || true' EXIT
sleep 2
HOME="$work/home" XDG_RUNTIME_DIR="$work/run" DISPLAY=:99 WGPU_BACKEND=vulkan WINIT_X11_SCALE_FACTOR=2 \
  FILMCRAFT_CONTROL_PORT=47821 FILMCRAFT_CONTROL_TOKEN="$(cat "$work/token")" \
  "$work/root/usr/bin/filmcraft" --empty --no-recover --data-dir "$work/data" >"$work/app.log" 2>&1 &
app=$!
sleep 12
python3 "$here/cut.py" "$work"
/opt/moody-tools/bin/python "$here/film.py" "$work"
/opt/moody-tools/bin/python "$work/assemble.py" "$work/film.json" --out "$here/../../media/V91.mp4"
