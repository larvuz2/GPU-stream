#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Mix V13 again from the Motion designer's draft, whose picture is kept and whose sound is replaced.
# Needs `python3 moody/sprint/tools/setup.py` and a fetched origin/claude/sprint-04-motion-designer.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
from="${1:-origin/claude/sprint-04-motion-designer}"
python=/opt/moody-tools/bin/python
dir=moody/sprint/work/04-motion-designer
git -C "$repo" show "$from:$dir/media/V13.mp4" > "$work/draft.mp4"
for file in script.txt speed voice-name; do git -C "$repo" show "$from:$dir/motion/V13/$file" > "$work/$file"; done
"$python" "$repo/moody/sprint/tools/say.py" "$work/script.txt" --out "$work/voice" \
    --voice "$(cat "$work/voice-name")" --speed "$(cat "$work/speed")" --gap 0.14
"$python" "$here/v13.py" "$work/voice.motion.json" "$work"
"$python" "$here/mix.py" --video "$work/draft.mp4" --track "$work/bed.flac" --voice "$work/voice.wav" \
    --cues "$work/cues.json" --out "$here/../media/V13.mp4"
rm -r "$work"
