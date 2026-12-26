#!/bin/sh
# Renders V83 again: paints the picture, has LightCraft develop it, and lays the words and draft sound over it.
# Needs `python3 moody/sprint/tools/setup.py` run once, and `npm ci` in moody/web. About 5 minutes.
#
#   sh moody/sprint/work/06-demo-maker/src/darkroom/render.sh <empty work folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
root=$(cd "$here/../../../../../.." && pwd)
git -C "$root" fetch -q origin claude/sprint-12-scout
git -C "$root" show FETCH_HEAD:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
(cd "$root/moody/web" && npm run engines)
(cd "$root/moody/web" && exec node_modules/.bin/vite --port 5199 --strictPort >"$work/vite.log" 2>&1) &
server=$!
trap 'kill $server' EXIT
sleep 8
node --experimental-strip-types "$here/paint.ts" "$work"
/opt/moody-tools/bin/python "$here/film.py" states "$work"
node --experimental-strip-types "$here/develop.ts" "$work" http://localhost:5199
/opt/moody-tools/bin/python "$here/film.py" render "$work"
ffmpeg -loglevel error -y -i "$work/silent.mp4" -i "$work/mix.wav" -c:v copy \
  -af loudnorm=I=-14:TP=-1.8:LRA=11,volume=1.8dB,alimiter=limit=0.79:level=false -ar 48000 -c:a aac -b:a 192k -shortest -movflags +faststart "$here/../../media/V83.mp4"
