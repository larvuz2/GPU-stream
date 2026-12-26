#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V88 again: VectorCraft draws the layers, then film.py speaks, places, and scores them. About 4 minutes.
# Needs `python3 moody/sprint/tools/setup.py` and the factory's `tools/setup.sh` run once, and `npm ci` in moody/web.
#
#   sh moody/sprint/work/06-demo-maker/src/foxhill/render.sh <empty work folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
root=$(cd "$here/../../../../../.." && pwd)
git -C "$root" fetch -q origin claude/sprint-12-scout
git -C "$root" show FETCH_HEAD:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$root" fetch -q origin claude/epic-wozniak-o4tvfa
git -C "$root" show FETCH_HEAD:moody/sprint/factory/tools/band.py > "$work/band.py"
(cd "$root/moody/web" && npm run engines)
(cd "$root/moody/web" && exec node_modules/.bin/vite --port 5199 --strictPort >"$work/vite.log" 2>&1) &
server=$!
trap 'kill $server' EXIT
sleep 8
node --experimental-strip-types "$here/draw.ts" "$work" http://localhost:5199
for step in voice render sound; do /opt/moody-tools/bin/python "$here/film.py" $step "$work"; done
ffmpeg -loglevel error -y -i "$work/silent.mp4" -i "$work/mix.wav" -c:v copy -af loudnorm=I=-14:TP=-1.8:LRA=11 \
  -ar 48000 -c:a aac -b:a 192k -shortest -movflags +faststart "$here/../../media/V88.mp4"
