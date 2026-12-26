#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v23.sh`: speak V23's script as its maker does and mix it, with the sound, onto the maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for f in read_aloud.py motion/V23/script.txt motion/V23/voice-name motion/V23/speed media/V23.mp4; do
    git -C "$repo" show "$maker/$f" > "$work/$(basename "$f")"
done
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/script.txt" --out "$work/voice" \
    --voice "$(cat "$work/voice-name")" --speed "$(cat "$work/speed")" --gap 0.14
/opt/moody-tools/bin/python "$here/v23.py" "$work/voice.wav" "$work/voice.motion.json" "$work/V23.mp4" "$here/../media/V23.mp4"
rm -r "$work"
