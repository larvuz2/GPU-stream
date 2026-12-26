#!/bin/sh
# Render one card again: sh remake.sh V13. Needs moody/sprint/tools/setup.py run first.
set -eu
cd "$(dirname "$0")"
card="$1"
dir="motion/$card"
speed=$(cat "$dir/speed")
/opt/moody-tools/bin/python read_aloud.py "$dir/script.txt" --out "$dir/voice" --voice "$(cat "$dir/voice-name")" --speed "$speed" --gap 0.14
if [ -f "$dir/pause" ]; then /opt/moody-tools/bin/python pause.py "$dir"; fi
cutroom motion time "$dir" --voice "$dir/voice.wav" --script "$dir/script.txt" --words "$dir/voice.motion.json"
for art in "$dir"/*.py; do if [ -f "$art" ]; then /opt/moody-tools/bin/python "$art"; fi; done
cutroom motion render "$dir"
ffmpeg -v error -y -i "$dir/$card.mp4" -c:v libx264 -crf 25 -maxrate 2800k -bufsize 5600k -preset slow -pix_fmt yuv420p -c:a copy -movflags +faststart "media/$card.mp4"
