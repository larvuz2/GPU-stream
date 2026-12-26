#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V80 with HyperFrames: sh render.sh <scratch folder>. Needs moody/sprint/tools/setup.py run, npm, and
# claude/sprint-12-scout fetched for read_aloud.py. Telemetry stays off.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=$(mkdir -p "$1" && cd "$1" && pwd)
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
git -C "$here" fetch -q origin claude/sprint-12-scout
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$out/read_aloud.py"
/opt/moody-tools/bin/python "$here/sound.py" "$out" "$out"
mkdir -p "$out/film"
cp "$here/index.html" "$here/scene.js" "$out/words.js" "$out/mix.wav" "$out/film/"
npm install --prefix "$out/npm" --no-fund --no-audit hyperframes@0.10.75 gsap@3.15.0
cp "$out/npm/node_modules/gsap/dist/gsap.min.js" "$out/film/"
"$out/npm/node_modules/.bin/hyperframes" render "$out/film" --fps 30 --quality delivery --output "$out/raw.mp4"
ffmpeg -y -v error -i "$out/raw.mp4" -c:v libx264 -preset slow -crf 19 -maxrate 5M -bufsize 10M -pix_fmt yuv420p \
  -af loudnorm=I=-14:TP=-2:LRA=11 -ar 48000 -c:a aac -b:a 192k -movflags +faststart "$here/../../media/V80.mp4"
