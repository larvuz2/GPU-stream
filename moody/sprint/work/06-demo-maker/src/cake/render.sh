#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V107 again, about 5 minutes: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, `npm ci` in moody/web, the Archivo Black font, the Ubuntu
# packages fluidsynth, fluid-soundfont-gm, and musescore-general-soundfont, and in /opt/moody-tools the packages
# mido, scipy, soundfile, and pillow.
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
(cd "$repo/moody/web" && npm run engines)
(cd "$repo/moody/web" && exec node_modules/.bin/vite --port 5199 --strictPort >"$work/vite.log" 2>&1) &
server=$!
trap 'kill $server 2>/dev/null || true' EXIT
sleep 8
$py "$here/film.py" "$work"
node "$here/render.ts" "$work" photo
# The darkroom's script develops whatever it finds as flat.jpg.
cp "$work/photo.jpg" "$work/flat.jpg"
node --experimental-strip-types "$here/../darkroom/develop.ts" "$work" http://localhost:5199 \
    section.light section.color
node "$here/render.ts" "$work" video
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V107.mp4"
