#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V130 again, about 4 minutes on four cores: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, Xvfb, xdotool, fluidsynth, mesa-vulkan-drivers, libvulkan1,
# libxkbcommon-x11-0, fluid-soundfont-gm, musescore-general-soundfont, the Archivo Black font, and in
# /opt/moody-tools the packages mido, scipy, soundfile, pillow, and kokoro-onnx. It fetches PhotoCraft 0.23.1, the
# release the studio installs (addons/modal/sandbox.py), and checks it.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
py=/opt/moody-tools/bin/python
git -C "$repo" fetch -q origin claude/sprint-12-scout
git -C "$repo" show "FETCH_HEAD:moody/sprint/work/12-scout/tools/read_aloud.py" >"$work/read_aloud.py"
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
# The sprint asks 7 dB under every spoken half second; `mix.hold` stops at 6.5.
sed -i 's/margin: float = 6.5/margin: float = 7.5/' "$work/mix.py"
export NODE_PATH="$(npm root -g)" FONT="$(fc-match -f '%{file}' 'Archivo Black')"
curl -sSfL -o "$work/photocraft.deb" https://github.com/storytold/photocraft/releases/download/v0.23.1/photocraft-0.23.1-linux-x86_64.deb
echo "baabdcdbe46df2f72ccf6ecc2e98be00fbc33dbd4c1cd9426362a89a4b95f673  $work/photocraft.deb" | sha256sum -c -
dpkg-deb -x "$work/photocraft.deb" "$work/root"
$py "$here/film.py" "$work"
node "$here/render.ts" "$work" flat
sh "$here/photocraft.sh" "$work"
node "$here/render.ts" "$work" video
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V130.mp4"
