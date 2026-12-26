#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v61.sh`: speak V61's script with its maker's pauses, run their `bed.py`, and mix both onto their draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for f in read_aloud.py pause.py motion/V61/script.txt motion/V61/voice-name motion/V61/speed motion/V61/pause motion/V61/bed.py media/V61.mp4; do
    git -C "$repo" show "$maker/$f" > "$work/$(basename "$f")"
done
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/script.txt" --out "$work/voice" \
    --voice "$(cat "$work/voice-name")" --speed "$(cat "$work/speed")" --gap 0.14
/opt/moody-tools/bin/python "$work/pause.py" "$work"
/opt/moody-tools/bin/python "$work/bed.py"
/opt/moody-tools/bin/python "$here/v61.py" "$work/voice.wav" "$work/bed.wav" "$work/V61.mp4" "$here/../media/V61.mp4"
rm -r "$work"
