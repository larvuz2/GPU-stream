#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V119 again, about 25 minutes on four cores: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once (it brings Blender as `bpy`), the Archivo Black font, the
# Ubuntu packages fluidsynth, fluid-soundfont-gm, musescore-general-soundfont, blender, xvfb, and imagemagick, and in
# /opt/moody-tools the packages mido, scipy, soundfile, pillow, and shapely.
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
$py "$here/film.py" "$work" plan
$py "$here/scene.py" "$work/frames" "$work/jobs.json" >"$work/blender.log"
$py "$here/scene.py" "$work/block.obj" >>"$work/blender.log"
xvfb-run -a -s "-screen 0 1600x1200x24" sh "$here/window.sh" "$work/block.obj" "$work/window.png"
$py "$here/film.py" "$work" picture
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V119.mp4"
