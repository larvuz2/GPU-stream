#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v62.sh`: speak V62's script as its maker does and mix it, with the sound, onto the maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for f in read_aloud.py motion/V62/script.txt motion/V62/voice-name motion/V62/speed motion/V62/layout.py media/V62.mp4; do
    git -C "$repo" show "$maker/$f" > "$work/$(basename "$f")"
done
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/script.txt" --out "$work/voice" \
    --voice "$(cat "$work/voice-name")" --speed "$(cat "$work/speed")" --gap 0.14
# The layout reads the word times from the file the Cut Room's timing step writes.
/opt/moody-tools/bin/python -c 'import json,sys; json.dump({"words": json.load(open(sys.argv[1]))}, open(sys.argv[2], "w"))' \
    "$work/voice.motion.json" "$work/timing.json"
/opt/moody-tools/bin/python "$work/layout.py"
/opt/moody-tools/bin/python "$here/v62.py" "$work/voice.wav" "$work/voice.motion.json" "$work/scene.json" \
    "$work/V62.mp4" "$here/../media/V62.mp4"
rm -r "$work"
